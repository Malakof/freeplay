#!/usr/bin/env python3
"""A01. Identify the last route by handler, even when USB plays first."""
from vdev_jam import link_symbol, main
from vdev_midi_overlap import Midi, ON, OFF
from vdev_menutree import cstr


def run(ppf, work):
    midi = Midi(ppf, work)
    v = midi.v
    port_name = link_symbol(ppf, 'cfw_jam_port')

    def name(index):
        ptr = v.call_fn(port_name, index)
        return cstr(v, ptr).strip() if ptr else None

    assert not name(3)
    for port in ['usb', 'jack', 'synth']:
        if port in midi.ports:
            key = (port, 0)
            midi.msg(key, ON, 62, 94)
            midi.msg(key, OFF, 62, 77)
            midi.expect((key, ON, 62), (key, OFF, 62))
    names = [name(i) for i in range(3)]
    print('Route names', names)
    assert names == ['USB', 'Jack', 'Synth' if 'synth' in midi.ports else None]
    return not v.stopped


if __name__ == '__main__':
    main(run)
