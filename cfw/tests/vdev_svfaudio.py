"""filter check on the virtual Play+: one sample track, the filter node forced each block (freq set / mode set at
their stock entries, damping, mod_save ftype), rendered output -> RMS and HF ratio (diff energy / energy).
usage: svftest.py image.ppf case[,case...]   case = off | lp:IDX[:Q] | hp:IDX[:Q] | bp:IDX | lp24:IDX ..."""
import os, sys, struct, math
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # this checkout
sys.path[:0]=[TOP+'/cfw/tests',TOP+'/cfw/vdev',TOP+'/cfw/tools']
OUT=os.environ.get('SVF_OUT','/tmp/vplay-svf'); os.environ.setdefault('VPLAY_DIR', OUT+'/vplay')
import vdev_audio as va
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs, link_symbol
ppf=sys.argv[1]; cases=sys.argv[2].split(',')
FREQ,MODE,POOL=0x60110eb0,0x60111254,0x20018c18+0x2540+4
work=os.environ['VPLAY_DIR']+'/audio'; os.makedirs(work,exist_ok=True)
wavdir=work+'/wavs'
if not all(os.path.exists(os.path.join(wavdir,n)) for n in WAVES): make_wavs(wavdir)
snap=os.path.join(work,os.path.basename(os.path.dirname(ppf))+'.boot.snap')
if not os.path.exists(snap):
    import stage
    files={f'/Samples/{n}':open(os.path.join(wavdir,n),'rb').read() for n in WAVES}
    stage.stage(ppf,None,snap,insns=BOOT_MS*100_000,seconds=3600,quiet=True,sd_files=files)
import flows, hle
FTOFF=int(os.environ.get('FTOFF','0'),0)
for case in cases:
    d=Device(ppf,snap); s,vp=d.s,d.vp; mu=vp.mu
    flows.load_samples(s,[0]); s.pad(0,0,hold_ms=40,after_ms=100)
    p=case.split(':'); kind=p[0]; idx=int(p[1]) if len(p)>1 else 0; q=float(p[2]) if len(p)>2 else 0.7
    mode={'off':0,'lp':1,'hp':2,'bp':2,'lp24':1,'hp24':2,'bp24':2}[kind]
    ft=(4 if kind.startswith('bp') else 0)|(0x10 if kind.endswith('24') else 0)
    msd=None
    if ft:
        msd=vp.call_fn(link_symbol(ppf,'cfw_mod_save_data'))
        assert msd, 'no mod_save'
    hle.enable_audio(vp)
    call=vp.call_fn
    def before(vp):
        node=struct.unpack('<I',mu.mem_read(POOL,4))[0]+0x148
        if msd: mu.mem_write(msd+FTOFF, bytes([ft]))
        call(FREQ,node,idx); call(MODE,node,mode)
        mu.mem_write(node+0x1c,struct.pack('<i',int(2**30/q)))
    blocks=va.capture(vp,before)
    s.tap(va.BTN_PLAY,hold_ms=40,after_ms=1500)
    x=[v for b in blocks for v in struct.unpack('<256h',b)][0::2]
    e=sum(v*v for v in x) or 1; dd=sum((x[i]-x[i-1])**2 for i in range(1,len(x)))
    tag=os.path.basename(os.path.dirname(ppf))
    va.write_wav(f'{OUT}/{tag}_{case.replace(":","_")}.wav',blocks)
    print(f'{tag} {case:12s} blocks {len(blocks)} rms {math.sqrt(e/len(x)):8.1f} hf {dd/e:.4f} peak {max(map(abs,x))}',flush=True)
