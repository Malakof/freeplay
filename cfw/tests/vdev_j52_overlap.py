"""J52. Compare a long monophonic tail with a unison across a cycle boundary.

With --arp, check fixed chord intervals and count each extra scheduled release.
"""

from collections import Counter
import boards
from vdev_line_periods import LINE
from vdev_jam import main, link_symbol
from vdev_midifx import BTN_PLAY
from vdev_scale import TSC, NAMES
from vdev_chord import setup
from vdev_cycles_grid import CYCLES, STYLES


def run(ppf, work):
    import sys

    d, st, art, results, events, check, put, edit = setup(ppf, work)
    b = boards.of(d.vp)
    s, v = d.s, d.vp
    jam = v.call_fn(link_symbol(ppf, "cfw_jam_state"))
    ms = v.call_fn(link_symbol(ppf, "cfw_mod_save_data"))
    filt = v.r32(v.profile["app"] + b.APP_PATMGR + b.PM_PROJECT) + b.PROJ_SCALE_FILTER
    major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES + 4 * i), 5)).lower() == b"major")
    v.mu.mem_write(ms + TSC + 8, bytes([major + 1]))
    v.mu.mem_write(ms + TSC + 16 + 8, bytes([1]))
    v.w32(jam + LINE, 0)
    v.w32(jam + CYCLES, 1)
    v.w32(jam + STYLES, 9 if "--arp" in sys.argv else 0)
    v.w32(jam + LINE + 12, 1)

    def setnote(i, n, gate):
        step = d.step(8, i)
        v.call_fn(d.vfn(step, 8), step, 1)
        for k, x in [(0, 80), (1, gate), (6, n), (9, 0), (10, 0)]:
            v.call_fn(d.vfn(step, 16), step, k, x)
        assert d.param(8, i, 6) == n and d.param(8, i, 1) == gate
        return step

    def play(ms, label):
        before = bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE * b.NUM_STEPS))
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=ms)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=220)
        print(label, events)
        assert results and all(results) and not v.stopped
        assert bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE * b.NUM_STEPS)) == before
        on = [(n, t) for port, k, n, t in events if k == 4 and port == "Jack"]
        off = [(n, t) for port, k, n, t in events if k == 5 and port == "Jack"]
        assert on and not (Counter(n for n, t in on) - Counter(n for n, t in off))
        if "--arp" not in sys.argv:
            active = set()
            for port, k, pitch, block in events:
                if port != "Jack":
                    continue
                if k == 4:
                    assert pitch not in active
                    active.add(pitch)
                else:
                    active.remove(pitch)
            assert not active
        else:
            # Scheduled two-octave arpeggios end the underlying original keys too.
            extra = Counter(n for n, t in off) - Counter(n for n, t in on)
            assert extra == Counter([62, 66, 69]), extra
            print("extra Off", extra)
        return on, off

    if "--arp" in sys.argv:
        edit(15)
        nxt = d.step(8, 1)
        v.mu.mem_write(nxt, bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE)))
        v.call_fn(d.vfn(nxt, 0x10), nxt, 1, 480)
        put(6, 72)
        put(1, 270)
        v.mu.mem_write(st + 20, bytes(2))
        v.mu.mem_write(st + 39, bytes([v.mu.mem_read(st + 39, 1)[0] & ~8]))
        assert v.call_fn(art, st) == 0 and v.call_fn(art, nxt) == 15
        lock = setnote(13, 93, 24)
        v.call_fn(d.vfn(lock, 16), lock, b.SP_CHANCE, 0)
        v.mu.mem_write(
            lock + b.STEP_MASK + 3, bytes([v.mu.mem_read(lock + b.STEP_MASK + 3, 1)[0] | (b.MASK_CXTL >> 24)])
        )
        for filt_on in (False, True):
            v.mu.mem_write(filt, bytes([int(filt_on)]))
            on, off = play(1840, "C Major Cycle Up 1, plain then Up 2 Oct, automation 93, filter=" + str(filt_on))
            assert all(n < 90 for n, t in on)
            assert all(any(k == n and t < end and abs(end - t - 26) <= 2 for k, end in off) for n, t in on[3:])
            assert [n for n, t in on[:6]] == [74, 78, 81, 62, 66, 69], on
        return True
    v.mu.mem_write(filt, bytes([1]))
    v.w32(jam + LINE + 4, 1)
    setnote(0, 60, 480)
    for i in [4, 6, 8, 10]:
        setnote(i, 36, 24)
    setnote(15, 62, 300)
    # The returning 60 is now 62. Check both the original note and the new one.
    v.w32(jam + STYLES + 4, 9)
    for overlap in (False, True):
        setnote(15, 62 if overlap else 57, 300)
        on, off = play(3130, "unison" if overlap else "control")
        assert on[6][0] == 62 and on[5][0] == (62 if overlap else 57)
        jack = [(k, n, t) for port, k, n, t in events if port == "Jack" and n in (57, 62)]
        old, start = on[5]
        start2 = on[6][1]
        assert start2 - start in (43, 44), jack
        end = start2 if overlap else next(t for n, t in off if n == 57)
        if not overlap:
            assert end - start in (215, 216), jack
        # The list preserves order within a single audio block.
        first = (4, old, start)
        release = (5, old, end)
        second = (4, 62, start2)
        assert jack == [first, *([release, second] if overlap else [second, release]), (5, 62, start2 + 344)], jack
    return True


if __name__ == "__main__":
    main(run)
