"""Smoothness figures per UI state on the virtual Play+ (stock or FreePlay): main-loop passes, display frames, EVE
SPI bytes, chip-select transactions and the main-thread hot spots per simulated second, and the gaps between frames.
usage: passrate.py <ppf> <snap> [link.map]   (VPLAY_PROFILE=playplus-1.3.0, VPLAY_DIR as the suites; PROF_OUT: a JSON
copy). The snapshot: a short boot with break120.wav on the card, as vdev_pages.py stages it (a snapshot minutes old
has the screensaver up). Play+ only (fw_app_update's address; the stock EVE helpers' addresses)."""
import bisect, collections, json, os, sys
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [os.path.join(HERE, 'vdev'), os.path.join(HERE, 'tests')]
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from unicorn import UC_HOOK_BLOCK
import boot
from session import Session

ppf, snap = sys.argv[1], sys.argv[2]
lmap = sys.argv[3] if len(sys.argv) > 3 else None
APP_UPDATE = 0x600c84f4  # fw_app_update (Play+): once per main-loop pass
CS_LOW = 0x600a9534  # the EVE chip-select low helper: one per SPI transaction
DELAY = 0x600b1530  # FUN_600b1530(n): n * 0x210 empty iterations

F = [l.split('\t') for l in open(os.path.join(HERE, '..', 'rebuild', 'export', 'functions.tsv')).read().splitlines()[1:]]
syms = [(int(p[0], 16), p[5]) for p in F]
if lmap:
    for l in open(lmap):
        q = l.split()
        if len(q) == 2 and q[0].startswith('0x'):
            syms.append((int(q[0], 16) & ~1, 'cfw:' + q[1]))
syms.sort()
keys = [a for a, _ in syms]
def name(a):
    i = bisect.bisect_right(keys, a) - 1
    return syms[i][1] if i >= 0 else hex(a)

s = Session(snap, ppf=ppf)
vp = s.vp
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
st = dict(on=False, cs=0, delay=0, passes=0, main=0, isr=0, swaps=0, spi=0, fn=collections.Counter())
ninsn = {}
def blk(mu, addr, size, _):
    if not st['on']:
        return
    n = ninsn.get(addr)
    if n is None:
        n = sum(1 for _ in md.disasm(bytes(mu.mem_read(addr, size)), addr)) or 1
        ninsn[addr] = n
    if vp.ipsr:
        st['isr'] += n
    else:
        st['main'] += n
        st['fn'][name(addr)] += n
    if addr == APP_UPDATE:
        st['passes'] += 1
    elif addr == CS_LOW:
        st['cs'] += 1
    elif DELAY <= addr < DELAY + 0x1c:
        st['delay'] += n
vp.mu.hook_add(UC_HOOK_BLOCK, blk)
e = vp.eve
osw, ospi = e.swap, e.spi
def swap():
    if st['on']:
        st['swaps'] += 1
        st['tsw'].append(vp.ms)
    return osw()
def spi(bus, word, tcr):
    if st['on'] and e.tx is not None:
        st['spi'] += 1
    return ospi(bus, word, tcr)
e.swap, e.spi = swap, spi

def measure(label, ms=1000):
    for k in ('passes', 'main', 'isr', 'swaps', 'spi', 'cs', 'delay'):
        st[k] = 0
    st['fn'] = collections.Counter()
    st['tsw'] = []
    st['on'] = True
    s.run_ms(ms)
    st['on'] = False
    f = 1000.0 / ms
    top = ', '.join(f'{n} {c * 100 // max(st["main"], 1)}%' for n, c in st['fn'].most_common(8))
    r = dict(passes=int(st['passes'] * f), frames=int(st['swaps'] * f), eve_kB=round(st['spi'] * f / 1024, 1),
             main_M=round(st['main'] * f / 1e6, 2), cs=int(st['cs'] * f), delay_M=round(st['delay'] * f / 1e6, 2), isr_M=round(st['isr'] * f / 1e6, 2))
    iv = [b - a for a, b in zip(st['tsw'], st['tsw'][1:])]
    if iv:
        iv.sort()
        r['gap'] = dict(min=iv[0], med=iv[len(iv) // 2], max=iv[-1], lt12=sum(1 for g in iv if g < 12), gt50=sum(1 for g in iv if g > 50))
    print(f'{label:34s} {r}\n    {top}', flush=True)
    return r

inp = vp.inputs
res = {}
import flows, hle
s.run_ms(200)
s.tap(7, hold_ms=60, after_ms=600)  # (a snapshot minutes old: the screensaver is up, the first key only wakes it; harmless on a fresh one)
flows.load_samples(s, [0])
_pool = vp.r32(vp.r32(vp.profile['app'] + 0x4430) + 0x418)
print('pool entry 0 frames', vp.r32(vp.r32(_pool + 4) + 0xc), flush=True)                       # break120.wav -> pool slot 0
for c in range(0, 16, 2):
    s.pad(0, c, hold_ms=40, after_ms=60)
hle.enable_audio(vp)
s.run_ms(400)
res['stopped (pattern, trigs set)'] = measure('stopped (pattern, trigs set)')
inp.button(8, 0); s.run_ms(60); inp.button(8, 1); s.run_ms(400)
res['playing'] = measure('playing')
inp.touch(11, 0); s.run_ms(100); inp.knob(11, 1); s.run_ms(100); inp.touch(11, 1); s.run_ms(400)
res['playing, Filter knob page'] = measure('playing, Filter knob page')
inp.knob(11, 1); s.run_ms(50); inp.knob(11, -1); s.run_ms(50)
res['playing, knob turning'] = measure('playing, knob turning (2 turns in)')
inp.button(7, 0); s.run_ms(60); inp.button(7, 1); s.run_ms(500)
res['playing, after Back'] = measure('playing, after Back (FP: home)')
inp.button(6, 0); s.run_ms(60); inp.button(6, 1); s.run_ms(500)
res['playing, menu open'] = measure('playing, menu open')
inp.encoder(1); s.run_ms(100)
res['playing, menu scrolled'] = measure('playing, menu scrolled')
inp.button(7, 0); s.run_ms(60); inp.button(7, 1); s.run_ms(400)
inp.button(8, 0); s.run_ms(60); inp.button(8, 1); s.run_ms(400)
res['stopped, after menu'] = measure('stopped, after menu')
if os.environ.get('PROF_OUT'):
    json.dump(res, open(os.environ['PROF_OUT'], 'w'), indent=1)
