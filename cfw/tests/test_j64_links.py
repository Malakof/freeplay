#!/usr/bin/env python3
"""Check Vary Links in the linked ARM planner and Save path.

python3 cfw/tests/test_j64_links.py BUILD_ROOT [--off]
Compare the Off digests with --off on the original release. Track methods
use synthetic fixtures. vdev_j64_links runs actual panel actions.
"""

from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import sys
from unicorn import UC_HOOK_BLOCK
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def paths(notes, amount):
    """Independent enumeration including nonconsecutive triples."""
    take = (len(notes)*amount+50)//100
    out = set()
    for i, j, k in combinations(range(min(take+1, len(notes))), 3):
        if notes[i] == notes[j] == notes[k]:
            out.add(notes[:i] + notes[j:k] + notes[i:j] + notes[k:])
    return out - {notes}


def edges(notes):
    return Counter(zip(notes, notes[1:]+notes[:1]))


def run(root, profile, baseline):
    image = root / (PLUS if profile == PLUS else K66) / ('PlayPlus_FreePlay.ppf' if profile == PLUS
                                                         else 'PolyendPlay_FreePlay.ppf')
    print(profile, image.name, sha256(image.read_bytes()).hexdigest())
    d = Probe(root, profile)
    # settings_set reaches the Randomize object through fw_app_obj.
    # Place the fixture there too, keeping the stock sequencer stub.
    app = d.b.sym('fw_app_obj')
    d.e.w32(app+d.b.APP_SEQ_PTR, d.e.r32(d.app+d.b.APP_SEQ_PTR))
    d.e.w32(app+d.b.APP_PATMGR+d.b.PM_PROJECT, d.project)
    d.app = app
    saved = d.load()
    e, b = d.e, d.b
    buf = 0x2001e000
    track, vt, trvt, stvt = 0x20008800, 0x20008c00, 0x20008d00, 0x20008e00
    sel, rnd, pairs, plan = 0x20009000, app+b.APP_CTRL+b.CTRL_RND, 0x20009400, 0x2000a000
    def read(st, length):
        return bytes(e.mu.mem_read(st, length))

    def parameter(cpu, st, key, out, _):
        assert key in (b.SP_NOTE, b.SP_CHORD)
        if key == b.SP_NOTE and not cpu.r32(st+b.STEP_MASK) & (1 << b.SP_NOTE):
            return 0
        cpu.write(out, bytes([cpu.r8(st+4) if key == b.SP_NOTE else cpu.r8(st+5), 0]))
        return 1

    # As in test_j61_avoid, the object checks require a method in a real
    # code range. Only the fixture's vtables use these two spare addresses.
    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(track, trvt)
    e.w32(trvt+b.TRACK_VT_LEN, e.fake_fn(lambda *_: e.r32(track+4), 'length'))
    e.w32(trvt+b.TRACK_VT_SPEED_NUM, e.stub(d.sym['cfw_jam_cc'], lambda *_: 1))
    e.w32(stvt+b.STEP_VT_GET_PARAM, e.stub(d.sym['cfw_lfo_where'], parameter))
    e.w32(stvt+b.STEP_VT_IS_ON, e.fake_fn(lambda cpu, st, *_: cpu.r8(st+b.STEP_MASK+3) >> 7, 'is_on'))
    e.w32(rnd+b.RND_SEL, sel)
    e.w32(sel+b.SEL_PVIEW, buf)
    e.w32(sel+b.SEL_PAIRS, pairs)
    e.w32(rnd+b.RND_AMOUNT, 0x3f800000)
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    jam, x = d.call('cfw_jam_state'), d.call('cfw_thin_state')
    assert jam and x and e.r32(jam+4020) == 0
    e.w8(b.sym('cfw_ram')+0x33, 1)
    why = []
    e.stub(d.sym['cfw_toast'], lambda cpu, msg, *_: why.append(cpu.cstr(msg)))
    e.stub(d.sym['cfw_colors_refresh_pads'], lambda *_: 0)
    hashes = []
    for bank in (0, 1):
        t = 8*bank
        e.w8(sel+b.SEL_SYNTH_BANK, bank)
        e.w32(rnd+12, 3 if bank else 9)
        d.call('cfw_rnd_step', rnd, 60)
        first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE

        def step(i):
            return first+i*b.BUF_STEP_SIZE

        def row(notes):
            e.w32(track+4, len(notes))
            e.write(pairs, bytes(x for i in range(len(notes)) for x in (t, i)))
            e.w32(pairs+b.PAIRS_COUNT, len(notes))
            for i, pitch in enumerate(notes):
                st = step(i)
                e.w32(st, stvt)
                e.w8(st+4, pitch or 0)
                e.w8(st+5, 0)
                e.w32(st+b.STEP_MASK, ((1 << 31) | (1 << b.SP_NOTE)) if pitch is not None else 0)
            return read(first, len(notes)*b.BUF_STEP_SIZE)

        def prepare(notes, amount=100, seed=31337, dest=plan):
            d.call('prepare', dest, rnd, amount, seed)
            assert e.r32(dest+4) == seed and e.r32(dest+12) > 11
            assert read(dest+144, 2) == bytes([t+1, len(notes)])
            m = read(dest+16, len(notes))
            assert all(not x or x >= 128 and y is not None for x, y in zip(m, notes))
            return tuple(x-128 if x else y for x, y in zip(m, notes))

        def cost(notes):
            # Summed translated Thumb block sizes, not a cycle measurement.
            blocks = []
            h = e.mu.hook_add(UC_HOOK_BLOCK, lambda _cpu, _pc, n, _data: blocks.append(n))
            e.mu.ctl_flush_tb()
            try:
                prepare(notes)
            finally:
                e.mu.hook_del(h)
                e.mu.ctl_flush_tb()
            assert blocks
            return len(blocks), sum(blocks)

        branch = (48, 48, 55, 60)*4
        e.w32(jam+4020, 0)
        digest = sha256()
        for notes in ((48,), (48, 55), tuple(range(48, 63)), branch, branch*4):
            body = row(notes)
            for amount in (5, 50, 100):
                for seed in range(8):
                    prepare(notes, amount, seed)
                    assert e.r8(plan+208) == 0
                    digest.update(read(plan+16, 1024))
            assert read(first, len(body)) == body
        hashes.append(digest.hexdigest())
        print('Off', bank, hashes[-1], 'blocks, bytes', cost(branch*4), flush=True)
        if baseline:
            continue
        e.w32(jam+4020, 1)
        print('Links', bank, 'blocks, bytes', cost(branch*4), flush=True)
        unique = tuple(range(24, 88))
        row(unique)
        print('64 distinct', bank, 'blocks, bytes', cost(unique), flush=True)
        assert e.r8(plan+208) == 2
        total = changed = 0
        for n in range(1, 7):
            for notes in product((48, 55, 60), repeat=n):
                row(notes)
                choices = paths(notes, 100)
                result = prepare(notes)
                assert e.r8(plan+208) == (1 if choices else 2), (notes, choices)
                assert result in (choices or {notes}), (notes, result)
                total += 1
                changed += result != notes
        print('Short lines', bank, total, changed, flush=True)
        for notes in (branch[:15], branch, branch*4):
            body = row(notes)
            allowed = paths(notes, 100)
            seen = set()
            for seed in range(64):
                result = prepare(notes, seed=seed*2654435761 & 0xffffffff)
                assert result in allowed and result[::len(notes)-1] == notes[::len(notes)-1]
                assert Counter(result) == Counter(notes) and edges(result) == edges(notes)
                seen.add(result)
            assert len(seen) > 1 and read(first, len(body)) == body
            print('Seeds', bank, len(notes), len(seen), flush=True)

        notes = branch[:4]+(None,)+branch[4:]
        body = row(notes)
        for amount in range(1, 101):
            result = prepare(notes, amount)
            assert result[4] is None and e.r8(plan+208) == 1
            take = tuple(x for x in result if x is not None)
            assert take in (paths(branch, amount) or {branch})
        assert read(first, len(body)) == body
        for kind in ['selection', 'missing', 'lock'] + (['chord', 'No Note'] if bank else []):
            row(notes)
            if kind == 'selection':
                e.w32(pairs+b.PAIRS_COUNT, len(notes)-1)
            elif kind == 'missing':
                e.w32(step(1)+b.STEP_MASK, 1 << 31)
            elif kind == 'lock':
                e.w32(step(1)+b.STEP_MASK, 9 << 28)
            elif kind == 'chord':
                e.w8(step(1)+5, 1)
            else:
                e.w8(step(1)+4, 0)
            assert prepare(notes) == notes and e.r8(plan+208) == 2, kind

        for kind in ['lock'] + (['chord'] if bank else []):
            row(notes)
            e.w32(rnd+b.RND_AMOUNT, 0x3f800000)
            e.w32(rnd+b.RND_SEED, 31337)
            active = x+8
            assert e.r32(x+4) == 0
            preview = prepare(notes)
            e.write(active, read(plan, 1040))
            assert preview != notes and e.r8(active+208) == 1
            e.w32(jam+4020, 0)
            assert prepare(notes) == preview and e.r8(plan+208) == 1
            # A lock or chord replaces a rest after publication. The old
            # selection and eligible pitches still match on each side.
            e.w32(step(4)+b.STEP_MASK, (9 << 28) if kind == 'lock' else (1 << 31) | (1 << b.SP_NOTE))
            e.w8(step(4)+4, 60)
            e.w8(step(4)+5, int(kind == 'chord'))
            before = read(first, len(body))
            assert d.call('cfw_thin_apply', rnd, buf) == 0
            assert why[-1] == 'Source changed' and not e.r32(active+8) and not e.r32(rnd+b.RND_AMOUNT)
            assert read(first, len(body)) == before
            e.w32(jam+4020, 1)
        e.w32(rnd+b.RND_AMOUNT, 0x3f800000)
        assert read(d.save, SIZE) == saved
        print('PASS', profile, bank, 'prefix, holes, frozen rule and Save refusal', flush=True)
    if not baseline:
        # Keep the actual selection and buffer addresses, pitches, seed
        # and amount across Open. No stock call resets the amount for us.
        e.stubs.pop(d.sym['cfw_thin_tick'] & ~1)
        now = 35000
        def tick():
            nonlocal now
            now += 50
            e.w32(b.sym('fw_millis'), now)
            d.call('cfw_mod_tick', app)

        def state():
            active = x+8+e.r32(x+4)*1040
            return (e.r32(jam+4020), e.r32(rnd+b.RND_AMOUNT), e.r32(active+8),
                    e.r8(active+208), e.r8(x+2094))

        body = row(branch)
        full = 0x3f800000
        for name, operation, directory in [('Open', 0, b'/Projects'), ('Carry', 1, b'/Projects'),
                                             ('New', 2, b'/')]:
            e.w32(rnd+b.RND_AMOUNT, 0)
            tick()
            e.w32(jam+4020, 1)
            e.w32(rnd+b.RND_AMOUNT, full)
            e.w32(rnd+b.RND_SEED, 31337)
            tick()
            assert state() == (1, full, full, 1, 0)
            e.w32(d.project+0x18, operation)
            e.write(d.project+b.PROJ_NAME, name.encode().ljust(32, bytes(1)))
            e.write(d.project+b.PROJ_DIR, directory+bytes(1))
            for _ in range(2):
                tick()
                if operation == 1:
                    assert state() == (1, full, full, 1, 0)
                else:
                    assert state()[:3] == (0, 0, 0), (name, state())
                    assert not state()[4] and not d.call('cfw_vary_live', rnd, first, 0)
                assert read(first, len(body)) == body and read(d.save, SIZE) == saved
        print('PASS', profile, 'active Links, Open, Save As, New, same buffer and selection', flush=True)
    return hashes


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) not in (2, 3) or len(sys.argv) == 3 and sys.argv[2] != '--off':
        raise SystemExit(__doc__)
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    results = [run(Path(sys.argv[1]), target, '--off' in sys.argv) for target in (PLUS, RT, K66)]
    assert results[0] == results[1] == results[2]
