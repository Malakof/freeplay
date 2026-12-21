"""Stock-behaviour probe helpers for the virtual Play+ 1.3.0 (port step 0, RE_NOTES "Stock pads, Perform,
variations, synth / MIDI knobs"). Play+ addresses only.

  P(snap)          a Session on a booted snapshot (audio clock on by default), ctrl / app shortcuts
  frame(p)         the whole pad LED frame as sent to the chain: 176 (r, g, b), index = row * 20 + col
  show(p, title)   print it as an 8 x (16 | 4) grid (+ screenshot into $VPLAY_DIR/$SHOTS)
  anim(p)          the LEDs the firmware animates itself (bitmap + colour pointer + pattern)
  textlog(p)       list of (y, x, font, text) for every CMD_TEXT the firmware draws from now on
  trackinfo(p, t)  track t: length, trigs (1-based), the controller's page word
  Tracer(p).run(f) functions that ran during f() and not in an idle stretch before it

Snapshots: boot one with WAVs on the card the way cfw/tests/vdev_colors.py does."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(R, 'cfw', 'tests')]
W = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
SHOTS = os.environ.get('SHOTS', 'shots')
import unicorn
from unicorn.arm_const import *
from session import Session
import hle, flows

class P:
    def __init__(self, snap, audio=True):
        self.s=Session(snap, ppf=os.path.join(R, 'PlayPlus_v1.3.0.ppf')); self.vp=self.s.vp
        self.app=self.vp.profile['app']; self.ctrl=self.app+0x38
        if audio: hle.enable_audio(self.vp)
        self.leds={}
        def hook(mu,a,sz,ud):
            sp=mu.reg_read(UC_ARM_REG_SP)
            p=mu.reg_read(UC_ARM_REG_R2)
            self.leds[mu.reg_read(UC_ARM_REG_R1)]=(bytes(mu.mem_read(p,3)).hex() if p else None,
                mu.reg_read(UC_ARM_REG_R3), struct.unpack('<I',mu.mem_read(sp,4))[0])
        self.vp.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x600ac580, end=0x600ac580)
        self.n=0
    def grid(self, title, shot=True):
        out=[title]
        for r in range(8):
            row=[]
            for c in range(20):
                v=self.leds.get(r*20+c)
                if v is None: row.append('  ....  ')
                else:
                    col,a,b=v; row.append(f"{col or '------'}{'*' if a else ' '}{'b' if b else ' '}")
            out.append(f'r{r} '+' '.join(row[:16])+' | '+' '.join(row[16:]))
        extra=sorted(k for k in self.leds if k>=160)
        if extra: out.append('idx>=160: '+', '.join(f'{k}:{self.leds[k]}' for k in extra))
        print('\n'.join(out), flush=True)
        if shot:
            self.n+=1; self.s.shot(os.path.join(_shots(),f'{self.n:02d}_{title.split()[0]}.png'))
    def fresh(self, ms=300):
        self.leds.clear(); self.s.run_ms(ms)
    def r8(self,a): return self.vp.mu.mem_read(a,1)[0]

LEDOBJ=0x20004d80
def frame(p, n=176):
    mu=p.vp.mu; buf=struct.unpack('<I',mu.mem_read(LEDOBJ+8,4))[0]
    raw=bytes(mu.mem_read(buf, n*0x30))
    def ch(b,o): 
        v=0
        for i in range(1,9): v=(v<<1)|(b[o+i]==7)
        return v
    return [ (ch(raw[k*0x30:],0x10), ch(raw[k*0x30:],0), ch(raw[k*0x30:],0x20)) for k in range(n)]
def show(p, title, shot=True):
    f=frame(p)
    print(title)
    for r in range(8):
        cells=['%02x%02x%02x'%f[r*20+c] if any(f[r*20+c]) else '  ..  ' for c in range(20)]
        print(f'r{r} '+' '.join(cells[:16])+' | '+' '.join(cells[16:]))
    ex=[(k,'%02x%02x%02x'%f[k]) for k in range(160,len(f)) if any(f[k])]
    if ex: print('  idx>=160:',ex)
    if shot:
        p.n+=1; p.s.shot(os.path.join(_shots(),f'{p.n:02d}_{title.split()[0]}.png'))
    print(flush=True)
    return f

import bisect, csv
_F=None
def fnmap():
    global _F
    if _F is None:
        rows=[l.split('\t') for l in open(os.path.join(R, 'rebuild', 'export', 'functions.tsv')).read().splitlines()[1:]]
        _F=sorted((int(r[0],16),r[5]) for r in rows)
    return _F
class Tracer:
    def __init__(self,p):
        self.p=p; self.on=False; self.hits={}
        F=fnmap(); self.keys=[a for a,_ in F]
        def bh(mu,a,sz,u):
            if self.on:
                self.hits[a]=self.hits.get(a,0)+1
        p.vp.mu.hook_add(unicorn.UC_HOOK_BLOCK, bh)
    def funcs(self):
        F=fnmap(); out={}
        for a,n in self.hits.items():
            i=bisect.bisect_right(self.keys,a)-1
            if i>=0: out[F[i][0]]=out.get(F[i][0],0)+n
        return out
    def run(self, fn, ms_base=400):
        self.hits={}; self.on=True; self.p.s.run_ms(ms_base); self.on=False; base=self.funcs()
        self.hits={}; self.on=True; fn(); self.on=False; act=self.funcs()
        return sorted(a for a in act if a not in base)

def anim(p):
    mu=p.vp.mu; out=[]
    for w in range(6):
        v=struct.unpack('<I',mu.mem_read(LEDOBJ+0xa8c+4*w,4))[0]
        for b in range(32):
            if v>>b&1:
                k=w*32+b; cp=struct.unpack('<I',mu.mem_read(LEDOBJ+0x58c+4*k,4))[0]
                an=struct.unpack('<I',mu.mem_read(LEDOBJ+0x80c+4*k,4))[0]
                out.append((k, bytes(mu.mem_read(cp,3)).hex() if cp else None, hex(an)))
    return out
def trackinfo(p, t):
    vp=p.vp; sel=p.ctrl+0x2c
    def vfn(o,off): return vp.r32(vp.r32(o)+off)
    pv=vp.r32(sel+0x5c); trk=vp.call_fn(vfn(pv,0),pv,t)
    ln=vp.call_fn(vfn(trk,4),trk)
    on=[]
    for i in range(min(ln,64)):
        st=vp.call_fn(vfn(trk,0),trk,i)
        if vp.call_fn(vfn(st,0xc),st)&0xff: on.append(i+1)
    return dict(len=ln, page=vp.r32(p.ctrl+0x2410+4*t), trigs=on)

def textlog(p):
    eve=p.vp.eve; log=[]; orig=eve.text
    def t(x,y,font,opts,text):
        log.append((y,x,font,text)); return orig(x,y,font,opts,text)
    eve.text=t
    return log


def _shots():
    d = os.path.join(W, SHOTS)
    os.makedirs(d, exist_ok=True)
    return d
