#!/usr/bin/env python3
"""Compare C18 with a candidate at every visible Pulse mode switch.

    python3 cfw/tests/test_j61_publication.py C18 CANDIDATE

Linked menu, option callback, Shift handler and audio consumers on synthetic
sample rows. No boot, hardware, card, screen renderer or listening test.
"""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j61_avoid import AVOID, TOOLS, PULSE, SHIFT


OLD = ('Off', 'On', 'On Fill', 'Follow', 'Fill Follow', 'Stack', 'Fill Stack')


class Fixture:
    def __init__(self, root, profile):
        d = self.probe = Probe(root, profile)
        self.saved = d.load()
        e, b = self.e, self.b = d.e, d.b
        self.j = j = d.call('cfw_jam_state')
        assert j and len(self.saved) == SIZE
        self.p = j + PULSE
        self.buf, self.mode = buf, mode = 0x2001e000, 0x20008000
        tracks = self.tracks = (0x20008800, 0x20008810)
        self.ctrl = b.sym('fw_app_obj') + b.APP_CTRL
        self.sel = self.ctrl + b.CTRL_SEL
        e.w32(buf, e.fake_vtable({b.PV_VT_TRACK: (lambda cpu, pv, t, *_: tracks[t], 'track')}))
        trvt = e.fake_vtable({
            b.TRACK_VT_LEN: (lambda cpu, tr, *_: cpu.r32(tr+4), 'length'),
            b.TRACK_VT_SPEED_NUM: (lambda *_: 1, 'speed'),
            b.TRACK_VT_SPEED_DEN: (lambda *_: 1, 'den'),
        })
        stvt = e.fake_vtable({b.STEP_VT_IS_ON: (lambda cpu, st, *_: cpu.r32(st+4), 'on')})
        for t, tr in enumerate(tracks):
            e.w32(tr, trvt)
            for i in range(64):
                st = self.step(t, i)
                e.w32(st, stvt)
                e.w32(st+4, int(i in ((4, 8) if t else (0,))))
        valid = set(tracks) | {self.step(t, i) for t in (0, 1) for i in range(64)}
        e.stub(d.sym['cfw_step_ok'], lambda cpu, ptr, *_: int(ptr in valid))
        e.stub(d.sym['cfw_colors_refresh_pads'], lambda *_: 0)
        e.stub(d.sym['cfw_toast'], lambda *_: 0)
        e.w32(j, buf)
        e.w32(self.ctrl + b.CTRL_MODE, mode)
        e.w32(mode, b.sym('fw_step_mode_vt'))
        e.w32(self.sel + b.SEL_PVIEW, buf)
        e.w32(self.sel + b.SEL_TRACKS, 1)
        e.w8(b.sym('cfw_ram') + SHIFT, 1)
        self.original = self.rows()
        # Observe the actual menu builder. Keep the same setting address and
        # callback context as the menu would keep after construction.
        items = {}
        self.allocations = []
        def option(cpu, obj, menu, label, value):
            sp = cpu.mu.reg_read(UC_ARM_REG_SP)
            maximum, table, fn = (cpu.r32(sp + k) for k in (0, 4, 8))
            key = cpu.cstr(label)
            assert maximum < 64 and key not in items
            labels = tuple(cpu.cstr(cpu.r32(table + 4*i)) for i in range(maximum+1))
            items[key] = (labels, value, self.read(fn, 16))
            return obj
        def allocate(cpu, n, *_):
            self.allocations.append(n)
            return cpu.alloc(n)
        e.stub(b.sym('fw_operator_new'), allocate)
        e.stub(b.sym('fw_menu_option_init'), option)
        d.call('cfw_jam_menu', 0, e.alloc(8))
        actual, self.field, closure = items['Pulse Tools']
        self.modes = actual
        assert actual[:len(OLD)] == OLD and self.field == j+TOOLS and e.r32(self.field) == 0
        self.context = e.alloc(len(closure))
        e.write(self.context, closure)
        self.callback = e.r32(self.context+12)
        assert e.r32(self.context) == TOOLS and self.callback == d.sym['option_changed']
        self.items = [(k, n, ptr-j) for k, (n, ptr, _) in items.items()]

    def step(self, t, i):
        b = self.b
        return self.buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE + i*b.BUF_STEP_SIZE

    def read(self, addr, n):
        return bytes(self.e.mu.mem_read(addr, n))

    def rows(self):
        return tuple(self.read(self.step(t, 0), 64*self.b.BUF_STEP_SIZE) for t in (0, 1))

    def select(self, value):
        assert 0 <= value < len(self.modes)
        self.e.w32(self.field, value)
        self.e.call(self.callback, self.context)

    def knob(self, knob, delta):
        assert delta and self.probe.call('cfw_pulse_input', self.b.IN_KNOB, knob, delta & 0xffffffff) == 1

    def prepare(self, n, protected, count, rotation):
        e, p = self.e, self.p
        self.length = n
        for tr in self.tracks:
            e.w32(tr+4, n)
        e.write(p, bytes(80))
        e.write(self.j + AVOID, bytes(16))
        e.w32(self.j + AVOID, 2 if protected else 0)
        self.outside = bytes(range(n, 64))
        e.write(p+16+n, self.outside)
        if protected:
            self.knob(13, 1)
            self.knob(12, n-1)
            self.knob(13, 1)
            self.knob(12, 1)
        self.knob(10, -64)
        if count > int(protected):
            self.knob(10, count - int(protected))
        if rotation:
            self.knob(11, rotation)
        self.protection = self.read(self.j + AVOID, 16)
        self.pins = self.read(p+8, 8)
        assert self.pins == ((1 | (1 << (n-1))) if protected else 0).to_bytes(8, 'little')
        assert int.from_bytes(self.protection[4:12], 'little') == (0x110 if protected else 0)


def legacy(before, after):
    assert len(before.items) == 21
    for i, (key, values, field) in enumerate(before.items):
        name, labels, offset = after.items[i]
        assert (key, field) == (name, offset)
        assert values == (labels[:len(values)] if key in ('Phrase', 'Pulse Tools') else labels)
    assert [(k, off) for k, _, off in after.items[21:23]] == [('Chain', 4120), ('Energy', 4132)]
    assert all(labels[0] == 'Off' and not after.e.r32(after.j + off)
               for _, labels, off in after.items[21:])
    assert after.allocations == before.allocations + [96] * (len(after.items) - 21)
    for n in (15, 16):
        for protected in (False, True):
            for mode in range(1, 7):
                for f in (before, after):
                    f.select(mode)
                    f.prepare(n, protected, 5, 1)
                old = bytearray(before.read(before.p, 80))
                old[7] |= 2 if mode in (2, 4, 6) else 0
                assert old == after.read(after.p, 80)
                for f in (before, after):
                    f.select(0)
                    assert f.e.r8(f.p) == 0


def publication(f, control):
    """Sample both consumers for every externally visible policy/map pair."""
    e, b, d, p = f.e, f.b, f.probe, f.p
    # Two distinct seeds separate Even and Follow in the old callback window.
    first, second = f.step(0, 0), f.step(0, 6)
    e.w32(second+4, 1)
    code = 0x1f003
    e.w8(first+37, code & 255)
    e.write(first+40, bytes([(code >> 3) & 224, ((code >> 11) & 15) | ((code >> 10) & 96)]))
    assert d.call('cfw_gate_of', first) == 3
    original = f.rows()
    calls, snapshots, cache = [], set(), {}
    e.stub(b.sym('fw_trigger_step'), lambda cpu, step, *_: calls.append(step))

    def observe(data):
        if data not in cache:
            e.write(f.field, data)
            output = []
            for manual in (0, 1):
                e.write(f.j+1464, bytes([manual, 16, 1, 0]))
                sources = tuple(d.call('cfw_pulse_source', f.step(0, k)) for k in range(16))
                calls.clear()
                d.call('cfw_jam_trigger', first, f.buf+b.BUF_CTX, 0, first, 1)
                output.append((sources, tuple(calls)))
            cache[data] = output
        return cache[data]

    def snapshot():
        return f.read(f.field, 4+16+16)

    # Unicorn calls the write hook immediately before the write. Capture
    # the previous value here, then the last value after the callback.
    locked = False
    def lock(*_):
        nonlocal locked
        assert not locked
        snapshots.add(snapshot())
        locked = True
        return 1

    def unlock(*_):
        nonlocal locked
        assert locked
        locked = False
        snapshots.add(snapshot())
        return 1

    def written(mu, access, addr, size, value, user):
        if not locked:
            assert addr + size <= p+16, 'map write with interrupts enabled'
            snapshots.add(snapshot())

    # Probe already installed both hooks. Replace their callbacks in place.
    for name, callback in (('fw_audio_irq_off', lock), ('fw_audio_irq_on', unlock)):
        address = b.sym(name) & ~1
        assert address in e.stubs
        e.stubs[address] = callback, name
    hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, written, begin=p, end=p+79)
    broken, checked = set(), 0
    try:
        for protected in (False, True):
            for src in range(1, len(f.modes)):
                f.select(src)
                f.prepare(16, protected, 5, 1)
                start = snapshot()
                for dst in range(1, len(f.modes)):
                    e.write(f.field, start)
                    for target in (dst, src):
                        initial = snapshot()
                        snapshots.clear()
                        e.w32(f.field, target)
                        snapshots.add(snapshot())
                        e.call(f.callback, f.context)
                        end = snapshot()
                        assert not locked and end[4] == 1
                        if not control:
                            assert bool(end[11] & 2) == (target in (2, 4, 6, 8, 10))
                        old, new = observe(initial), observe(end)
                        for data in snapshots:
                            for i, seen in enumerate(observe(data)):
                                if seen not in (old[i], new[i]):
                                    broken.add((initial[0], target, i))
                        e.write(f.field, end)
                        assert f.read(p+8, 8) == f.pins and f.read(f.j + AVOID, 16) == f.protection
                        assert f.read(p+32, 48) == f.outside
                        if protected:
                            assert e.r8(p+16) and not any(e.r8(p+16+i) for i in (4, 8, 15))
                        checked += 1
                    assert snapshot() == start
                assert f.rows() == original and f.read(d.save, SIZE) == f.saved
    finally:
        e.mu.hook_del(hook)
    if control:
        assert {(2, 3, 0), (4, 5, 0)} <= broken and (6, 5, 0) not in broken, broken
    else:
        assert not broken, broken
    print('PASS', 'control' if control else 'candidate', checked, 'mode changes, both Fill states,',
          len(cache), 'distinct snapshots, mixed decisions (from, to, manual)', sorted(broken), flush=True)


def controls(f):
    # Exercise full listeners with a synthetic selected row, extension present.
    # Record anything forwarded to stock. The screen and side redraw are absent.
    d, e, b, p = f.probe, f.e, f.b, f.p
    ram = b.sym('cfw_ram')
    d.call('cfw_ram_check')
    e.w8(ram+51, 1)
    e.w8(ram+SHIFT, 0)
    listener = e.alloc(128)
    e.stub(d.sym['cfw_refresh_side'], lambda *_: 0)
    stock = []
    for name in ('fw_in_button', 'fw_in_knob', 'fw_in_track'):
        e.stub(b.sym(name), lambda cpu, l, k, v, c, key=name: stock.append((key, k, v)))
    e.w32(f.tracks[0]+4, 16)
    f.select(5)
    for release_shift_first in (False, True):
        stock.clear()
        d.call('cfw_in_button', listener, b.BTN_SHIFT, b.IN_PRESS, 0)
        assert e.r8(ram+SHIFT) == 1
        for knob, delta in ((10, 4), (11, 1), (12, 2), (13, 1), (13, -1), (14, -1)):
            bit = 1 << (knob-10)
            d.call('cfw_in_track', listener, knob, b.IN_PRESS, 0)
            assert e.r8(p+6) & bit
            d.call('cfw_in_knob', listener, knob, delta & 0xffffffff, 0)
            if knob == 14 and release_shift_first:
                d.call('cfw_in_button', listener, b.BTN_SHIFT, b.IN_RELEASE, 0)
            d.call('cfw_in_track', listener, knob, b.IN_RELEASE, 0)
            assert not e.r8(p+6) & bit
            if knob == 10:
                unrotated = f.read(p+16, 16)
                assert sum(unrotated) == 5
            elif knob == 11:
                assert f.read(p+16, 16) == unrotated[-1:] + unrotated[:-1]
            elif knob == 12:
                assert e.r8(p+5) == 2
            elif knob == 13:
                assert e.r8(p+8) == (4 if delta > 0 else 0)
            else:
                assert not e.r8(p)
            assert f.rows() == f.original and f.read(d.save, SIZE) == f.saved
        if not release_shift_first:
            d.call('cfw_in_button', listener, b.BTN_SHIFT, b.IN_RELEASE, 0)
        assert stock == [('fw_in_button', b.BTN_SHIFT, b.IN_PRESS)]
        assert not e.r8(ram+SHIFT) and e.r32(f.sel+b.SEL_TRACKS) == 1
    print('PASS Shift listener, touches, all five knobs, both release orders, no stock knob', flush=True)


def cost(f, call):
    e, sym = f.e, f.probe.sym
    sp, edges = [], []
    def tick(mu, pc, size, data):
        sp.append(mu.reg_read(UC_ARM_REG_SP))
        if pc in (sym['cfw_edit_lock'] & ~1, sym['cfw_edit_unlock'] & ~1):
            edges.append(len(sp))
    hook = e.mu.hook_add(UC_HOOK_CODE, tick)
    try:
        call()
    finally:
        e.mu.hook_del(hook)
    assert not edges or len(edges) == 2
    return len(sp), sp[0]-min(sp), (edges[1]-edges[0]) if edges else 0


def costs(f):
    measures = []
    for length in (1, 2, 16, 64):
        f.select(1)
        f.prepare(length, False, max(1, length//2), 0)
        measures.append(cost(f, lambda: f.select(6)))
    print('COST On to Fill Stack, lengths 1/2/16/64, instructions, peak stack, lock', measures)
    d, e = f.probe, f.e
    e.stub(f.b.sym('fw_trigger_step'), lambda *_: 0)
    first, next_step = f.step(0, 0), f.step(0, 1)
    irq = []
    for mode in (5, 6):
        f.select(mode)
        for manual in (0, 1):
            e.write(f.j+1464, bytes([manual, 16, 1, 0]))
            irq.append(cost(f, lambda: d.call('cfw_pulse_source', next_step))[0])
            irq.append(cost(f, lambda: d.call('cfw_jam_trigger', first, f.buf+f.b.BUF_CTX, 0, first, 1))[0])
    print('COST Stack then Fill Stack, manual off/on, source and trigger instructions', irq, flush=True)
    return [v[2] for v in measures] + irq


def test(root, trial, profile):
    print('PROFILE', profile, flush=True)
    for folder in (root, trial):
        image, = (folder / (PLUS if profile == PLUS else K66)).glob('*.ppf')
        print(folder.name, image.name, sha256(image.read_bytes()).hexdigest(), flush=True)
    baseline = Fixture(root, profile)
    candidate = Fixture(trial, profile)
    legacy(baseline, candidate)
    print('PASS 21 original menu rows in order and 24 previews, one allocation per row')
    publication(Fixture(root, profile), True)
    publication(Fixture(trial, profile), False)
    old, new = costs(baseline), costs(candidate)
    assert all(x <= y for x, y in zip(new, old)), (new, old)
    controls(Fixture(trial, profile))


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit(__doc__)
    for board in (PLUS, RT, K66):
        test(Path(sys.argv[1]), Path(sys.argv[2]), board)
