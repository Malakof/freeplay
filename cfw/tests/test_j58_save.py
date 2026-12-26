#!/usr/bin/env python3
"""Exercise linked Vary publication, preflight and write on both banks.

python3 cfw/tests/test_j58_save.py BUILD_ROOT
The fixture supplies the row, step methods, screen ownership and clock.
Use vdev_j58_return for the stock history and vdev_j79_held for Jack.
"""
from hashlib import sha256
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66

FULL, SMALL = 0x3f800000, 0x3c23d70a


def run(root, profile):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(profile, image.name, sha256(image.read_bytes()).hexdigest())
    d = Probe(root, profile)
    e, b = d.e, d.b
    d.load()
    app = b.sym('fw_app_obj')
    rnd = app + b.APP_CTRL + b.CTRL_RND
    buf, sel, pairs = 0x2001e000, 0x20009000, 0x20009400
    track, vt, trvt, stvt = 0x20008800, 0x20008c00, 0x20008d00, 0x20008e00
    thin = d.call('cfw_thin_state')
    assert thin and d.call('cfw_jam_state')
    writes, messages = [], []

    def parameter(cpu, st, key, out, _):
        assert key in (b.SP_NOTE, b.SP_CHORD)
        if key == b.SP_NOTE and not cpu.r32(st + b.STEP_MASK) & (1 << key):
            return 0
        cpu.write(out, bytes([cpu.r8(st + (4 if key == b.SP_NOTE else 5)), 0]))
        return 1

    def write(cpu, st, key, value, _):
        assert key == b.SP_NOTE and cpu.r8(st + 4) != value
        writes.append((st, value))
        cpu.w8(st + 4, value)
        return 0

    # As in test_j64_links, the two method addresses must fall in the code range.
    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(track, trvt)
    e.w32(trvt + b.TRACK_VT_LEN, e.fake_fn(lambda *_: e.r32(track + 4), 'length'))
    e.w32(trvt + b.TRACK_VT_SPEED_NUM, e.stub(d.sym['cfw_jam_cc'], lambda *_: 1))
    e.w32(stvt + b.STEP_VT_GET_PARAM, e.stub(d.sym['cfw_lfo_where'], parameter))
    e.w32(stvt + b.STEP_VT_SET_PARAM, e.fake_fn(write, 'set'))
    e.w32(stvt + b.STEP_VT_IS_ON, e.fake_fn(lambda *_: 1, 'is_on'))
    e.w32(rnd + b.RND_SEL, sel)
    e.w32(sel + b.SEL_PVIEW, buf)
    e.w32(sel + b.SEL_PAIRS, pairs)
    e.w8(b.sym('cfw_ram') + 51, 1)
    del e.stubs[d.sym['cfw_thin_tick'] & ~1]
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    e.stub(d.sym['cfw_toast'], lambda cpu, msg, *_: messages.append(cpu.cstr(msg)))
    for fn in ('cfw_colors_refresh_pads', 'cfw_seq_playing'):
        e.stub(d.sym[fn], lambda *_: 0)
    for fn in ('cfw_vary_page', 'cfw_vary_editor'):
        e.stub(d.sym[fn], lambda *_: 1)

    def plan():
        return thin + 8 + 1040 * e.r32(thin + 4)

    def publish(seed, amount=FULL):
        e.w32(rnd + b.RND_AMOUNT, amount)
        e.w32(rnd + b.RND_SEED, seed)
        clock = b.sym('fw_millis')
        e.w32(clock, e.r32(clock) + 35)
        d.call('cfw_thin_tick', thin, rnd)
        return tuple(v - 128 if v else n for v, n in zip(e.mu.mem_read(plan() + 16, len(notes)), notes))

    def grid():
        return bytes(e.mu.mem_read(cells[0], b.BUF_STEP_SIZE * len(cells)))

    def check(refused, reason=None):
        data = grid()
        before = e.r32(rnd + b.RND_SEED)
        messages.clear()
        assert d.call('cfw_vary_refuse', rnd) == refused, (reason, messages)
        assert not writes and grid() == data and before == e.r32(rnd + b.RND_SEED)
        assert messages == ([reason] if reason else []), messages

    for bank in (0, 1):
        t = 8 * bank
        e.w8(sel + b.SEL_SYNTH_BANK, bank)
        e.w32(rnd + 12, 3 if bank else 9)
        d.call('cfw_rnd_step', rnd, 60)
        assert d.call('cfw_is_vary', rnd)
        notes = (48, 52, 55, 60)
        cells = [buf + b.BUF_STEP0 + t * b.BUF_TRACK_STRIDE + i * b.BUF_STEP_SIZE for i in range(4)]

        def reset():
            e.write(thin, bytes(2096))
            e.write(pairs, bytes(v for i in range(4) for v in (t, i)))
            e.w32(pairs + b.PAIRS_COUNT, 4)
            e.w32(track + 4, 4)
            for cell, pitch in zip(cells, notes):
                e.w32(cell, stvt)
                e.w8(cell + 4, pitch)
                e.w8(cell + 5, 0)
                e.w32(cell + b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
            writes.clear()

        reset()
        for amount in (0, 0x32c00000):
            publish(1, amount)
            check(True, 'Vary 0% - No edit')
        publish(1, SMALL)
        check(True, 'Vary no edit')
        assert e.r32(rnd + b.RND_AMOUNT) == SMALL
        reset()
        e.w32(track + 4, 2)
        e.w32(pairs + b.PAIRS_COUNT, 2)
        assert any(publish(seed) == notes for seed in range(128))
        check(True, 'Vary no edit')
        assert e.r32(rnd + b.RND_AMOUNT) == FULL
        for change in ('pitch', 'selection', 'length', 'missing', 'none', 'unpublished', 'bank'):
            reset()
            publish(71)
            assert publish(31) != notes and e.r8(thin + 2094) == 2
            if change == 'pitch':
                e.w8(cells[3] + 4, 70)
            elif change == 'selection':
                e.w32(pairs + b.PAIRS_COUNT, 3)
            elif change == 'length':
                e.w32(track + 4, 3)
            elif change == 'missing':
                e.w32(cells[2] + b.STEP_MASK, 1 << 31)
            elif change == 'none':
                e.w32(pairs + b.PAIRS_COUNT, 0)
            elif change == 'bank':
                e.w8(sel + b.SEL_SYNTH_BANK, 1 - bank)
                publish(31)
                assert not e.r32(plan() + 8) and not e.r8(thin + 2094)
                check(False)
                e.w8(sel + b.SEL_SYNTH_BANK, bank)
                continue
            else:
                e.w32(plan() + 8, 0)
            reason = {'none': 'Select one track', 'unpublished': 'No preview'}.get(change, 'Source changed')
            check(True, reason)
            assert not e.r32(rnd + b.RND_AMOUNT) and not e.r32(plan() + 8)
            assert not e.r32(thin + 2092)
        for previous in (False, True):
            reset()
            a, z = publish(31), publish(71)
            assert a != z and z != notes and e.r8(thin + 2094) == 2
            if previous:
                e.w8(thin + 2095, 1)  # Previous queued by the encoder
                assert publish(71) == a and e.r8(thin + 2094) == 1
            heard = a if previous else z
            e.w32(rnd + b.RND_AMOUNT, SMALL)  # change before the next publication
            check(False)
            d.call('cfw_rnd_apply', rnd, buf)
            assert tuple(e.r8(st + 4) for st in cells) == heard
            assert writes == [(st, n) for st, n, v in zip(cells, heard, notes) if n != v]
            assert not e.r8(thin + 2094) and not e.r32(rnd + b.RND_AMOUNT)
        reset()
        publish(31)
        check(False)
        e.w8(cells[3] + 4, 70)  # a late change after preflight must still block the write
        d.call('cfw_rnd_apply', rnd, buf)
        assert not writes and not e.r32(rnd + b.RND_AMOUNT) and messages == ['Source changed']
        reset()
        initial = publish(31)
        before = grid()
        def arm():
            for event in ((1, 3, 0), (1, 0, 0), (4, 0, 1), (1, 0, 1), (1, 3, 1)):
                assert d.call('cfw_evolve_input', thin, *event) == 1
            assert e.r8(thin + 2094) == 3

        arm()
        assert d.call('cfw_evolve_input', thin, 1, 4, 0) == 2
        assert not e.r8(thin + 2094) and e.r32(plan() + 8) == FULL
        for side in (0, 3, 2, 1):
            if side == 3:
                arm()
                assert publish(31) == initial
            if side == 2:
                publish(71)
            if side == 1:
                publish(31)
                e.w8(thin + 2095, 1)
                publish(31)
            assert e.r8(thin + 2094) == side
            current = e.r32(rnd + b.RND_SEED)
            heard = bytes(e.mu.mem_read(plan() + 16, 64))
            d.call('cfw_vary_leave', rnd)
            assert not e.r32(rnd + b.RND_AMOUNT) and not e.r32(plan() + 8)
            assert not e.r32(thin + 2092) and grid() == before and not writes
            assert e.r32(rnd + b.RND_SEED) == current
            publish(current)
            assert bytes(e.mu.mem_read(plan() + 16, 64)) == heard and not e.r8(thin + 2094)
        for _ in range(22 if bank else 20):
            d.call('cfw_rnd_step', rnd, -1)
            assert not d.call('cfw_is_vary', rnd)
            check(False)
        print('PASS', profile, 'MIDI' if bank else 'Sample', 'A/B write, stale and empty refusals, Run freeze, exit, neighbours')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__ + '\nRun with assertions enabled.')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
