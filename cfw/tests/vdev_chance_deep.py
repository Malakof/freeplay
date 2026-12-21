#!/usr/bin/env python3
"""Chance pairs 2 / 3 in depth (chance.c, hooks.c, pages.c; user 2026-12-05: "every single possible function") on the
virtual Play+ / Play RT / K66. The decisions and the actions are read inside the firmware, every trig on every loop:
hooks on cfw_chance_dec (entry: the condition, stock's loop count and group flags; return: the result, cfw_ram's
cx_pass / cx_a), stock's randomizer fw_rnd_mod (the action each call applies, what it changes) and cfw_mod_lock.
Stock's own decision (fw_chance, RE: Play+ FUN_6010b22c) is the model; pair 1 (stock's path) checks the model.
  storage: every condition pair (43 x 43) with actions and lock-only round trips, the step's other bits untouched; an
    X past the list reads none; a pattern switch away and back keeps all 18 bits; copy / paste / undo / redo of trigs
    whose patterns cover every bit
  decisions: 256 trigs on 16 tracks; each of the 42 conditions on pair 1 (stock), pair 2 and pair 3: Group With Last
    and the 32 Play / Skip exactly as the model on every loop, the 9 percentages at their rate; the play rule on every
    trig and loop (a passing pair with Play Step, or any Rnd action; lock-only never); cx_a = the actions' stock values
  actions: each of the 8 (sample tracks; not Rnd Microtune / Rnd Sample End) and 7 (bank 2) on pair 2 and on pair 3
    applied on exactly the loops its pair passes, pair 1's only when pair 1 passes, two at once (Rnd Note + Rnd
    Sample), what each changes = the same action on pair 1; the trigs' bytes as before after playing
  lock-only: never plays; its locks sent on exactly the loops it would play
  UI: Shift + PREV / NEXT (the top / bottom key) step pairs 1..3 (clamped; user, 2026-12-07); each row's knob edits that pair on every trig of the track, clamped
    (chance 0..42, actions 0..7 / bank 2 0..6), the box names each value; a held trig alone; compaction 3 -> 2
usage: vdev_chance_deep.py <patched.ppf> [--loops N]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import math
import os
import re
import struct
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
PLAY = 'play-1.6.0' in PROF
K66 = PROF.endswith('k66')
APP = 0x1fff44a8 if K66 else 0x2000aa68 if PLAY else 0x20018c18
SCR = 0x1fff8800 if K66 else 0x81fff000
SCRP = SCR + 0x40
DEC_SITE = 0x48dfe if K66 else 0x6006ea3e if PLAY else 0x6010b3aa   # target.json: the bl to cfw_chance_dec
LD = os.path.join(TOP, 'cfw', 'targets', 'play-1.6.0/k66' if K66 else 'play-1.6.0/rt1062' if PLAY else 'playplus-1.3.0',
                  'symbols.ld')
BTN_TOP, BTN_BOT, BTN_PLAY, BTN_SHIFT, BTN_BACK, BTN_COPY, BTN_PERFORM = 0, 3, 8, 10, 7, 5, 9
STEP_CX2, STEP_ACT, STEP_MASK = 0x25, 0x23, 0x26
SP_PAN, SP_NOTE, SP_CHANCE, SP_ACTION = 1, 6, 18, 19
CX_MARK, CHANCES, MOD_TRACKS = 0x7e, 43, 8
ACT_S = [0, 1, 2, 3, 5, 6, 7, 9]                                  # chance.c act_s: a sample track's 8 (stock values)
OURS = 0x7fe00000                                               # mask bits 21..30


def act_val(t, i):
    return ACT_S[i & 7] if t < MOD_TRACKS else (i if i < 7 else 0)


def model(c, cnt, f10, f12):
    """stock's decision (FUN_6010b22c); None: a percentage (random)"""
    if c == 0:
        return 1
    if f10:
        return f12 & 1
    if 1 <= c <= 9:
        return None
    if 11 <= c <= 26:
        u = c - 11
        a = (u >> 2) + 1
        per = (u & 3) + 1 + a
        return int(cnt - per * int(cnt / per) < a)
    if 27 <= c <= 42:
        u = c - 27
        sk = (u >> 2) + 1
        per = (u & 3) + 1 + sk
        return int(sk <= cnt - per * int(cnt / per))
    if c == 10:
        return f12 & 1
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--loops', type=int, default=24)
    ap.add_argument('--ui', action='store_true', help='the Chance page only (no storage, no playing)')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    import hle
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    ld = {}
    for ln in open(LD):
        m = re.match(r'\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*;', ln)
        if m:
            ld[m.group(1)] = int(m.group(2), 16)
    reg = vp.mu.reg_read

    def u32(x):
        return struct.unpack('<I', bytes(vp.mu.mem_read(x, 4)))[0]

    def u8(x):
        return vp.mu.mem_read(x, 1)[0]

    def cstr(x):
        b = bytes(vp.mu.mem_read(x, 40))
        return b[:b.index(0)].decode('latin1')
    cnames = [cstr(u32(ld['fw_chance_names'] + 4 * i)) for i in range(CHANCES)]
    snames = [cstr(u32(ld['fw_action_names'] + 4 * i)) for i in range(10)]
    bnames = [cstr(u32(ld['fw_action_names2'] + 4 * i)) for i in range(7)]
    check('stock\'s lists: 43 conditions, 10 / 7 actions; pairs 2 / 3 leave out Rnd Microtune and Rnd Sample End',
          cnames[0] == 'Always' and cnames[10] == 'Group With Last' and cnames[42] == 'Skip 4 | Play 4' and
          snames[0] == bnames[0] == 'Play Step' and sorted(set(range(10)) - set(ACT_S)) ==
          sorted(snames.index(n) for n in ('Rnd Microtune', 'Rnd Sample End')), f'{cnames[:3]} {snames} {bnames}')

    def trk(t):
        return vp.call_fn(sym['cfw_app_track'] | 1, APP, t, 0)

    def step(t, k):
        tr = trk(t)
        return vp.call_fn(u32(u32(tr)), tr, k) if tr else 0

    def is_on(st):
        return bool(st) and vp.call_fn(u32(u32(st) + 0x0c), st) & 0xff

    def setp(st, i, v):
        vp.call_fn(u32(u32(st) + 0x10), st, i, v & 0xffffffff)

    def getp(st, i):
        vp.mu.mem_write(SCR, b'\0\0')
        vp.call_fn(u32(u32(st) + 0x18), st, i, SCR)
        return struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0]

    def cx(st):                                      # (c2, c3, lock-only, a2, a3)
        vp.mu.mem_write(SCRP, bytes(8))
        vp.call_fn(sym['cfw_cx_get'] | 1, st, SCRP)
        return tuple(vp.mu.mem_read(SCRP + 1, 5))

    def put(st, c2, c3, a2=0, a3=0, tl=0):
        vp.mu.mem_write(SCRP, bytes([0, c2, c3, tl, a2, a3, 0, 0]))
        vp.call_fn(sym['cfw_cx_put'] | 1, st, SCRP)

    def raw(st):
        return bytes(vp.mu.mem_read(st + 0x10, 0x1a))

    def theirs(b):                                   # a step's bytes without ours (the X byte, mask bits 21..30)
        b = bytearray(b)
        b[STEP_CX2 - 0x10] = 0
        m = struct.unpack_from('<I', b, STEP_MASK - 0x10)[0] & ~OURS
        struct.pack_into('<I', b, STEP_MASK - 0x10, m)
        return bytes(b)

    def shift_key(b, hold=False):
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(80)
        if hold:                                     # (Shift held: the CFW's Shift layer)
            vp.inputs.button(BTN_SHIFT, 2)
            s.run_ms(60)
        s.tap(b, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(200)

    hle.enable_audio(vp)
    s.run_ms(300)
    # ---- 256 trigs: every step of the 16 tracks (bank 1: rows 0..7 = tracks 1..8, bank 2: tracks 9..16) ----
    for b in (0, 1):
        if b:
            shift_key(2)                             # bank 2
        for r in range(8):
            for k in range(16):
                s.pad(r, k, hold_ms=30, after_ms=50)
    s.run_ms(300)
    ST = {(t, k): step(t, k) for t in range(16) for k in range(16)}
    on = sum(1 for x in ST.values() if is_on(x))
    check('256 trigs on the 16 tracks', on == 256, str(on))

    if not a.ui:
        # ---- storage ----
        st = ST[0, 0]
        setp(st, SP_NOTE, 50)                            # stock locks beside ours (and the trig bit)
        setp(st, 3, 40)
        put(st, 0, 0)
        base, bad, n = theirs(raw(st)), [], 0
        for c2 in range(CHANCES):
            for c3 in range(CHANCES):
                v = (c2, c3, (c2 + c3) & 1, (7 * c2 + c3) % 8, (c2 + 3 * c3) % 8)
                put(st, v[0], v[1], v[3], v[4], v[2])
                n += 1
                if cx(st) != v or theirs(raw(st)) != base:
                    bad.append((v, cx(st)))
        check(f'storage: every pair of conditions (43 x 43 = {n}) with actions and lock-only reads back, the step\'s own bits '
              'untouched', not bad, str(bad[:4]))
        bad = []
        def put_n(st, n, tl):                            # the pairs' number as stored (chance.c): byte + mask 21..27, 29, 30
            m = u32(st + STEP_MASK) & ~OURS | (n << 13 & 0x0fe00000) | (n << 14 & 0x60000000) | tl << 28
            vp.mu.mem_write(st + STEP_CX2, bytes([n & 0xff]))
            vp.mu.mem_write(st + STEP_MASK, struct.pack('<I', m))
        for n in (118591, 120000, 131071):               # a number past the list (a damaged step): no pairs
            put_n(st, n, 1)
            if cx(st) != (0, 0, 1, 0, 0):
                bad.append((n, cx(st)))
        check('storage: a number past 344 x 344 reads as no pairs (lock-only kept)', not bad, str(bad))
        bad = []
        for n in (1, 42, 47, 101, 108, 121, 255):        # stock's junk in param 21's byte, none of our mask bits (2026-12-13)
            for tl in (0, 1):
                put_n(st, n, tl)
                if cx(st) != (0, 0, tl, 0, 0):
                    bad.append((n, tl, cx(st)))
        check("storage: stock's junk in param 21's byte (Polyend's projects: 121, 42; hardware trigs: 47, 101, 108) reads as "
              'no pairs', not bad, str(bad))
        put(st, 0, 0)
        # every bit both ways across track 1's 16 trigs (the pairs' number, lock-only)
        PAT = [(42, 42, 7, 7, 1), (23, 16, 5, 2, 0), (42, 2, 0, 0, 0), (41, 5, 1, 6, 1), (39, 11, 3, 4, 0), (35, 23, 2, 3, 1),
               (1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 0, 1, 0), (0, 0, 0, 0, 1), (21, 21, 4, 4, 0),
               (10, 10, 6, 1, 1), (11, 27, 0, 7, 0), (27, 11, 7, 0, 1), (0, 0, 0, 0, 0)]
        for k, p in enumerate(PAT):
            put(ST[0, k], p[0], p[1], p[2], p[3], p[4])

        def pat_back():
            return [(cx(step(0, k))[0], cx(step(0, k))[1], cx(step(0, k))[3], cx(step(0, k))[4], cx(step(0, k))[2])
                    for k in range(16)]
        shift_key(2)                                     # bank 1 again (the pads: track 1)
        s.tap(2, after_ms=400)                           # pattern mode: pattern 2, then 1 (stock writes / reads them)
        s.pad(0, 1, hold_ms=60, after_ms=800)
        s.tap(2, after_ms=400)
        other = [cx(step(0, k)) for k in range(16)]
        s.tap(2, after_ms=400)
        s.pad(0, 0, hold_ms=60, after_ms=800)
        s.tap(2, after_ms=400)
        back = pat_back()
        check('pattern 2 has none of them (switched)', all(x == (0, 0, 0, 0, 0) for x in other), str(other[:3]))
        check('pattern 1 again: all 18 bits of every trig as they were', back == PAT,
              str([(i, PAT[i], back[i]) for i in range(16) if back[i] != PAT[i]][:3]))

        def on_pad(k, fn):
            vp.inputs.pad(0, k, 0)
            s.run_ms(150)
            fn()
            vp.inputs.pad(0, k, 1)
            s.run_ms(300)

        def copy():
            s.tap(BTN_COPY, after_ms=300)
        put(step(0, 15), 21, 21, 4, 4, 0)
        for src in (0, 1, 13):                           # copy / paste: the bit patterns (all X bits, actions, lock-only)
            mine = pat_back()[15]
            on_pad(src, copy)
            on_pad(15, lambda: shift_key(BTN_COPY))
            got = pat_back()[15]
            check(f'copy / paste trig {src + 1} -> 16: {PAT[src]} carried', got == PAT[src], str(got))
            presses = 0
            while presses < 4 and pat_back()[15] != mine:
                shift_key(BTN_BACK)                      # Undo (the first presses may leave a screen)
                presses += 1
            check(f'undo: trig 16 its own {mine} again', pat_back()[15] == mine, str(pat_back()[15]))
            shift_key(BTN_PERFORM)                       # Redo
            check(f'redo: {PAT[src]} again', pat_back()[15] == PAT[src], str(pat_back()[15]))
        s.tap(BTN_BACK, after_ms=300)
        for k in range(16):                              # (a trig's pad held for Copy and let go: stock's tap took it)
            if not is_on(step(0, k)):
                s.pad(0, k, hold_ms=30, after_ms=80)
        ST = {(t, k): step(t, k) for t in range(16) for k in range(16)}
        on = sum(1 for x in ST.values() if is_on(x))
        check('256 trigs again', on == 256, str(on))

        # ---- the decisions' set-up: every trig its role ----
        cfg = {}
        free_s = [(t, k) for t in range(8) for k in range(16)]
        free_b = [(t, k) for t in range(8, 16) for k in range(16)]
        i_note = snames.index('Rnd Note')
        i_samp = ACT_S.index(snames.index('Rnd Sample'))

        def role(slots, name, c1=0, a1=0, c2=0, c3=0, a2=0, a3=0, tl=0):
            key = slots.pop(0)
            cfg[key] = dict(role=name, c1=c1, a1=a1, c2=c2, c3=c3, a2=a2, a3=a3, tl=tl)
        for i in range(1, 8):                            # sample tracks: each action on pair 2, on pair 3, and on pair 1
            role(free_s, 'act2', c2=0, a2=i)
            role(free_s, 'act3', c3=0, a3=i)
            role(free_s, 'act1', a1=ACT_S[i], c2=11)     # (pair 2 set: the pairs' path, pair 1 always passes)
        for i in range(1, 7):                            # bank 2's
            role(free_b, 'act2', c2=0, a2=i)
            role(free_b, 'act3', c3=0, a3=i)
            role(free_b, 'act1', a1=i, c2=11)
        role(free_s, 'two', a1=i_note, a2=i_samp)        # Rnd Note (pair 1) + Rnd Sample (pair 2), every loop
        role(free_s, 'p1act', c1=11, a1=i_note, c2=27)   # pair 1 Play 1 | Skip 1 with Rnd Note, pair 2 Skip 1 | Play 1
        role(free_s, 'rnd50', c1=42, c2=5, a2=1)         # a Rnd action on pair 2 at 50%: always plays
        role(free_s, 'or50', c1=42, c2=5)                # pair 1 Skip 4 | Play 4 or pair 2 50%
        role(free_s, 'tl2', c2=27, tl=1)                 # lock-only: pair 2 Skip 1 | Play 1
        role(free_s, 'tl1', c1=5, tl=1)                  # lock-only: pair 1 50%
        role(free_s, 'tl0', tl=1)                        # lock-only, no conditions
        rest = free_s + free_b
        for c in range(1, CHANCES):                      # each condition on pair 1 (stock), pair 2, pair 3
            for nm in ('ref', 'p2', 'p3'):
                if c == 10:                              # Group With Last: a 50% trig just before it
                    role(rest, 'gprev', c1=5)
                role(rest, nm, **{'ref': dict(c1=c), 'p2': dict(c2=c), 'p3': dict(c3=c)}[nm])
        for c in range(1, 10):                           # the percentages: more of them (their rates)
            for _ in range(4):
                role(rest, 'p2', c2=c)
                role(rest, 'p3', c3=c)
        for key in rest:
            cfg[key] = dict(role='plain', c1=0, a1=0, c2=0, c3=0, a2=0, a3=0, tl=0)
        sig = {}
        for (t, k), c in cfg.items():
            st = ST[t, k]
            setp(st, SP_CHANCE, c['c1'])
            setp(st, SP_ACTION, c['a1'])
            setp(st, SP_NOTE, (t * 16 + k) % 128)        # (each trig's bytes its own: its note and pan)
            setp(st, SP_PAN, t // 8 + 1)
            put(st, c['c2'], c['c3'], c['a2'], c['a3'], c['tl'])
            sig[raw(st)] = (t, k)
        check('every trig\'s bytes its own (the decisions find their trig)', len(sig) == 256, str(len(sig)))

        # ---- hooks ----
        rec = defaultdict(list)
        addr = {}
        pend = {}
        ram = ld['cfw_ram']
        off = []
        rm = []

        def keyof(st):
            if st not in addr:
                addr[st] = sig.get(raw(st))
            return addr[st]

        def dec_in(vp):
            data = reg(UC_ARM_REG_R2)
            pend['d'] = (reg(UC_ARM_REG_R0), reg(UC_ARM_REG_R1), struct.unpack('<i', bytes(vp.mu.mem_read(data + 10, 4)))[0],
                         u8(data + 0x10), u8(data + 0x12))
            pend['lock'] = 0

        def dec_out(vp):
            if 'd' not in pend:
                return
            st, c, cnt, f10, f12 = pend.pop('d')
            key = keyof(st)
            x = dict(c=c, cnt=cnt, f10=f10, f12=f12, res=reg(UC_ARM_REG_R0), lock=pend.get('lock', 0), ms=vp.ms)
            if not off and key and (cfg[key]['c2'] or cfg[key]['c3'] or cfg[key]['a2'] or cfg[key]['a3']):
                for o in range(0, 252, 4):            # cfw_view.cx_st in cfw_ram: the step this decision was for
                    if u32(ram + o) == st:
                        off.append(o)
                        break
            if off and u32(ram + off[0]) == st:       # (then cx_pass, cx_a[2])
                x.update(pas=u8(ram + off[0] + 4), a=(u8(ram + off[0] + 5), u8(ram + off[0] + 6)))
            rec[key].append(x)

        def lock_in(vp):
            pend['lock'] = 1

        def rm_in(vp):
            st = reg(UC_ARM_REG_R1)
            key = addr.get(st)
            # (a call for this trig's playing: in its decision's tick, after it; stock also reads Chance and Micro Move
            # through the randomizer before deciding, with "passed" set: those belong to no decision)
            n = len(rec[key]) - 1 if key and rec[key] and vp.ms - rec[key][-1]['ms'] <= 1 and 'd' not in pend else -1
            rm.append(dict(key=key if n >= 0 else None, n=n, idx=reg(UC_ARM_REG_R2),
                               v=struct.unpack('<i', struct.pack('<I', reg(UC_ARM_REG_R3)))[0],
                               passed=u8(reg(UC_ARM_REG_SP)), act=u8(st + STEP_ACT), m19=u32(st + STEP_MASK) >> 19 & 1,
                               lr=reg(UC_ARM_REG_LR) & ~1))

        def rm_out(vp, at):                               # (the call's own return: its LR on entry)
            if rm and 'out' not in rm[-1] and rm[-1]['lr'] == at:
                rm[-1]['out'] = struct.unpack('<i', struct.pack('<I', reg(UC_ARM_REG_R0)))[0]
        vp.hook_addr(sym['cfw_chance_dec'], dec_in)
        vp.hook_addr(DEC_SITE + 4, dec_out)
        vp.hook_addr(sym['cfw_mod_lock'], lock_in)
        vp.hook_addr(ld['fw_rnd_mod'], rm_in)
        lo = sym['cfw_chance_rmod'] & ~1
        hi = min([v & ~1 for v in sym.values() if (v & ~1) > lo] + [lo + 0x100])
        code = bytes(vp.mu.mem_read(lo, hi - lo))
        hw = lambda i: struct.unpack_from('<H', code, i)[0]  # noqa: E731
        # the return sites of its calls (bl, blx rN: a module's long calls), each kept for the randomizer's calls that
        # return there (the call may go through code the compiler outlined, which branches on to fw_rnd_mod)
        ret = [lo + i + 4 for i in range(0, len(code) - 3, 2) if hw(i) & 0xf800 == 0xf000 and hw(i + 2) & 0xd000 == 0xd000]
        ret += [lo + i + 2 for i in range(0, len(code) - 1, 2) if hw(i) & 0xff87 == 0x4780]
        for x in ret:
            vp.hook_addr(x, lambda vp, x=x: rm_out(vp, x))
        check('cfw_chance_rmod makes calls (their return sites found)', len(ret) >= 1, hex(lo))

        # ---- play: until every decided trig has a.loops decisions ----
        need = [k for k, c in cfg.items() if c['role'] != 'plain']
        s.tap(BTN_PLAY, hold_ms=40, after_ms=500)
        for _ in range(a.loops * 2 + 30):
            s.run_ms(1000)
            if min(len(rec[k]) for k in need) >= a.loops:
                break
        s.tap(BTN_PLAY, hold_ms=40, after_ms=500)
        lens = sorted(len(rec[k]) for k in need)
        check(f'every trig with conditions decided on each loop ({a.loops}+)', lens[0] >= a.loops, f'{lens[:4]} .. {lens[-2:]}')
        print(f'     trigs without conditions decided by stock: {sum(1 for k, c in cfg.items() if c["role"] == "plain" and rec[k])}'
              f' of {sum(1 for c in cfg.values() if c["role"] == "plain")}', flush=True)
        check('every decision found its trig', not rec[None], str(len(rec[None])))
        check('cfw_view.cx_st found (the decision\'s step)', bool(off))

        # ---- the decisions ----
        errs = defaultdict(list)
        rates = defaultdict(lambda: [0, 0])
        for key, xs in rec.items():
            if not key:
                continue
            c = cfg[key]
            t = key[0]
            extra = bool(c['c2'] or c['c3'] or c['a2'] or c['a3'] or c['tl'])
            A2, A3 = act_val(t, c['a2']), act_val(t, c['a3'])
            set2, set3 = bool(c['c2'] or A2), bool(c['c3'] or A3)
            for n, x in enumerate(xs):
                m1 = model(c['c1'], x['cnt'], x['f10'], x['f12'])
                if x['c'] != (CX_MARK if extra and c['c1'] == 0 else c['c1']):
                    errs['the condition stock reads (pair 1, or CX_MARK)'].append((key, n, x['c']))
                if not extra:
                    if m1 is not None and x['res'] != m1:
                        errs['pair 1 (stock) = the model'].append((key, n, x['res'], m1, x['cnt']))
                    if 1 <= c['c1'] <= 9:
                        rates[('ref', c['c1'])][0] += x['res'] & 1
                        rates[('ref', c['c1'])][1] += 1
                    continue
                if c['tl']:                              # (lock-only: decided before cx_st is set, never plays)
                    b = [model(c['c1'], x['cnt'], x['f10'], x['f12'])] + [model(cc, x['cnt'], x['f10'], x['f12']) if cc
                                                                           else 0 for cc in (c['c2'], c['c3'])]
                    plays = None if None in b else int(any(b))
                    if x['res'] != 0 or (plays is not None and x['lock'] != plays):
                        errs['lock-only: never plays, its locks exactly when it would'].append((key, n, x['res'], x['lock'], plays))
                    continue
                if 'pas' not in x:
                    errs['cx_st set for a trig with pairs 2 / 3'].append((key, n))
                    continue
                b0, b1, b2 = x['pas'] & 1, x['pas'] >> 1 & 1, x['pas'] >> 2 & 1
                if c['c1'] and m1 is not None and b0 != m1:
                    errs['pair 1 passed = the model'].append((key, n, b0, m1))
                if not c['c1'] and not b0:
                    errs['pair 1 Always passes'].append((key, n))
                for b, cc, st_, nm in ((b1, c['c2'], set2, 'p2'), (b2, c['c3'], set3, 'p3')):
                    want = model(cc, x['cnt'], x['f10'], x['f12']) if st_ else 0
                    if want is None:
                        rates[(nm, cc)][0] += b
                        rates[(nm, cc)][1] += 1
                    elif b != (want if st_ else 0):
                        errs[f'pair {nm[1]} passed = stock\'s model for its condition'].append((key, n, cc, b, want, x['cnt']))
                plays = int((b0 and not c['a1']) or (b1 and not A2) or (b2 and not A3) or bool(c['a1']) or (set2 and A2 > 0)
                            or (set3 and A3 > 0))
                if c['tl']:
                    if x['res'] != 0 or x['lock'] != plays:
                        errs['lock-only: never plays, its locks exactly when it would'].append((key, n, x['res'], x['lock'], plays))
                elif x['res'] != plays or x['lock']:
                    errs['the play rule (a passing Play Step pair, or any Rnd action)'].append((key, n, x['res'], plays, x['pas']))
                if x['a'] != (A2, A3):
                    errs['cx_a = the actions\' stock values'].append((key, n, x['a'], (A2, A3)))
        for nm in ('the condition stock reads (pair 1, or CX_MARK)', 'pair 1 (stock) = the model', 'cx_st set for a trig with pairs 2 / 3',
                   'pair 1 passed = the model', 'pair 1 Always passes', 'pair 2 passed = stock\'s model for its condition',
                   'pair 3 passed = stock\'s model for its condition', 'the play rule (a passing Play Step pair, or any Rnd action)',
                   'lock-only: never plays, its locks exactly when it would', 'cx_a = the actions\' stock values'):
            check(f'decisions: {nm}', not errs[nm], f'{len(errs[nm])}: {errs[nm][:3]}')
        seen = {cfg[k]['c2'] for k in rec if k and cfg[k]['role'] == 'p2'}
        check('pair 2 and pair 3 ran every condition 1..42', seen == set(range(1, 43)) and
              {cfg[k]['c3'] for k in rec if k and cfg[k]['role'] == 'p3'} == set(range(1, 43)))
        gwl = [x['f12'] for k in rec if k and cfg[k]['role'] in ('p2', 'p3') and 10 in (cfg[k]['c2'], cfg[k]['c3'])
               for x in rec[k]]
        check('Group With Last met both a played and a skipped previous trig', 0 in gwl and 1 in gwl, str(gwl[:10]))
        bad = []
        for (nm, c), (k, n) in sorted(rates.items()):
            p = (10 - c) / 10
            tol = 4 * math.sqrt(p * (1 - p) / n) + 0.03
            if abs(k / n - p) > tol:
                bad.append((nm, cnames[c], round(k / n, 2), n))
        check('the percentages at their rate (pair 1 stock, pair 2, pair 3; 4 sigma)', not bad and len(rates) == 27,
              f'{bad} {len(rates)}')

        # ---- the actions ----
        by = defaultdict(lambda: defaultdict(set))       # key -> loop -> the actions applied (passed, param 19 locked)
        changed = defaultdict(set)                       # (bank 2, action, pair 1 or not) -> the parameters it changed
        for e in rm:
            if e['key'] and e['passed'] == 1 and e['act'] and e['m19']:
                by[e['key']][e['n']].add(e['act'])
                if 'out' in e:
                    r = cfg[e['key']]['role']
                    if r in ('act1', 'act2', 'act3') and e['out'] != e['v']:
                        changed[(e['key'][0] >= 8, e['act'], r == 'act1')].add(e['idx'])
        errs = []
        for key, xs in rec.items():
            if not key or not xs or 'pas' not in xs[0]:
                continue
            c = cfg[key]
            A2, A3 = act_val(key[0], c['a2']), act_val(key[0], c['a3'])
            for n, x in enumerate(xs):
                if c['tl'] or 'pas' not in x:
                    continue
                want = {v for v, ok in ((c['a1'], x['pas'] & 1), (A2, x['pas'] >> 1 & 1), (A3, x['pas'] >> 2 & 1)) if v and ok}
                if by[key][n] != want:
                    errs.append((key, c['role'], n, sorted(by[key][n]), sorted(want)))
        check('actions: on every trig and loop, exactly the passing pairs\' actions reach stock\'s randomizer', not errs,
              f'{len(errs)}: {errs[:3]}')
        roles = defaultdict(set)
        for key, c in cfg.items():
            if c['role'] in ('act2', 'act3', 'act1'):
                v = c['a1'] if c['role'] == 'act1' else act_val(key[0], c['a2'] or c['a3'])
                if any(v in by[key][n] for n in by[key]):
                    roles[(key[0] >= 8, c['role'])].add(v)
        want_s, want_b = set(ACT_S[1:]), set(range(1, 7))
        check('actions: each sample-track action applied on pair 2, pair 3 and pair 1', all(roles[(False, r)] == want_s
              for r in ('act1', 'act2', 'act3')), str({r: sorted(roles[(False, r)]) for r in ('act1', 'act2', 'act3')}))
        check('actions: each bank-2 action applied on pair 2, pair 3 and pair 1', all(roles[(True, r)] == want_b
              for r in ('act1', 'act2', 'act3')), str({r: sorted(roles[(True, r)]) for r in ('act1', 'act2', 'act3')}))
        diff = []
        for b2, vals in ((False, ACT_S[1:]), (True, range(1, 7))):
            for v in vals:
                p1, p23 = changed[(b2, v, True)], changed[(b2, v, False)]
                print(f'     {"bank 2" if b2 else "sample"} {(bnames if b2 else snames)[v]}: changes params {sorted(p23)}'
                      f' (pair 1: {sorted(p1)})', flush=True)
                if p1 != p23:
                    diff.append(((bnames if b2 else snames)[v], sorted(p1), sorted(p23)))
        check('actions: each changes the same parameters on pair 2 / 3 as on pair 1 (stock\'s)', not diff, str(diff))
        check('actions: Rnd Note changes the note (both banks)', SP_NOTE in changed[(False, i_note, False)] and
              SP_NOTE in changed[(True, bnames.index('Rnd Note'), False)])
        two = next(k for k, c in cfg.items() if c['role'] == 'two')
        loops2 = [by[two][n] for n in range(len(rec[two]))]
        check('two at once: Rnd Note (pair 1) and Rnd Sample (pair 2) on every loop',
              loops2 and all(x == {i_note, ACT_S[i_samp]} for x in loops2), str(loops2[:3]))
        p1a = next(k for k, c in cfg.items() if c['role'] == 'p1act')
        pl = [(x['res'], 1 if i_note in by[p1a][n] else 0, x['pas'] & 1) for n, x in enumerate(rec[p1a])]
        check('pair 1\'s action only on the loops pair 1 passes (pair 2 plays the others)',
              all(r == 1 and app == b0 for r, app, b0 in pl) and {b0 for _, _, b0 in pl} == {0, 1}, str(pl[:6]))
        r50 = next(k for k, c in cfg.items() if c['role'] == 'rnd50')
        pl = [(x['res'], 1 if 1 in by[r50][n] else 0, x['pas'] >> 1 & 1) for n, x in enumerate(rec[r50])]
        check('a Rnd action on pair 2 at 50%: always plays, randomized only when it passes',
              all(r == 1 and app == b1 for r, app, b1 in pl) and {b1 for _, _, b1 in pl} == {0, 1}, str(pl[:6]))
        inv = {kk: b for b, kk in sig.items()}
        bad = [(x, raw(k).hex(), inv[x].hex()) for k, x in addr.items() if x and raw(k) != inv[x]]
        check('after playing: every trig\'s bytes as before (param 19 and its lock bit put back)', not bad, str(bad[:3]))

    else:
        shift_key(2)                                 # (bank 1)
    # ---- the Chance page ----
    for t in (0, 8):
        for k in range(16):
            st = ST[t, k]
            setp(st, SP_CHANCE, 5)                   # pair 1 50% (so pair 2 is not compacted into it)
            setp(st, SP_ACTION, 0)
            put(st, 0, 0)

    def texts():
        return ' '.join(d.texts())

    def pair_now():                                  # (the newest title: the log holds the frames since its clear)
        m = re.findall(r'CHANCE (\d)', texts())
        return int(m[-1]) if m else 0

    def knob(n, after_ms=500):                       # the Chance page's knob, the log cleared first (no stale names)
        vp.eve.cmd_log.clear()
        s.knob(4, n, after_ms=after_ms)

    def pick(n):                                     # Shift + NEXT n times (PREV -n times)
        vp.eve.cmd_log.clear()
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(80)
        vp.inputs.button(BTN_SHIFT, 2)
        s.run_ms(60)
        for _ in range(abs(n)):
            s.tap(BTN_BOT if n > 0 else BTN_TOP, after_ms=200)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(200)

    def all_cx(t):
        return [cx(ST[t, k]) for k in range(16)]

    def to_pair(p):
        if pair_now() != p:
            pick(p - pair_now())
        return pair_now() == p
    s.pad(0, 19, hold_ms=40, after_ms=300)           # track 1
    vp.eve.cmd_log.clear()
    s.touch(4)
    s.run_ms(800)
    s.shot(os.path.join(work, 'ui_track1.png'))
    print('     the page:', texts()[:200], flush=True)
    seq = [pair_now()]
    for n in (1, 1, 1, -2):
        pick(n)
        t = texts()
        seq.append(pair_now() if f'ACTION {pair_now()}' in t else -1)
    check('Shift + NEXT, NEXT, NEXT, PREV x2: pairs 1 > 2 > 3 > 3 (clamped) > 1, each box titled (CHANCE n / ACTION n)',
          seq == [1, 2, 3, 3, 1], str(seq))
    to_pair(2)
    s.tap(BTN_TOP, after_ms=300)
    knob(60, after_ms=500)
    check('pair 2\'s chance: up to Skip 4 | Play 4 (42) on all 16 trigs, named', all(x[0] == 42 for x in all_cx(0)) and
          cnames[42] in texts(), f'{all_cx(0)[:2]} {texts()[:100]}')
    knob(-60, after_ms=500)
    check('down to 0 with no action: the pair is off ("Off", not "Always": hardware 2026-12-12)',
          all(x[0] == 0 for x in all_cx(0)) and 'Off' in texts() and 'Always' not in texts(), str(all_cx(0)[:2]))
    knob(11, after_ms=500)
    check('11: Play 1 | Skip 1, named; pair 1 still 50%', all(x[0] == 11 for x in all_cx(0)) and cnames[11] in texts()
          and all(getp(ST[0, k], SP_CHANCE) == 5 for k in range(16)), str(all_cx(0)[:2]))
    s.tap(BTN_BOT, after_ms=300)
    bad = []
    for i in range(1, 8):
        knob(1, after_ms=400)
        if any(x[3] != i for x in all_cx(0)) or snames[ACT_S[i]] not in texts():
            bad.append((i, all_cx(0)[0], texts()[:80]))
    knob(5, after_ms=400)
    check('pair 2\'s action: each of the 8, named (sample track), stops at the last', not bad and
          all(x[3] == 7 for x in all_cx(0)), str(bad[:2]))
    knob(-20, after_ms=400)
    check('down to Play Step (0)', all(x[3] == 0 for x in all_cx(0)) and 'Play Step' in texts(), str(all_cx(0)[:2]))
    to_pair(3)
    s.tap(BTN_TOP, after_ms=300)
    knob(27, after_ms=500)
    s.tap(BTN_BOT, after_ms=300)
    knob(3, after_ms=500)
    check('pair 3: Skip 1 | Play 1 with action 3 on all 16; pair 2 unchanged',
          all(x == (11, 27, 0, 0, 3) for x in all_cx(0)), str(all_cx(0)[:2]))
    to_pair(2)
    s.tap(BTN_TOP, after_ms=300)
    knob(-60, after_ms=500)
    check('pair 2 emptied: pair 3 moves into it (compaction)', all(x == (27, 0, 0, 3, 0) for x in all_cx(0)),
          str(all_cx(0)[:2]))
    vp.inputs.pad(0, 3, 0)                            # a held trig: only it
    s.run_ms(200)
    knob(1, after_ms=400)
    vp.inputs.pad(0, 3, 1)
    s.run_ms(300)
    cs = all_cx(0)
    check('emptied: the boxes on the empty pair 3; a held trig: only its pair 3 moves (1), the others stay, '
          'the trig stays', cs[3] == (27, 1, 0, 3, 0) and all(cs[k] == (27, 0, 0, 3, 0) for k in range(16) if k != 3)
          and is_on(ST[0, 3]), str(cs[:5]))
    s.tap(BTN_BACK, after_ms=300)
    shift_key(2)                                     # bank 2, track 9
    s.pad(0, 19, hold_ms=40, after_ms=300)
    s.touch(4)
    s.run_ms(500)
    to_pair(2)
    s.tap(BTN_TOP, after_ms=300)
    knob(11, after_ms=500)
    s.tap(BTN_BOT, after_ms=300)
    knob(20, after_ms=500)
    top = all_cx(8)
    bad = []
    for i in range(6, -1, -1):
        if any(x[3] != i for x in all_cx(8)) or bnames[i] not in texts():
            bad.append((i, all_cx(8)[0], texts()[:80]))
        knob(-1, after_ms=400)
    check('bank 2: pair 2\'s action stops at its 7th (6), each of the 7 named', all(x[3] == 6 for x in top) and not bad,
          f'{top[:2]} {bad[:2]}')
    s.tap(BTN_BACK, after_ms=300)
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
