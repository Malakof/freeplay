"""Panel Stop and restart. A new stock gate must keep velocity inside an octave echo."""
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from vdev_jam import main, link_symbol, device
from vdev_midifx import BTN_PLAY, PLAY
from vdev_midi_overlap import ON, OFF, CC, FX
import boards
import hle


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    ports = {'jack': (0, b.code('fw_midi_jack')), 'usb': (16, b.code('fw_midi_usb'))}
    if not PLAY:
        ports['synth'] = (32, b.code('fw_synth_in'))
        v.w32(save + 1332, FX & ~1)
    v.w32(save + 588, FX & ~1)
    for i, (device_id, _) in enumerate(ports.values()):
        for j, (note, vel, length) in enumerate(((48, 95, 70), (36, 100, 24))):
            st = d.step(8 + i*2+j, 0)
            v.call_fn(d.vfn(st, 8), st, 1)
            for k, x in [(9, device_id), (0, vel), (1, length), (6, note), (10, 0)]:
                v.call_fn(d.vfn(st, 16), st, k, x)
    logs = []
    irq = v.profile.get('audio_irq', 0)

    def capture(cpu, where=None):
        msg = cpu.mu.reg_read(UC_ARM_REG_R1)
        pkt = cpu.mu.mem_read(msg, 8)
        if pkt[4] or pkt[0] not in (ON, OFF, CC) or pkt[6] not in (36, 48, 60, 123):
            return
        flags = cpu.mu.reg_read(UC_ARM_REG_R3) if where is None else 0
        if where is None:
            sender = cpu.mu.reg_read(UC_ARM_REG_R2) & ~1
            where = next(n + '-in' for n, (_, addr) in ports.items() if addr & ~1 == sender)
        logs.append((cpu.audio_blocks, where, pkt[0], pkt[6], pkt[7], flags, cpu.ipsr, cpu.irq_blocked(irq)))

    v.hook_addr(link_symbol(ppf, 'cfw_mfx_msg') & ~1, capture)
    for name, (_, addr) in ports.items():
        v.hook_addr(addr, lambda cpu, n=name: capture(cpu, n))
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=32, after_ms=45)
    s.tap(BTN_PLAY, hold_ms=32, after_ms=210)
    boundary = v.audio_blocks
    print('first Stop', boundary, logs, flush=True)
    s.tap(BTN_PLAY, hold_ms=32, after_ms=290)
    s.tap(BTN_PLAY, hold_ms=32, after_ms=100)
    print('restart', [row for row in logs if row[0] > boundary], flush=True)
    for name in ports:
        assert any(t <= boundary and c == name and k == CC and n == 123 for t,c,k,n,*_ in logs)
        actual = [(t,k,vel) for t,c,k,n,vel,*_ in logs if t > boundary and c == name and n == 48]
        assert [(k,vel) for t,k,vel in actual] == [(ON,95),(ON,100),(OFF,95),(OFF,0)], actual
        (_,_,_), (on,_,_), (off,_,_), (end,_,_) = actual
        expiry, = [t for t,c,k,n,vel,flags,ipsr,blocked in logs if t > boundary and c == name+'-in'
                   and k == OFF and n == 48 and vel == 95 and flags & 2 and ipsr == 16+irq and blocked]
        assert on < expiry == off < end == on+21
        print('PASS', name, 'natural restart, in-gate expiry at original velocity', actual)
    return True


if __name__ == '__main__':
    main(run)
