#!/usr/bin/env python3
"""Sample loading's card commands (stream.c cfw_st_load, cfw_st_wswrite) on the virtual Play+ / Play RT / K66, on a card
with 32 KB clusters (the user's cards'). Loads a sample pack, two folders: 16-bit stereo, a mono of an odd length and
the mono after it (2 mod 4 in the pool: not 4-aligned against its data), 24-bit stereo, a stereo and a mono that stream
(256 KB or more as 16-bit data), and checks:
  * every sample in the pool, the mono files' data there byte for byte (16-bit files: the pool's data is the file's);
  * every workspace copy as stock's writer makes it (FUN_600cb27c: its 44-byte header, the RIFF size 8 more than the
    file's, the pool's channels interleaved; a streamed sample's (stream.c): RIFF size right, the whole file's data);
  * the card's commands as stock's NXP driver issues them (a transfer from a 4-aligned buffer: one, from another: one
    per sector): a copy's data at most one write per 32 KB (and its first and last sector), a mono file read whole in at
    most one read per 32 KB (and its first sector), a streamed copy's FAT written at most a few times;
  * FSInfo's free-cluster count is the FAT's after the load;
  * a power cycle: the workspace load (the copies, the same insert) puts the same data in the pool;
  * --ref <image> (the firmware before the change): every copy and the pool's data byte for byte as that image's;
  * a card read failing in the middle of the first streamed copy: that copy's header says only the frames written,
    and they are the good copy's (its clusters were taken ahead: the rest holds the card's old data).
Prints the commands per MB and the card time they model (COST, per command: fitted to the hardware's timings, the
self-test pack's 68 s and a 170 ms test; the split between data and metadata writes not measured).
usage: vdev_loadfast.py <image.ppf> [--ref <image.ppf>]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]

RES, ST_MIN, CLUSTER = 32768, 256 * 1024, 32768
PACKS = {'mixed': [  # folder, file, frames, channels, bytes per sample (the pool's order: the folders', then the names')
    ('Drums', 'A kick.wav', 50000, 2, 2),
    ('Drums', 'B snare.wav', 50001, 1, 2),     # an odd length: the next mono sample's pool start is 2 mod 4
    ('Drums', 'C hat.wav', 30000, 1, 2),
    ('Drums', 'D perc.wav', 40000, 2, 3),
    ('Drums', 'E tom.wav', 20001, 1, 2),
    ('Loops', 'F loop.wav', 441000, 2, 2),    # streams
    ('Loops', 'G drone.wav', 200000, 1, 2),   # streams
    ('Loops', 'H pad.wav', 60000, 2, 2),
], 'selftest': [  # (LOADFAST_PACK=selftest) the self-test's pack, the user's largest (122 files, 25.5 MB) as a quarter:
    (f'K{f}', f'{f}{i:02} hit.wav', 52300 + 7 * i, 2, 2) for f in range(1, 5) for i in range(8)   # stereo, 209 KB
] + [('K2', 'K2 odd.wav', 25001, 1, 2), ('K2', 'K2 z1.wav', 30000, 1, 2), ('K2', 'K2 z2.wav', 30000, 1, 2),
     ('K4', 'K4 loop.wav', 300000, 2, 2)]}
PACK = sorted(PACKS[os.environ.get('LOADFAST_PACK', 'mixed')])
COST = {'W': 3.0, 'Wmeta': 23.0, 'R': 0.56, 'sector': 0.021}   # ms: a data write command, a FAT / directory / FSInfo
                                                                 # write, a read, + a sector on the bus (Play+ fitted)


def wav(frames, ch, bps, seed):
    import numpy as np
    r = np.random.default_rng(seed)
    t = np.arange(frames) / 44100
    x = np.stack([np.sin(2 * np.pi * (90 + 50 * c + 13 * seed) * t) * 0.6 + r.standard_normal(frames) * 0.1
                  for c in range(ch)], 1)
    full = 2 ** (8 * bps - 1) - 1
    v = np.clip(np.round(x * full), -full, full).astype('<i4').reshape(-1)
    raw = v.astype('<i2').tobytes() if bps == 2 else v.view('<u1').reshape(-1, 4)[:, :3].tobytes()
    bpf = ch * bps
    return struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36 + len(raw), b'WAVE', b'fmt ', 16, 1, ch, 44100, 44100 * bpf,
                       bpf, bps * 8, b'data', len(raw)) + raw


def clone(src, dst):
    """a copy of a (sparse, 2 GB) card image: APFS's clone, else a plain copy"""
    if os.path.exists(dst):
        os.remove(dst)
    if subprocess.run(['cp', '-c', src, dst], capture_output=True).returncode:
        shutil.copy(src, dst)


def pool_of(vp):
    """{name: [frames, channels, first channel's address, data hex (planar; streamed: the pool's start)]}"""
    import boards
    B = boards.of(vp)
    pool = vp.r32(vp.r32(vp.profile['app'] + B.APP_PATMGR) + 0x418)
    ents = {}
    for i in range(B.POOL_SLOTS):
        e = vp.r32(pool + 4) + i * B.POOL_ENTRY_SIZE
        b, en = vp.r32(e), vp.r32(e + 4)
        if b == en:
            continue
        nch, frames = (en - b) // 4, vp.r32(e + 0xc)
        name = bytes(vp.mu.mem_read(e + 0x14, 32)).split(b'\0')[0].decode('latin-1')
        keep = RES if frames > RES and frames * nch * 2 >= ST_MIN else frames   # (streamed: the start in the pool)
        x = [vp.r32(b + 4 * c) for c in range(nch)]
        ents[name] = [frames, nch, x[0], b''.join(bytes(vp.mu.mem_read(a, keep * 2)) for a in x).hex()]
    return ents


def run(ppf, work):
    """the pack loaded on that image, then a power cycle: {'copies': {name: hex}, 'pool': pool_of(), 'boot_pool': the
    same after the power cycle, 'log': the load's card transfers, 'owner': {cluster: file}, 'geo', 'fsinfo'}"""
    os.environ['VPLAY_DIR'] = work
    os.environ['VPLAY_SD_CLUSTER'] = str(CLUSTER)
    os.makedirs(work, exist_ok=True)
    from vdev_slice import Device, boot_snapshot
    import boards
    import flows
    import pyfat
    sha = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]   # (a snapshot only fits its own build)
    snap = os.path.join(os.environ.get('LOADFAST_SNAPDIR', work), f'{os.path.basename(ppf)}.{sha}.load.boot.snap')
    card, boot_card = os.path.join(work, 'sd.img'), snap + '.sd.img'
    if not os.path.exists(snap):
        files = {f'/Sample Packs/T/{f}/{n}': wav(fr, ch, bps, i) for i, (f, n, fr, ch, bps) in enumerate(PACK)}
        boot_snapshot(ppf, snap, files)
        clone(card, boot_card)
    clone(boot_card, card)
    fail = os.environ.get('LOADFAST_FAIL')       # (the failure run: that file's 10th read in its own copy fails)
    if fail:
        f0 = pyfat.Fat32(card)
        _, c0, _ = f0._lookup(fail)
        secs = {f0._clus_lba(k) + i for k in f0._chain(c0) for i in range(f0.spc)}
        f0.f.close()
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    if fail:
        from vdev_sliceview import link_symbol
        st = {'on': 0, 'n': 0}
        from unicorn.arm_const import UC_ARM_REG_R1

        def armed(vp):                            # (its copy's path: ".../<pool folder> <name>")
            p = bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 128)).split(b'\0')[0]
            st['on'] |= p.endswith(b' ' + fail.rsplit('/', 1)[1].encode())
        vp.hook_addr(link_symbol(ppf, 'cfw_st_wswrite') & ~1, armed)

        def card_fail(kind, sector, count):
            st['n'] += kind == 'R' and st['on'] and sector in secs
            return kind == 'R' and st['n'] == 10 and sector in secs
        vp.card_fail = card_fail
    s.run_ms(300)
    flows.open_menu(s)
    s.run_ms(300)
    s.turn(-64, after_ms=200)
    s.turn(1, after_ms=200)
    s.tap(6, after_ms=500)
    s.turn(1, after_ms=300)
    s.tap(6, after_ms=1500)                      # Samples > Load Sample Pack (its first pack: T)
    vp.card_log = log = []
    s.tap(9, after_ms=500)                       # Load Pack
    n, quiet = len(log), 0
    while quiet < 4 and vp.ms < 600_000:         # (until the card is quiet for 4 s)
        s.run_ms(1000)
        quiet, n = (quiet + 1, n) if len(log) == n else (0, len(log))
    vp.card_log = None
    ents, maxch = pool_of(vp), boards.of(vp).ST_MAXCH
    fs = pyfat.Fat32(card)
    owner, copies = {}, {}

    def walk(dn, clus):
        for nm, short, attr, c, size in fs._entries(clus):
            if nm in ('.', '..'):
                continue
            p = dn.rstrip('/') + '/' + nm
            for k in fs._chain(c):
                owner[k] = 'dir' if attr & pyfat.ATTR_DIR else p
            if attr & pyfat.ATTR_DIR:
                walk(p, c)
            elif p.lower().startswith('/workspace/samples/'):
                copies[nm] = fs.read_file(p).hex()
    for k in fs._chain(fs.root):
        owner[k] = 'dir'
    walk('/', fs.root)
    fsi = struct.unpack_from('<I', fs._read(1, 1), 488)[0]
    free = sum(1 for c in range(2, fs.nclus + 2) if fs.fat[c] & 0x0FFFFFFF == 0)
    geo = [fs.reserved, fs.data, fs.spc]
    fs.close()
    import stage
    from vdev_sliceview import BOOT_MS
    vp.card.f.close()
    vp2, _ = stage.stage(ppf, None, None, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, keep_sd=True)
    return {'copies': copies, 'pool': ents, 'boot_pool': pool_of(vp2), 'log': log, 'geo': geo, 'fsinfo': [fsi, free],
            'owner': {str(k): v for k, v in owner.items()}, 'maxch': maxch}


def commands(r):
    """the load's card commands, as stock's driver issues them: per kind and per file"""
    reserved, data, spc = r['geo']
    owner = {int(k): v for k, v in r['owner'].items()}
    tot, per = {}, {}
    for op, buf, lba, cnt in r['log']:
        cmds = cnt if buf & 3 else 1
        where = 'fsinfo' if lba < reserved else 'fat' if lba < data else owner.get((lba - data) // spc + 2, 'free')
        kind = op + ('meta' if where in ('fsinfo', 'fat', 'dir') and op == 'W' else '')
        t = tot.setdefault(kind, [0, 0])
        t[0] += cmds
        t[1] += cnt
        key = (op, where if where in ('fsinfo', 'fat', 'dir', 'free') else where.rpartition('/')[2])
        p = per.setdefault(key, [0, 0, 0])    # commands, sectors, single-sector commands of an unaligned buffer
        p[0] += cmds
        p[1] += cnt
        p[2] += cnt if buf & 3 else 0
    ms = sum(COST[k] * v[0] + COST['sector'] * v[1] for k, v in tot.items())
    return tot, per, ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--ref')
    ap.add_argument('--run-to')                   # (internal: one image's run, in its own process)
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.run_to:
        json.dump(run(a.ppf, os.environ['VPLAY_DIR']), open(a.run_to, 'w'))
        return 0
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def child(ppf, work):
        to = os.path.join(work, 'run.json')
        os.makedirs(work, exist_ok=True)
        with open(os.path.join(work, 'log.txt'), 'w') as f:
            subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--run-to', to], check=True,
                           env=dict(os.environ, VPLAY_DIR=work), stdout=f, stderr=subprocess.STDOUT)
        return json.load(open(to))
    got = child(a.ppf, os.path.join(base, 'loadfast'))
    maxch = got['maxch']
    src = {n: wav(fr, ch, bps, i) for i, (f, n, fr, ch, bps) in enumerate(PACK)}
    names = [n[:-4] for _, n, *_ in PACK]
    pool = got['pool']
    check(f'the pack in the pool ({len(PACK)} samples)', sorted(pool) == sorted(names), str(sorted(pool)))
    bad = []
    for _, n, fr, ch, bps in PACK:
        p = pool.get(n[:-4])
        if p and bps == 2 and ch <= maxch:       # (a 16-bit file the pool keeps as it is: the file's frames, planar)
            import numpy as np
            x = np.frombuffer(src[n][44:], '<i2').reshape(-1, ch)[:len(bytes.fromhex(p[3])) // 2 // ch]
            if bytes.fromhex(p[3]) != x.T.copy().tobytes():
                bad.append(n)
    al = {n: pool[n[:-4]][2] & 3 for _, n, fr, ch, bps in PACK if ch == 1 and n[:-4] in pool}
    check(f'the 16-bit files\' data in the pool as in the files (the mono ones at pool address mod 4: {al})',
          not bad and 2 in al.values(), f'differ: {bad}')
    bad = []
    for _, n, fr, ch, bps in PACK:
        p = pool.get(n[:-4])
        cp = next((bytes.fromhex(v) for k, v in got['copies'].items() if k.endswith(' ' + n)), None)
        if not p or cp is None:
            bad.append(f'{n}: no copy')
            continue
        frames, nch, _, hx = p
        streamed = frames > RES and frames * nch * 2 >= ST_MIN
        dl = frames * nch * 2
        hd = struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', dl + (36 if streamed else 44), b'WAVE', b'fmt ', 16, 1, nch,
                         44100, 44100 * nch * 2, nch * 2, 16, b'data', dl)
        import numpy as np
        body = np.frombuffer(bytes.fromhex(hx), '<i2').reshape(nch, -1).T.copy().tobytes()  # (the pool's channels
        if streamed and bps == 2 and ch == nch:                                               # interleaved; streamed:
            body = src[n][44:]                    # its start, or a 16-bit file kept as it is: the file's data)
        if cp[:44] != hd or len(cp) != 44 + dl or cp[44:44 + len(body)] != body:
            bad.append(f'{n}: {len(cp)} bytes, header {cp[:44] == hd}')
    check('every workspace copy as stock\'s writer makes it (its header, the pool\'s data; streamed: the whole file)',
          not bad, '; '.join(bad))
    fsi, free = got['fsinfo']
    check(f'FSInfo\'s free count is the FAT\'s ({free} clusters)', fsi == free, f'FSInfo {fsi}')
    diff = sorted(n for n in set(pool) | set(got['boot_pool']) if pool.get(n) != got['boot_pool'].get(n))
    check('a power cycle: the workspace load puts the same samples in the pool, byte for byte', not diff, str(diff))
    tot, per, ms = commands(got)
    mb = sum(len(v) for v in src.values()) / 2 ** 20
    print(f'  {mb:.2f} MB of WAVs: ' + ', '.join(f'{k} {v[0]} cmds / {v[1]} sectors' for k, v in sorted(tot.items())) +
          f'; {sum(v[0] for v in tot.values()) / mb:.0f} commands per MB, card time {ms / 1000:.2f} s modelled '
          f'({ms / 1000 / mb:.2f} s per MB)')
    for (op, f), v in sorted(per.items()):
        print(f'    {op} {f:24} {v[0]:5} cmds {v[1]:6} sectors' + (f' ({v[2]} unaligned)' if v[2] else ''))
    over = []
    for _, n, fr, ch, bps in PACK:
        p = pool.get(n[:-4])
        cp = next((k for k in got['copies'] if k.endswith(' ' + n)), None)
        if not p or not cp:
            continue
        size = 44 + p[0] * p[1] * 2
        w = per.get(('W', cp), [0, 0, 0])
        if w[0] > -(-size // CLUSTER) + 2 or w[2]:
            over.append(f'copy {cp}: {w[0]} writes for {size} bytes')
        rd = per.get(('R', n), [0, 0, 0])
        if ch == 1 and bps == 2 and p[2] & 3 and (rd[2] or rd[0] > -(-len(src[n]) // CLUSTER) + 3):
            over.append(f'{n}: {rd[0]} reads ({rd[2]} unaligned sectors)')
    check('a copy at most one data write per 32 KB (+ its first and last sector), a mono file 2 mod 4 in the pool read '
          'in at most one per 32 KB (+ its first sector), none sector by sector', not over, '; '.join(over))
    fat = per.get(('W', 'fat'), [0])[0]
    check(f'the FAT written at most 8 times per folder and copy ({fat} writes)', fat <= 8 * (2 + len(PACK)), str(fat))
    if a.ref:
        sha = hashlib.sha256(open(a.ref, 'rb').read()).hexdigest()[:12]
        ref = os.path.join(base, 'loadfast_ref', sha)
        want = json.load(open(os.path.join(ref, 'run.json'))) if os.path.exists(os.path.join(ref, 'run.json')) else \
            child(a.ref, ref)
        diff = sorted(n for n in set(want['copies']) | set(got['copies']) if want['copies'].get(n) != got['copies'].get(n))
        check(f'every workspace copy byte for byte the reference image\'s ({len(want["copies"])} files)', not diff,
              ', '.join(diff))
        diff = sorted(n for k in ('pool', 'boot_pool') for n in set(want[k]) | set(got[k]) if want[k].get(n) != got[k].get(n))
        check('the pool byte for byte the reference image\'s, after the load and after the power cycle (every sample\'s '
              'data, length, channels, place)', not diff, ', '.join(diff))
        rt, _, rms = commands(want)
        print(f'  the reference: {sum(v[0] for v in rt.values()) / mb:.0f} commands per MB, card time {rms / 1000:.2f} s '
              f'modelled; ' + ', '.join(f'{k} {v[0]} cmds' for k, v in sorted(rt.items())))
    streamed = [(f, n) for f, n, fr, ch, bps in PACK if fr > RES and fr * ch * 2 >= ST_MIN]
    if streamed:                                  # a card read fails in the middle of the first streamed copy
        f, n = streamed[0]
        good = next((bytes.fromhex(v) for k, v in got['copies'].items() if k.endswith(' ' + n)), bytes(44))
        dl = struct.unpack_from('<I', good, 40)[0]    # (the whole copy's data: the board's channels)
        work = os.path.join(base, 'loadfast_fail')
        shutil.rmtree(work, ignore_errors=True)
        os.environ.update(LOADFAST_FAIL=f'/Sample Packs/T/{f}/{n}', LOADFAST_SNAPDIR=os.path.join(base, 'loadfast'))
        bad = child(a.ppf, work)
        del os.environ['LOADFAST_FAIL'], os.environ['LOADFAST_SNAPDIR']
        cp = next((bytes.fromhex(v) for k, v in bad['copies'].items() if k.endswith(' ' + n)), b'')
        k = struct.unpack_from('<I', cp, 40)[0] if len(cp) >= 44 else -1
        check(f"a read failing in the copy of {n}: its header says the frames written ({k} of {dl} bytes), the good copy's",
              cp[:4] == b'RIFF' and 0 <= k < dl and k % 4 == 0 and struct.unpack_from('<I', cp, 4)[0] == k + 36 and
              cp[44:44 + k] == good[44:44 + k], f'{len(cp)} bytes, data {k}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
