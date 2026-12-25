#!/usr/bin/env python3
"""Stop the transport mid-gate with ARP and Echo on both ports and the Play+ synth."""
import boards
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_PLAY, PLAY
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    routes = {'jack': (0, 48, b.code('fw_midi_jack')), 'usb': (16, 54, b.code('fw_midi_usb'))}
    if not PLAY:
        routes['synth'] = (32, 60, b.code('fw_synth_in'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    # ARP Up 1/16, gate 60%, one octave-up repeat delayed by a sixteenth.
    config = 0x80000a23 | (24 << 24)
    v.w32(save + 588, config)
    if not PLAY:
        v.w32(save + 1332, config)
    original = bytes(v.mu.mem_read(d.step(8, 0), 42))
    events = []

    def hear(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[4] != 0:
            return
        if m[0] == 6 and m[6] == 123:
            events.append((cpu.ms - origin, port, 'stop', 0))
        elif m[0] in (4, 5):
            events.append((cpu.ms - origin, port, 'on' if m[0] == 4 and m[7] else 'off', m[6]))

    for row, (name, (dev, note, driver)) in enumerate(routes.items()):
        st = d.step(8 + row, 0)
        v.mu.mem_write(st, original)
        for k, x in [(9, dev), (0, 95), (1, 480), (6, note)]:
            v.call_fn(d.vfn(st, 0x10), st, k, x)
        v.hook_addr(driver, lambda cpu, p=name: hear(cpu, p))
    hle.enable_audio(v)
    for ms in (165, 285, 530):
        events.clear()
        origin = v.ms
        s.tap(BTN_PLAY, hold_ms=35, after_ms=ms - 35)
        split = len(events)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=200)
        s.run_ms(2000)
        print(ms, 'ms, split', split, 'events', events)
        assert not v.stopped, v.stopped
        for name, (_, note, _) in routes.items():
            active, stopped = set(), False
            attacks = set()
            late = []
            for i, (elapsed, port, kind, pitch) in enumerate(events):
                if port != name:
                    continue
                if kind == 'stop':
                    assert not stopped and i >= split and not active, (port, active)
                    stopped = True
                elif kind == 'on':
                    assert i < split and not stopped and pitch not in active
                    active.add(pitch)
                    attacks.add(pitch)
                elif stopped:
                    # Stock can still release the original sequencer step at its 1 s gate.
                    # Never accept a generated pitch, a second release or a new attack.
                    assert pitch == note and not late and 960 <= elapsed <= 1060, (port, pitch, elapsed)
                    late.append(elapsed)
                else:
                    assert pitch in active, (port, pitch)
                    active.remove(pitch)
            assert stopped and attacks == {note, note + 12} and not active, (name, attacks, active)
            print(name, 'stock Off after CC123, ms from start', late)

    # Restart before the first gate expires, once with effects, once dry.
    for dry in (False, True):
        events.clear()
        origin = v.ms
        s.tap(BTN_PLAY, hold_ms=35, after_ms=130)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=90)
        if dry:
            v.w32(save + 588, 0)
            if not PLAY:
                v.w32(save + 1332, 0)
        resume = v.ms - origin
        s.tap(BTN_PLAY, hold_ms=35, after_ms=1300)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=400)
        print('restart at', resume, 'dry', dry, events)
        assert not v.stopped, v.stopped
        for name, (_, note, _) in routes.items():
            stream = [(t, kind, pitch) for t, port, kind, pitch in events if port == name]
            assert sum(kind == 'stop' for _, kind, _ in stream) == 2, stream
            replay = [(t, kind, p) for t, kind, p in stream if t >= resume]
            if replay and replay[0][1:] == ('off', note):
                replay.pop(0)  # stock may flush the previous gate just before the new On
            assert replay[-1][1] == 'stop', replay
            if dry:
                assert [(kind, p) for _, kind, p in replay[:-1]] == [('on', note), ('off', note)], replay
                assert 960 <= replay[1][0] - replay[0][0] <= 1040, replay
            else:
                for pitch in (note, note + 12):
                    gates = [(t, k) for t, k, p in replay if p == pitch]
                    assert [k for _, k in gates] == ['on', 'off'] * 8, gates
                    assert all(45 <= end - start <= 90 for (start, _), (end, _)
                               in zip(gates[::2], gates[1::2])), gates
                assert len(replay) == 33, replay
    print('PASS 3 timed stops, 2 s monitoring each, then same-pitch restarts with FX and dry')
    return True


if __name__ == '__main__':
    main(run)
