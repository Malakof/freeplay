#!/usr/bin/env python3
"""J60a. Two automatic publications and a page exit before the third."""
from collections import Counter
import json
from pathlib import Path
import sys
from vdev_j60a_live import Vary, digest, listen_live
from vdev_jam import main


def run(ppf, work):
    bank = sys.argv[2]
    rig = Vary(ppf, work, bank, repeat=True)
    b, v, s = rig.b, rig.v, rig.s
    incoming, plans = [], [rig.initial]
    visits, triggers, messages, reach = listen_live(rig, True, incoming)
    count = len(rig.rerolls)
    for key in (b.BTN_BOT, b.BTN_TOP):
        v.inputs.button(key, 0)
        s.run_ms(24)
    s.turn(1, after_ms=23)
    for key in (b.BTN_BOT, b.BTN_TOP):
        v.inputs.button(key, 1)
        s.run_ms(26)
    assert rig.read(rig.thin + 2094, 1)[0] == 3 and rig.check() == plans[0]
    s.tap(b.BTN_PLAY, hold_ms=18, after_ms=25)
    for rank in (17, 33):
        reach(rank)
        plans.append(rig.check())
        assert plans[-1] != plans[-2] and plans[-1][80:] == plans[0][80:]
        print('change', rank, incoming[-1][:3], visits[-1][:3], flush=True)
    reach(40)
    frozen = rig.seed()
    s.touch(11, hold_ms=18, after_ms=28)
    rig.check(False)
    assert not rig.read(rig.thin + 2094, 1)[0]
    reach(52)
    s.tap(b.BTN_PLAY, hold_ms=18, after_ms=99)
    rig.check(False)
    assert not v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    assert len(rig.rerolls) == count and rig.seed() == frozen
    assert len(incoming) == len(visits)
    assert [i for i, (a, z) in enumerate(zip(incoming, visits)) if a != z] == [16, 32]
    for i, (_, _, seed, plan) in enumerate(visits):
        if i < 40:
            assert plan == digest(plans[i // 16])
        else:
            assert seed == frozen
    if rig.t:
        expected = [plans[min((rank - 1) // 16, 2)][(16 if rank <= 40 else 80) + idx] - 128
                    for _, idx, rank, _, _ in triggers]
        ons = [m for _, m, delta in messages if delta == 1]
        assert ons == expected, (ons, expected)
        held = Counter()
        for _, note, delta in messages:
            held[note] += delta
            assert held[note] >= 0
        assert not any(held.values())
    else:
        assert not messages
    stats = dict(profile=b.profile, image=digest(Path(ppf).read_bytes()), bank=bank,
                 suite=digest(Path(__file__).read_bytes()), helper=digest(Path(__file__).with_name(
                     'vdev_j60a_live.py').read_bytes()), label=rig.exit_label, incoming=incoming,
                 visits=visits, triggers=triggers, jack=messages, applies=rig.applies, pushes=rig.pushes)
    (work / 'evidence.json').write_text(json.dumps(stats, indent=1))
    print('PASS', b.profile, bank, rig.exit_label, len(visits), len(messages))
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
