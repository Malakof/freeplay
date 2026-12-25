#!/usr/bin/env python3
"""A single Note Off must not drop two overlapping ARP voices of the same pitch."""
from vdev_jam import main
from vdev_scene_echo import Scene


def run(ppf, work):
    x = Scene(ppf, work)
    x.capture_only = True
    x.vp.w32(x.save + 588, 0x80000a21)
    x.msg(4, 60, 100)
    x.msg(4, 60, 100)
    x.tick(100)
    assert x.notes(4)
    x.msg(5, 60)
    x.sent.clear()
    x.tick(160)
    kept = x.notes(4)
    print('After one release', kept)
    x.msg(5, 60)
    x.sent.clear()
    x.tick(160)
    ended = x.notes(4)
    print('After two releases', ended)
    assert kept and set(kept) == {60} and not ended and not x.vp.stopped
    print('2/2 passed')
    return True


if __name__ == '__main__':
    main(run)
