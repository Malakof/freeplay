"""Perform's held-effect card (pages.c perf_v3) on the virtual Play+ / Play RT.

Perform on (right soft key), track 1 picked (side column 19), then one pad of each effect group held (row 3, the
left column of each pair): the panel replaces stock's three widgets (name, value, bar; all hidden), the card shows the
group's name and value, and the groups with a curve draw one (Filter: the 101-point response, Overdrive: 65 points;
Rearrange / Delay / Reverb are pixel icons); Repeat's effects as measured. Stock keeps the last effect's screen after a release; Perform off: the card is gone. Then the mixer (Volume / Pan with two tracks selected,
each with its own values): the panel holds both tracks' values. Then the pattern view (key 2): up, pattern 1 marked
as having content, gone again with key 2; pattern pad + Shift + Fill (stock) deletes it. The mixer's encoder / top key: only the highlighted track's volume moves. Screenshots of each card go to --out.

usage: vdev_perform.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

VIEW, PAGES_PTR, WMODE_PAGE, PG_PERF, PG_PAT = 0x08, 0x80, 3, 14, 15
PG_MIX_SEL, PG_MIX = 706, 710  # struct pg mix_sel (u8), mix[16] (s16 volumes) (pages.c _Static_assert)
PG_COLORS, COL_PAT = 268, 32  # struct pg .colors, struct colors .pat (pages.c / colors.c)
UI_PERF, PERF_SLOTS = 0x28, 0x2c
GROUPS = [(0, 'Tune', 0), (2, 'Filter Cutoff', 101), (4, 'Overdrive', 65), (6, 'Rearrange', 0), (8, 'Repeat', 0),
          (10, 'Delay', 0), (12, 'Reverb', 0), (14, 'Loop', 0)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'perform')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    snap = os.path.join(work, os.path.basename(a.ppf) + '.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram, ui = vp.profile['cfw_ram'], vp.r32(d.listener + 8)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    def cs(p):
        return bytes(vp.mu.mem_read(p, 32)).split(b'\0')[0].decode('latin1') if p else ''

    def state():
        g = vp.r32(ram + PAGES_PTR)
        return dict(wmode=vp.mu.mem_read(ram + VIEW + 0x29, 1)[0], page=vp.mu.mem_read(g + 4, 1)[0],
                    title=cs(vp.r32(g + 48)), val=cs(vp.r32(g + 56))) if g else {}

    def perf_visible():
        f = vp.r32(ui + UI_PERF)
        tab = vp.r32(vp.r32(f + 4) + 8)
        return [vp.r32(vp.r32(tab + 4 * vp.r32(f + PERF_SLOTS + 4 * k)) + 0xc) & 1 for k in range(3)]

    def strips():
        dlw, prim, n, res = vp.eve.last_dl, None, 0, []
        for i in range(len(dlw) // 4):
            w = struct.unpack_from('<I', dlw, 4 * i)[0]
            if w == 0:
                break
            if w >> 24 == 0x1f:
                prim, n = w & 15, 0
            elif w >> 30 == 1 and prim == 4:
                n += 1
            elif w == 0x21000000 and prim == 4:
                res.append(n)
        return res

    s.run_ms(300)
    vp.eve.cmd_log.clear()                               # REC pill (canvas 35): Live Rec (left soft key) on / off
    s.tap(7, after_ms=500)
    on = 'REC' in d.texts()
    s.tap(7, after_ms=500)
    vp.eve.cmd_log.clear()
    s.run_ms(300)
    s.tap(8, hold_ms=40, after_ms=200), s.tap(8, hold_ms=40, after_ms=300)   # a redraw of the bar
    check('top bar: REC while Live Rec is on, gone when off', on and 'REC' not in d.texts(), f'{on} {d.texts()[-6:]}')
    s.tap(9, after_ms=500)                               # Perform
    d.hold(0, [19])                                      # track 1 picked
    d.release(0, [19])
    s.run_ms(300)
    for col, name, pts in GROUPS:
        d.hold(3, [col])
        s.run_ms(400)
        st = state()
        check(f'{name}: the card is up, stock widgets hidden',
              st.get('wmode') == WMODE_PAGE and st.get('page') == PG_PERF and perf_visible() == [0, 0, 0], str(st))
        check(f'{name}: name and value read', st.get('title') == name and st.get('val'), str(st))
        if pts:
            check(f'{name}: its curve is drawn', pts in strips(), str(strips()))
        s.shot(os.path.join(out, f'perform_{col:02d}_{name.split()[0].lower()}.png'))
        d.release(3, [col])
        s.run_ms(300)
    s.tap(9, after_ms=500)                               # Perform off (stock keeps the last effect's screen until then)
    st = state()
    check('Perform off: no card', st.get('page') != PG_PERF, str(st))
    # the mixer (canvas 43): two tracks with their own Volume / Pan, both selected -> one strip each
    for tr in (0, 1):
        s.pad(tr, 0, hold_ms=40, after_ms=100)
    def select(want_mask):                               # exactly these tracks (a tap toggles; from none, hold them)
        for _ in range(8):
            m = vp.r32(d.sel + 0x0c) & 0xffff
            if m == want_mask:
                return
            if m == 0:
                trs = [r for r in range(8) if want_mask >> r & 1]
                for r in trs:
                    d.hold(r, [19])
                for r in reversed(trs):
                    d.release(r, [19])
            else:
                r = ((m ^ want_mask) & -(m ^ want_mask)).bit_length() - 1
                d.hold(r, [19]), d.release(r, [19])
            s.run_ms(200)
    for tr, dv, dp in ((0, -3, -20), (1, -8, 30)):
        select(1 << tr)
        s.touch(6)
        s.run_ms(300)
        s.knob(6, dv, after_ms=300)
        s.tap(3, after_ms=200)
        s.knob(6, dp, after_ms=300)
        s.tap(0, after_ms=200)
    want = [tuple(d.param(tr, 0, i) for i in (0, 1)) for tr in (0, 1)]
    select(3)
    s.touch(6)
    s.run_ms(500)
    g = vp.r32(ram + PAGES_PTR)
    mix = struct.unpack('<2h', vp.mu.mem_read(g + PG_MIX, 4))
    check('mixer: both tracks own values read', vp.r32(d.sel + 0x0c) & 0xffff == 3 and want[0] != want[1] and
          mix == (want[0][0], want[1][0]), f'{want} mix {mix} sel {vp.r32(d.sel + 0x0c) & 0xffff:#x}')
    # the mixer's controls: the encoder sets the highlighted track's volume only; the top key moves to the next track
    def hl():                                            # the highlighted track
        return vp.mu.mem_read(g + PG_MIX_SEL, 1)[0]
    before = [d.param(tr, 0, 0) for tr in (0, 1)]
    h0 = hl()
    s.turn(-5, after_ms=400)
    mid = [d.param(tr, 0, 0) for tr in (0, 1)]
    s.tap(0, after_ms=300)
    h1 = hl()
    s.turn(-5, after_ms=400)
    after = [d.param(tr, 0, 0) for tr in (0, 1)]
    check('mixer: encoder sets the highlighted track (1), top key moves to 2',
          (h0, h1) == (0, 1) and mid == [max(0, before[0] - 500), before[1]] and after == [mid[0], max(0, before[1] - 500)],
          f'{before} {mid} {after} highlight {h0} -> {h1}')
    # the control rules: Shift + encoder = 10 x steps on the highlighted track; 0 DB resets it; the click is stock's Menu
    hb, vb = hl(), [d.param(tr, 0, 0) for tr in (0, 1)]
    vp.inputs.button(10, 0)
    s.run_ms(150)
    s.turn(1, after_ms=300)
    vp.inputs.button(10, 1)
    s.run_ms(300)
    va = [d.param(tr, 0, 0) for tr in (0, 1)]
    s.tap(3, after_ms=300)                               # 0 DB: the highlighted track back to 7600
    z = d.param(hb, 0, 0)
    s.tap(6, after_ms=400)
    menu = d.menu_is_open()
    s.tap(7, after_ms=400)                               # Back out of the Menu
    check("mixer: Shift + encoder = 10 x on the highlighted track only; 0 DB resets it; the click opens stock's Menu",
          va[hb] == min(10000, vb[hb] + 1000) and va[1 - hb] == vb[1 - hb] and z == 7600 and menu, f'{hb} {vb}->{va} menu {menu} 0dB {z}')
    s.shot(os.path.join(out, 'mixer.png'))
    # the pattern view (canvas 34): key 2; pattern 1 has trigs, 2 is empty; a pad picks pattern 2 (stopped: at once)
    s.tap(7, after_ms=400)                               # Back: the overview
    s.tap(2, after_ms=600)
    g = vp.r32(ram + PAGES_PTR)
    used = vp.r32(g + PG_COLORS) + COL_PAT
    u = vp.mu.mem_read(used, 16) if used > 0x1000 else b'\0' * 16
    check('pattern view: up, pattern 1 has content, 2 is empty', state().get('page') == PG_PAT and u[0] & 3 == 1,
          f'{state()} used {bytes(u).hex()}')
    on0 = d.is_on(0, 0)
    vp.eve.cmd_log.clear()
    d.hold(0, [0])                                       # stock: hold the pattern's pad, Shift + Fill deletes it
    vp.inputs.button(10, 0), s.run_ms(100)
    s.tap(1, after_ms=500)
    vp.inputs.button(10, 1), s.run_ms(100)
    d.release(0, [0]), s.run_ms(500)
    check('pattern view: pad + Shift + Fill (stock) deletes the pattern, no left keys', on0 and not d.is_on(0, 0)
          and not d.is_on(1, 0) and 'DELETE' not in d.texts(), f'on {on0} now {d.is_on(0, 0)} {d.texts()[-8:]}')
    s.pad(0, 1, hold_ms=40, after_ms=500)
    s.shot(os.path.join(out, 'pattern.png'))
    s.tap(2, after_ms=500)
    check('pattern view: key 2 again, gone', state().get('page') != PG_PAT, str(state()))
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
