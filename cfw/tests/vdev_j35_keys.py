"""Check Top and Bottom listener edges through knob touches in an existing virtual boot.

The sample is a generated resident calibration signal. The selection, page
transitions, Start/End mode and Vary setting are operated through the panel.
No page metadata, button ownership, stream flags or pressure bits are injected.
"""
import hashlib
from pathlib import Path
import boards
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_jam import main, device, link_symbol
from vdev_j65_pins import resident_sample
from vdev_slicer import SE_KNOB


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    assert (work / f'{Path(ppf).name}.{sha[:10]}.boot.snap').is_file()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    sym = lambda name: link_symbol(ppf, name)
    edges = [[], []]

    def observe(which):
        def hit(cpu):
            k = cpu.mu.reg_read(UC_ARM_REG_R1)
            val = cpu.mu.reg_read(UC_ARM_REG_R2)
            if k in (b.BTN_TOP, b.BTN_BOT):
                edges[which].append((k, val))
        return hit

    def button(k, val):
        v.inputs.button(k, val)
        s.run_ms(57)

    def capture(label):
        print(label, d.tiles(), d.texts()[-8:], hex(v.r32(d.sel + b.SEL_TRACKS)),
              v.r32(v.r32(d.sel + b.SEL_PAIRS) + 0x800), flush=True)

    def digest():
        return hashlib.sha256(bytes(v.mu.mem_read(d.step(0, 0), 64*b.BUF_STEP_SIZE)) +
                              bytes(v.mu.mem_read(saved, 2376))).hexdigest()

    v.hook_addr(sym('cfw_in_button'), observe(0))
    v.hook_addr(b.sym('fw_in_button'), observe(1))
    resident_sample(v, b, ppf)
    saved = v.call_fn(sym('cfw_mod_save_data'))
    assert saved
    for i in (0, 4, 8, 12):
        s.pad(0, i, hold_ms=35, after_ms=70)
        st = d.step(0, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, b.SP_SAMPLE, 0)
    s.touch(SE_KNOB, after_ms=220)
    assert d.tiles() == ['START', 'END']
    button(b.BTN_SHIFT, 0)
    s.tap(b.BTN_TOP, after_ms=105)
    s.turn(1, after_ms=145)
    button(b.BTN_SHIFT, 1)
    s.tap(b.BTN_BACK, after_ms=200)
    capture('Slicer')
    assert d.tiles() == ['SLICES', 'CUT']
    s.pad(0, b.SELECT_COL, hold_ms=42, after_ms=88)
    s.touch(9, hold_ms=45, after_ms=100)
    s.tap(b.BTN_BOT, hold_ms=35, after_ms=75)
    s.knob(9, 40, after_ms=95)
    capture('Vary')
    assert 'Vary' in ' '.join(d.texts())
    before = digest()
    for k in (b.BTN_TOP, b.BTN_BOT):
        edges[0].clear()
        edges[1].clear()
        button(k, 0)
        s.touch(SE_KNOB, hold_ms=40, after_ms=130)
        capture('held into Slicer')
        visible = d.tiles() == ['SLICES', 'CUT']
        button(k, 2)
        button(k, 1)
        capture('released')
        print('Key', k, 'Slicer visible', visible, 'listener', edges[0], 'stock', edges[1],
              'digest', before, digest(), flush=True)
        assert visible and not v.stopped and digest() == before
        assert edges[0] == edges[1] == [(k, 0), (k, 2), (k, 1)]
        assert v.r32(v.r32(d.sel + b.SEL_PAIRS) + 0x800) == 64
        assert v.r32(d.sel + b.SEL_TRACKS) & 0xFFFF == 1
        s.touch(9, hold_ms=45, after_ms=100)
        capture('back to Vary')
        assert 'Vary' in ' '.join(d.texts())
    s.pad(1, b.SELECT_COL, hold_ms=42, after_ms=92)
    capture('next row')
    assert v.r32(d.sel + b.SEL_TRACKS) & 2 and digest() == before and not v.stopped
    print('PASS stock and listener see matching Top and Bottom edges', flush=True)
    return True


if __name__ == '__main__':
    main(run)
