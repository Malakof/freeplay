#!/usr/bin/env python3
"""Reverb core check off-device (Unicorn, no vdev): stock's core against reverb.c's, on every board's code.
usage: rv_core.py <build dir> [parity,audio,cost]   (build dir: <dir>/playplus-1.3.0/PlayPlus_FreePlay.ppf and
       <dir>/play-1.6.0-k66/PolyendPlay_FreePlay.ppf, the universal file: RT and K66)
parity: reverb.c compiled with stock's behaviour (its test knobs) gives stock's core's output bit for bit (outputs
        and engine state), every board, every preset and the corners, 48 blocks of noise and 48 of silence.
audio:  stock vs FreePlay (Play+ code): per preset T30 of the impulse response, peak, L / R correlation; stress (all
        four params at the top, a full-scale 100 Hz square for 4 s, 4 s of silence): wraps (a step > 40000 between
        neighbouring samples), clipped samples, engine floats finite; a minute of silence: the states settle.
cost:   instructions per 128-frame block, stock vs FreePlay, each board."""
import os, sys, struct, math, random, subprocess, tempfile, json
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [TOP + '/cfw/tools']
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn import arm_const as A
from ppf import PPF

N = 128
ENG, B1, B2, IN, OL, OR, STK, RET = 0x20000000, 0x20010000, 0x20018000, 0x20020000, 0x20020400, 0x20020800, 0x20030000, 0x0FFF0000
# board: stock file, base, core, slot end, FreePlay file (in the build dir), cpu flags (target.json "cpu")
BOARDS = {
    'playplus': ('PlayPlus_v1.3.0.ppf', 0x60030000, 0x60111a88, 0x60111f64, 'playplus-1.3.0/PlayPlus_FreePlay.ppf',
                 ['-mcpu=cortex-m7', '-mfloat-abi=hard']),
    'rt': ('stock_firmware/PolyendPlay_v1.6.0.ppf', 0x60020000, 0x60075040, 0x6007551c,
           'play-1.6.0-k66/PolyendPlay_FreePlay.ppf', ['-mcpu=cortex-m7', '-mfloat-abi=hard']),
    'k66': ('stock_firmware/PolyendPlay_v1.6.0.ppf', 0x0, 0x17f28, 0x1840c, 'play-1.6.0-k66/PolyendPlay_FreePlay.ppf',
            ['-mcpu=cortex-m4', '-mfloat-abi=hard', '-mfpu=fpv4-sp-d16']),
}
# stock presets (RE_NOTES "Stock reverb"), values in id order 2 Damping, 1 Size, 4 Diffusion, 3 Predelay
PRESETS = [('Big Room', 16383, 16383, 24575, 16383), ('Small Room', 10157, 327, 26213, 2621),
           ('Uncharted', 5570, 29490, 32767, 4587), ('Drone', 15072, 32767, 32767, 32767),
           ('Analog Repeats', 26541, 19004, 0, 7536), ('Late', 10813, 16383, 24575, 32767),
           ('Bounce', 19332, 0, 17366, 32767), ('Stereo Drums', 5898, 4587, 10157, 0),
           ('Bright Sky', 3276, 23592, 32767, 7864), ('Space', 12123, 27851, 27851, 0),
           ('Transparent Hall', 0, 19987, 19987, 16055)]
CORNERS = [('max', 0, 32767, 32767, 32767), ('min', 32767, 0, 0, 0), ('init', None, None, None, None)]
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]


def image(path, base):
    return PPF(os.path.join(TOP, path) if not os.path.isabs(path) else path).image(base)


def variant(board):
    """reverb.c with stock's behaviour, compiled for the board: the .text.cfw_reverb bytes (no relocations)"""
    from elftools.elf.elffile import ELFFile
    d = tempfile.mkdtemp()
    o = os.path.join(d, 'rv.o')
    cc = os.environ.get('CC', 'clang')
    subprocess.run([cc, '-target', 'thumbv7em-none-eabihf', *BOARDS[board][5], '-mthumb', '-Oz', '-ffreestanding',
                    '-fno-builtin', '-ffunction-sections', '-std=c11', '-I', TOP + '/cfw/src', '-DRV_TIME_MAX=2.0f',
                    '-DRV_LFO_MASK=30', '-DRV_SMEAR=0.0f', '-DRV_OUT_WRAP', '-c', TOP + '/cfw/src/reverb.c', '-o', o],
                   check=True)
    e = ELFFile(open(o, 'rb'))
    if e.get_section_by_name('.rel.text.cfw_reverb'):
        raise SystemExit('variant: relocations in .text.cfw_reverb')
    return e.get_section_by_name('.text.cfw_reverb').data()


class Core:
    def __init__(self, img, base, entry, patch=None, count=False):
        self.mu = mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        mu.ctl_set_cpu_model(A.UC_CPU_ARM_MAX)
        size = (len(img) + 0xfff) & ~0xfff
        mu.mem_map(base, size)
        mu.mem_write(base, bytes(img))
        if patch:
            mu.mem_write(entry, patch)
        mu.mem_map(0x20000000, 0x40000)
        mu.mem_map(RET, 0x1000)
        mu.mem_write(RET, b'\x00\xbf' * 0x800)
        mu.reg_write(A.UC_ARM_REG_C1_C0_2, 0xF << 20)
        mu.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
        self.entry, self.n = entry, 0
        if count:  # (before the first run: Unicorn keeps translated blocks without a hook added later)
            mu.hook_add(UC_HOOK_CODE, lambda *a: setattr(self, 'n', self.n + 1))

    def init(self, damp, size, diff, pre):
        """stock's init (0x60112080) and param apply (0x6010fb60) in single precision"""
        mu = self.mu
        mu.mem_write(B1, bytes(0x10000))
        e = struct.pack('<iiII', 0, 0, B1, B2) + struct.pack('<4I', 0x3effffdd, 0x3f000000, 0x3fffffdd, 0x3effffdd) + \
            struct.pack('<4I', 0x3efffff2, 0x3f000000, 0x3ffffff2, 0x3efffff2)
        g, t, k, lp, p = f32(0.1), f32(0.7), f32(0.625), f32(0.2), 0
        if damp is not None:
            t = f32(f32(size) / f32(32767.0))
            lp = f32(f32(f32(-damp) / f32(32767.0)) + 1.0)
            k = f32(f32(diff * f32(0.85)) / f32(32767.0))
            p = int(f32(f32(pre) / f32(32767.0)) * f32(5000.0))
        e += struct.pack('<7f', g, t, k, lp, 0, 0, 0) + struct.pack('<if', p, 5.0)
        mu.mem_write(ENG, e)

    def block(self, x):
        mu = self.mu
        mu.mem_write(IN, struct.pack('<%dh' % N, *x))
        sp = STK - 8
        mu.mem_write(sp, struct.pack('<I', N))
        for r, v in ((A.UC_ARM_REG_R0, ENG), (A.UC_ARM_REG_R1, IN), (A.UC_ARM_REG_R2, OL), (A.UC_ARM_REG_R3, OR),
                     (A.UC_ARM_REG_SP, sp), (A.UC_ARM_REG_LR, RET | 1)):
            mu.reg_write(r, v)
        mu.emu_start(self.entry | 1, RET)
        return (struct.unpack('<%dh' % N, mu.mem_read(OL, 2 * N)), struct.unpack('<%dh' % N, mu.mem_read(OR, 2 * N)))

    def state(self):
        return struct.unpack('<7f', self.mu.mem_read(ENG + 0x30, 28)) + struct.unpack('<f', self.mu.mem_read(ENG + 0x50, 4))

    def icount(self, x):
        n0 = self.n
        self.block(x)
        return self.n - n0


def run(core, setting, blocks, seed=1, amp=16384):
    core.init(*setting[1:])
    rnd = random.Random(seed)
    L, R = [], []
    for b in range(blocks):
        x = [rnd.randint(-amp, amp) for _ in range(N)] if b < blocks // 2 else [0] * N
        l, r = core.block(x)
        L += l
        R += r
    return L, R


def cores(board, build):
    sf, base, entry, end, ff, _ = BOARDS[board]
    st = image(sf, base)
    return st, base, entry, image(os.path.join(build, ff), base)


def parity(build):
    ok = True
    for board in BOARDS:
        st, base, entry, _ = cores(board, build)
        var = variant(board)
        a, b = Core(st, base, entry), Core(st, base, entry, var)
        worst = (0, 0.0, '')
        for s in PRESETS + CORNERS:
            la, ra = run(a, s, 96)
            lb, rb = run(b, s, 96)
            d = [abs(p - q) for p, q in zip(la + ra, lb + rb)]
            mx, rms = max(d), math.sqrt(sum(v * v for v in d) / len(d))
            fa, fb = a.state(), b.state()
            if mx > worst[0] or rms > worst[1]:
                worst = (max(mx, worst[0]), max(rms, worst[1]), s[0])
            if mx or fa != fb:  # the same instructions' results: bit for bit
                ok = False
                print(f'  {board} {s[0]}: max {mx} rms {rms:.3f} states {fa[4:7]} vs {fb[4:7]}')
        print(f'parity {board}: {len(var)} B variant, worst max {worst[0]} rms {worst[1]:.4f} ({worst[2]})')
    return ok


def t30(L, R):
    e = [l * l + r * r for l, r in zip(L, R)]
    tot, edc, acc = sum(e), [], 0.0
    if not tot:
        return None
    for v in reversed(e):
        acc += v
        edc.append(acc)
    edc = [10 * math.log10(v / tot) if v > 0 else -200 for v in reversed(edc)]
    try:
        i5 = next(i for i, v in enumerate(edc) if v <= -5)
        i35 = next(i for i, v in enumerate(edc) if v <= -35)
    except StopIteration:
        return float('inf')
    return 2 * (i35 - i5) / 44100.0


def corr(L, R):
    sl, sr, slr = sum(v * v for v in L), sum(v * v for v in R), sum(a * b for a, b in zip(L, R))
    return slr / math.sqrt(sl * sr) if sl and sr else 0.0


def audio(build):
    ok = True
    st, base, entry, fp = cores('playplus', build)
    a, b = Core(st, base, entry), Core(fp, base, entry)
    secs = 12
    print('preset            T30 stock / FP (s)   peak stock / FP   corr L/R stock / FP')
    for s in PRESETS:
        res = []
        for c in (a, b):
            c.init(*s[1:])
            L, R = [], []
            for k in range(int(secs * 44100 / N)):
                l, r = c.block(([16384] + [0] * (N - 1)) if k == 0 else [0] * N)
                L += l
                R += r
            res.append((t30(L, R), max(max(map(abs, L)), max(map(abs, R))), corr(L, R)))
        (ta, pa, ca), (tb, pb, cb) = res
        fin = lambda t: 'hold' if t == float('inf') else ('-' if t is None else f'{t:5.2f}')
        print(f'{s[0]:17s} {fin(ta):>6} / {fin(tb):<6}        {pa:6d} / {pb:<6d}     {ca:+.2f} / {cb:+.2f}')
        if s[2] < 32000 and ta and tb and ta != float('inf') and abs(tb - ta) > 0.1 * ta + 0.02:
            ok = False
            print('  FAIL: T30 moved more than 10 %')
    # stress: everything at the top, a full-scale square, then silence
    for name, c in (('stock', a), ('FreePlay', b)):
        c.init(0, 32767, 32767, 32767)
        wraps = clips = 0
        prev = (0, 0)
        for k in range(int(8 * 44100 / N)):
            x = [32767 if ((k * N + i) // 220) % 2 else -32768 for i in range(N)] if k < 4 * 44100 / N else [0] * N
            l, r = c.block(x)
            for p, q in zip(l, r):
                wraps += (abs(p - prev[0]) > 40000) + (abs(q - prev[1]) > 40000)
                clips += (abs(p) >= 32767) + (abs(q) >= 32767)
                prev = (p, q)
        fin = all(math.isfinite(v) for v in c.state())
        print(f'stress {name}: wraps {wraps}, clipped samples {clips}, engine finite {fin}')
        if c is b and (wraps or not fin):
            ok = False
    # a minute of silence after the stress: the states settle (no subnormal churn left)
    for k in range(int(60 * 44100 / N)):
        b.block([0] * N)
    sv = b.state()
    sub = [v for v in sv[4:7] if v != 0 and abs(v) < 1.1754944e-38]
    print(f'silence 60 s FreePlay: low-pass states {sv[4]:.3g} {sv[5]:.3g} {sv[6]:.3g}, subnormal {len(sub)}')
    return ok and not sub


def cost(build):
    rnd = random.Random(3)
    x = [rnd.randint(-16384, 16384) for _ in range(N)]
    for board in BOARDS:
        st, base, entry, fp = cores(board, build)
        n = []
        for img in (st, fp):
            c = Core(img, base, entry, count=True)
            c.init(*PRESETS[0][1:])
            for _ in range(8):
                c.block(x)
            n.append(c.icount(x))
        print(f'cost {board}: stock {n[0]} / FreePlay {n[1]} instructions a block ({100 * (n[1] - n[0]) / n[0]:+.1f} %)')
    return True


if __name__ == '__main__':
    build = sys.argv[1]
    parts = sys.argv[2].split(',') if len(sys.argv) > 2 else ['parity', 'audio', 'cost']
    res = [globals()[p](build) for p in parts]
    print('PASS' if all(res) else 'FAIL')
    sys.exit(0 if all(res) else 1)
