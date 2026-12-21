#!/usr/bin/env python3
"""Synth presets per step (patchsw.c; user 2026-12-01) on the virtual Play+: the switch itself.
Two patches saved on the card (the store's save call), as on hardware. Track 9 (Synth 1): step 1 a trig without a
Patch lock; step 5 held, key 3 (the PATCH row), knob 2 +1: the trig's Patch lock, no patch picker, the synth's own
patch unchanged (hardware 2026-12-04: the picker loaded the pick into the synth, every trig changed), the PATCH box
showing the held trig's patch; the tick loads it into the cache from the card; playing, the instrument holds:
  * its own patch from step 1, the cached one from step 5 (just before its note), its own again when step 1 comes round
  * the cached patch's reference: the cache's own plus the instrument's while it plays (nothing freed in the interrupt)
  * a queued pattern's lock cached before it plays; the pool's insert with room to spare: no entry goes (no fixed
    number either); short of room: every entry no instrument plays goes, reloaded when there is room again
  * a patch saved later (the list reorders): after the Menu closes, the cached ones keyed by their names' places again
  * eight steps locked to eight patches: all made in the patch heap (SDRAM, the pool's end lowered for it, its header
    linking to the arena), stock's DTCM heap untouched, no out-of-memory stop, no toast; nothing locked or held any
    more: the pool's insert gives all of it back; the pool full: a toast, the trig plays the synth's own patch
usage: vdev_patchsw.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

APP = 0x20018c18
MGR = APP + 0x270c
PS_PSW = 6
SCR = 0x81fff000
STR = SCR + 0x200                                    # a std::string for the store's save


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import hle
    import flows
    import unicorn.arm_const
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    for ln in open(os.path.join(os.path.dirname(a.ppf), 'link.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    hle.enable_audio(vp)

    def params(t, k):
        trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, t, 0)
        st = vp.call_fn(vp.r32(vp.r32(trk)), trk, k)
        vp.mu.mem_write(SCR, b'\0\0')
        ok = vp.call_fn(vp.r32(vp.r32(st) + 0x18), st, 15, SCR) & 0xff
        return struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0] if ok else None

    s.run_ms(300)
    store = vp.r32(MGR + 0xcb4)                      # two saved patches: the store's save (vt +0x10, the own patch)
    for nm in (b'PatchA', b'PatchB'):
        vp.mu.mem_write(STR, struct.pack('<II', STR + 8, len(nm)) + nm + b'\0' * (16 - len(nm)))
        vp.call_fn(vp.r32(vp.r32(store) + 0x10), store, STR, vp.r32(MGR + 0xc))
    slotname = lambda: bytes(vp.mu.mem_read(vp.r32(MGR + 0x14), vp.r32(MGR + 0x18))).decode('latin1')  # noqa: E731
    name0 = slotname()
    vp.inputs.button(10, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)                           # bank 2
    vp.inputs.button(10, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # track 9 (Synth 1)
    s.pad(0, 0, hold_ms=40, after_ms=200)
    s.pad(0, 4, hold_ms=40, after_ms=200)
    s.touch(2)
    s.run_ms(400)
    vp.inputs.pad(0, 4, 0)                           # step 5 held, then key 3 (the PATCH row), knob 2 +1
    s.run_ms(100)
    s.tap(3, after_ms=300)
    s.knob(2, 1, after_ms=400)
    box = ' '.join(d.texts())
    vp.inputs.pad(0, 4, 1)
    s.run_ms(300)
    lock = params(8, 4)
    check('step 5 has a Patch lock (1), step 1 none', lock == 1 and params(8, 0) is None, f'{lock} {params(8, 0)}')
    check('the synth\'s own patch unchanged (no picker)', slotname() == name0, f'{slotname()!r} was {name0!r}')
    check('the PATCH box shows the held trig\'s patch', 'PatchB' in box, box[:200])

    s.run_ms(400)                                    # the tick: step 5's patch from the card into the cache
    ps = vp.r32(vp.call_fn(sym['cfw_pages_slot'] | 1, PS_PSW, 1))
    # struct psw (patchsw.c): n +8, the table +16: {u8 slot, model, used, _, u16 idx, _, patch, control block, name hash}
    def ents():                                      # (slot, model, idx, patch, control block, hash)
        c = vp.r32(ps + 16)
        return [(e[0], e[1]) + e[3:] for e in (struct.unpack('<BBBxHxxIII', bytes(vp.mu.mem_read(c + 20 * i, 20)))
                                               for i in range(vp.r32(ps + 8)))]
    pool = vp.call_fn(sym['cfw_app_pool'] | 1, APP)
    pend = lambda: vp.r32(pool + 0xc) + 2 * vp.r32(pool + 0x10)  # noqa: E731  (the pool's end: data + capacity)

    def short(fn):                                   # fn() with the pool's samples up to 64 KB under its end
        used0 = vp.r32(pool + 0x14)
        vp.mu.mem_write(pool + 0x14, struct.pack('<I', pend() - 0x10000))
        fn()
        vp.mu.mem_write(pool + 0x14, struct.pack('<I', used0))
    ent = ents()
    hit = next((e for e in ent if e[0] == 0 and e[2] == lock), None)
    patch, cb = (hit[3], hit[4]) if hit else (0, 0)
    check('the tick loaded step 5\'s patch from the card into the cache', patch != 0 and cb != 0, str(ent))

    inst = vp.r32(MGR + 4)
    own = vp.r32(MGR + 0xc)
    trace = []
    s.tap(8, hold_ms=40, after_ms=100)
    for i in range(44):                              # 2.2 s: past step 5 (0.5 s) and the loop's restart (2 s)
        s.run_ms(50)
        trace.append(vp.r32(inst + 0x5a4))
    s.tap(8, hold_ms=40, after_ms=300)
    early, mid, late = trace[3], trace[20], trace[-1]
    check('step 1 plays with the synth\'s own patch', early == own, f'{early:#x} own {own:#x}')
    check('step 5 plays with the cached patch', mid == patch, f'{mid:#x} want {patch:#x}')
    check('step 1 again: the own patch back', late == own, f'{late:#x}')
    check('the cached patch is still owned by the cache (never freed)', cb and vp.r32(cb + 4) >= 1, str(cb and vp.r32(cb + 4)))

    # a queued pattern's locks are cached before it plays (the tick also reads the other buffer while a switch is
    # queued): pattern 2 gets track 9 step 1 locked to another patch (pattern mode, key 2: its pads switch / queue)
    import boards
    pm = APP + boards.of(vp).APP_PATMGR

    def pattern(k, after_ms=500):                    # pattern mode, pattern k's pad, back to the steps
        s.tap(2, after_ms=400)
        s.pad(0, k, hold_ms=60, after_ms=after_ms)
        s.tap(2, after_ms=400)
    pattern(1)
    vp.inputs.pad(0, 0, 0)                           # track 9 step 1: a trig, its Patch locked (two detents)
    s.run_ms(100)
    s.knob(2, 2, after_ms=400)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(300)
    lock2, on2 = params(8, 0), vp.r32(pm + 0x1c)
    pattern(0)
    # pattern 2 was shown: its lock was cached. Its entry out, entries no pattern locks added (failed loads of synth 3's
    # patches 100..)
    keep = [e for e in ents() if not (e[0] == 0 and e[2] == lock2)]
    full = keep + [(2, 0, 100 + i, 0, 0, 0) for i in range(min(4, vp.r32(ps + 12) - len(keep)))]
    vp.mu.mem_write(vp.r32(ps + 16), b''.join(struct.pack('<BBBxHxxIII', e[0], e[1], 0, *e[2:]) for e in full))
    vp.mu.mem_write(ps + 8, struct.pack('<I', len(full)))
    cached = lambda v: any(e[0] == 0 and e[2] == v for e in ents())  # noqa: E731
    s.run_ms(400)
    before = cached(lock2)
    s.tap(8, hold_ms=40, after_ms=200)               # play pattern 1
    pattern(1, after_ms=100)                         # queues pattern 2 (it starts at the end of pattern 1, 2 s)
    s.run_ms(300)
    queued, playing = vp.r32(pm + 0x28), vp.r32(pm + 0x1c)
    check('a queued pattern\'s patch lock is cached before it plays', on2 == 1 and lock2 is not None and lock2 != lock
          and not before and queued == 1 and playing == 0 and cached(lock2),
          f'pattern 2 {on2} lock2 {lock2} lock {lock} before {before} queued {queued} playing {playing} now {cached(lock2)}')
    pre = ents()
    vp.call_fn(sym['cfw_psw_room'] | 1)              # (the pool's insert asks it first)
    mid = ents()
    check('the pool\'s insert with room to spare: no entry goes', mid == pre and sum(e[0] == 2 for e in mid) == len(full)
          - len(keep), f'{pre} -> {mid}')
    short(lambda: vp.call_fn(sym['cfw_psw_room'] | 1))
    left = [e + (e[4] and vp.r32(e[4] + 4),) for e in ents()]  # (+ its references then)
    s.run_ms(700)
    back = [e for e in ents() if e[0] == 0 and e[2] in (lock, lock2) and e[3]]
    check('short of room: every entry no instrument plays goes; room again: the shown pattern\'s lock reloads',
          not any(e[0] == 2 for e in left) and all(e[6] > 1 for e in left) and bool(back), f'{mid} -> {left} -> {back}')
    s.tap(8, hold_ms=40, after_ms=300)

    # a patch saved later: the store's list reorders (or not: by name); after the Menu closes, the entries' indices
    # follow their names
    def names():
        out = []
        for i in range(4):
            vp.mu.mem_write(ps + 50, b'\0')           # nm_slot: cfw_psw_name's last name forgotten (read again)
            p = vp.call_fn(sym['cfw_psw_name'] | 1, 0, i)
            out.append(bytes(vp.mu.mem_read(p, 8)).split(b'\0')[0].decode() if p else None)
        return out
    vp.mu.mem_write(STR, struct.pack('<II', STR + 8, 3) + b'Aaa' + b'\0' * 13)
    vp.call_fn(vp.r32(vp.r32(store) + 0x10), store, STR, vp.r32(MGR + 0xc))
    after = names()
    flows.open_menu(s)
    flows.close_menu(s)
    s.run_ms(700)
    at = next((e[2] for e in ents() if e[3] == patch), None)
    check('a patch saved later: the cached patch keyed by its name\'s place again', 'PatchB' in after and
          at == after.index('PatchB'), f'list {after} entry at {at}')

    # a patch costs ~9.6 KB, more than stock's DTCM heap can spare (its operator new stops the device when it runs out:
    # all pads red, hardware 2026-12-14): eight steps locked to eight patches, all made in the patch heap (SDRAM)
    def heap_free():                                 # stock's DTCM heap: above the break, plus its free list (during
        c = vp.r32(0x20039b54)                       # a load the patch heap's is installed, stock's waits at +20)
        f, c, n = 0x2005ca64 - vp.r32(0x2003b198), c if c < 0x80000000 else vp.r32(ps + 20), 0
        while c and n < 1024:
            f, c, n = f + vp.r32(c), vp.r32(c + 4), n + 1
        return f
    for i in range(6):
        nm = b'Pm%02d' % i
        vp.mu.mem_write(STR, struct.pack('<II', STR + 8, len(nm)) + nm + b'\0' * (16 - len(nm)))
        vp.call_fn(vp.r32(vp.r32(store) + 0x10), store, STR, vp.r32(MGR + 0xc))
    pattern(0)                                       # pattern 1 shown (pattern 2 played last)
    for k in (1, 2, 3, 5, 6, 7):
        s.pad(0, k, hold_ms=40, after_ms=100)        # trigs on steps 1..8 (1 and 5 had them)
    for k in range(8):
        trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, 8, 0)
        st = vp.call_fn(vp.r32(vp.r32(trk)), trk, k)
        vp.call_fn(vp.r32(vp.r32(st) + 0x10), st, 15, k)  # step k+1: patch k of the list
    dtcm0 = heap_free()
    low, stop, told = dtcm0, False, False
    for i in range(30):                              # 4.5 s: a load (at most) every 300 ms
        s.run_ms(150)
        pc = vp.mu.reg_read(unicorn.arm_const.UC_ARM_REG_PC)
        stop |= 0x600ad664 <= pc < 0x600ad6b0
        low, told = min(low, heap_free()), told or any('Memory full' in t for t in d.texts())
    got = {e[2]: e for e in ents() if e[0] == 0 and e[3]}
    check('eight patch locks: the device never stops, no toast, stock\'s DTCM heap untouched',
          not stop and not told and low >= dtcm0 - 1024, f'stopped {stop} told {told} DTCM free {dtcm0} -> lowest {low}')
    check('the eight patches cached, made in the patch heap (SDRAM)', all(k in got and got[k][3] >= 0x80000000 and
          got[k][4] >= 0x80000000 for k in range(8)), f'{sorted(got)} {ents()}')
    check('the patch heap\'s blocks deleted during the loads back in its list (later +84 empty)', vp.r32(ps + 84) == 0,
          f'{vp.r32(ps + 84):#x}')
    lo, hi = vp.r32(ps + 32), vp.r32(ps + 36)
    check('the pool\'s end lowered for the patch heap, its header linking up to the arena; FreePlay\'s states found',
          pend() == lo < hi and hi - lo >= 8 * 9000 and vp.r32(lo + 4) == 0x50484541 and lo + vp.r32(lo) == hi and
          vp.r32(hi + 4) == 0x41524e41 and vp.r32(vp.call_fn(sym['cfw_pages_slot'] | 1, PS_PSW, 1)) == ps,
          f'pool end {pend():#x} heap {lo:#x}..{hi:#x}')

    # nothing locks or holds the patches any more (an empty pattern; a trig without a lock gives the synth its own
    # patch back): the pool's insert asks for room, the patch heap gives all of it back
    pattern(2)
    s.pad(0, 0, hold_ms=40, after_ms=100)
    trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, 8, 0)
    vp.call_fn(sym['cfw_psw_note'] | 1, vp.call_fn(vp.r32(vp.r32(trk)), trk, 0))
    s.run_ms(400)
    own_back = vp.r32(inst + 0x5a4) == own
    short(lambda: vp.call_fn(sym['cfw_psw_room'] | 1))

    def blocks():                                    # the patch heap's blocks still taken: (address, size, 3 words)
        lo, hi, free, c, out = vp.r32(ps + 32), vp.r32(ps + 36), set(), vp.r32(ps + 20), []
        while c:
            free.add(c)
            c = vp.r32(c + 4)
        c = lo + 16
        while lo < c < hi and len(out) < 40:
            n = vp.r32(c)
            if c not in free:
                out.append((hex(c), n, [hex(vp.r32(c + 4 + 4 * i)) for i in range(3)]))
            c += max(n, 4)
        return out
    check('nothing locked or held, the pool short of room: the cache empties, the pool\'s end back at the arena',
          own_back and vp.r32(ps + 8) == 0 and vp.r32(ps + 32) == vp.r32(ps + 36) == pend() == hi and
          vp.r32(vp.call_fn(sym['cfw_pages_slot'] | 1, PS_PSW, 1)) == ps and heap_free() >= dtcm0 - 1024,
          f'own {own_back} entries {vp.r32(ps + 8)} heap {vp.r32(ps + 32):#x}..{vp.r32(ps + 36):#x} end {pend():#x} '
          f'taken {blocks()}')

    # the pool full (its samples up to its end): a lock's patch is not loaded, a toast says so; room again: it loads
    used0 = vp.r32(pool + 0x14)
    vp.mu.mem_write(pool + 0x14, struct.pack('<I', pend() - 256))
    pattern(0)
    told, stop = False, False
    for i in range(6):
        s.run_ms(150)
        pc = vp.mu.reg_read(unicorn.arm_const.UC_ARM_REG_PC)
        stop |= 0x600ad664 <= pc < 0x600ad6b0
        told = told or any('Memory full' in t for t in d.texts())
    n_full = sum(1 for e in ents() if e[3])
    vp.mu.mem_write(pool + 0x14, struct.pack('<I', used0))
    s.run_ms(700)
    check('the pool full: no patch loaded, the toast says so, the device runs on; room again: the lock loads',
          told and not stop and n_full == 0 and any(e[3] for e in ents()), f'told {told} stop {stop} loaded {n_full} '
          f'then {sum(1 for e in ents() if e[3])}')

    # the whole track selected (its pad), PATCH (key 3), the encoder: every trig gets the lock; the box names that patch
    # as holding one of the trigs does (hardware 2026-12-17: trigs on another synth, the box kept stock's "Init")
    pattern(3)
    for c in (0, 2):
        s.pad(0, c, hold_ms=40, after_ms=200)
    s.pad(0, 19, hold_ms=40, after_ms=300)
    s.tap(3, after_ms=300)
    vp.eve.cmd_log.clear()
    s.turn(1, after_ms=500)
    whole, locks = d.texts(), (params(8, 0), params(8, 2))
    pn = vp.call_fn(sym['cfw_psw_name'] | 1, 0, locks[0]) if locks[0] is not None else 0   # (Synth 1's list)
    name = bytes(vp.mu.mem_read(pn, 24)).split(b'\0')[0].decode('latin1') if pn else None
    check('the whole track selected, the encoder on PATCH: every trig locked alike, the box names that patch',
          locks[0] is not None and locks[0] == locks[1] and name and name in whole,
          f'locks {locks} name {name!r} whole {whole[-8:]}')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
