#!/usr/bin/env python3
"""covreport.py <CFW_COV_DIR> [--list]: the function coverage the suites reached (cfw/tools/cov/sitecustomize.py wrote
one file per suite process). Per link map: functions in it, functions run, and with --list every function no suite ran
(with the suites that ran each map). A function counts as run when any code block inside it executed."""
import bisect
import collections
import json
import os
import sys


def functions(mp):
    """[(start, end, name)] of the Thumb functions in a link map ("0xADDR name"; a function ends where the next entry
    starts)"""
    ents = sorted((int(l.split()[0], 16), l.split()[1]) for l in open(mp) if l.startswith('0x') and len(l.split()) > 1)
    out = []
    for i, (a, n) in enumerate(ents):
        if a & 1:
            end = next((b & ~1 for b, _ in ents[i + 1:] if (b & ~1) > (a & ~1)), (a & ~1) + 0x1000)
            out.append((a & ~1, end, n))
    return out


def main():
    d = sys.argv[1]
    hits, suites = collections.defaultdict(set), collections.defaultdict(set)
    for f in os.listdir(d):
        if f.endswith('.json'):
            rec = json.load(open(os.path.join(d, f)))
            suite = next((os.path.basename(a) for a in rec['argv'] if a.endswith('.py')), '?')
            for mp, h in rec['maps'].items():
                hits[mp] |= set(h)
                suites[mp].add(suite)
    for mp in sorted(hits):
        fns = functions(mp)
        starts = [s for s, _, _ in fns]
        run = set()
        for a in hits[mp]:
            i = bisect.bisect_right(starts, a) - 1
            if i >= 0 and fns[i][0] <= a < fns[i][1]:
                run.add(i)
        print(f'{mp}: {len(run)} of {len(fns)} functions run ({100 * len(run) // max(1, len(fns))} %), '
              f'{len(suites[mp])} suites')
        if '--list' in sys.argv:
            for i, (s, e, n) in enumerate(fns):
                if i not in run:
                    print(f'  never run: {n} ({s:#x}, {e - s} B)')


if __name__ == '__main__':
    main()
