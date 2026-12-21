#!/usr/bin/env python3
"""The sample pool screen's audition (stream.c / streamk.c cfw_st_preview) on the virtual Play+ / Play RT / K66.

Loads break120.wav (2 s mono: in the pool whole) and longpad.wav (20 s mono, 256 KB or more as 16-bit data on every
board: it streams, the pool holds its start; a 2 s stereo file would not on the Play, whose samples are mono) into two
folders, opens Samples > View Sample Pool and clicks each sample (the encoder click in a folder's list auditions it):
  * the pool sample goes to stock's pool preview with its slot,
  * the streamed one to stock's file preview with its workspace copy (the pool has only its first 0.74 s).

usage: vdev_preview.py <patched.ppf>   (exit status 0 = all pass)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402
import boards  # noqa: E402

BTN_CLICK, BTN_BACK = 6, 7


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'preview')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(ppf) + '.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    import flows
    import unicorn.arm_const as A
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(300)
    B = boards.of(vp)
    calls = []

    def text_at(a):
        return bytes(vp.mu.mem_read(a, 80)).split(bytes(1))[0].decode('latin1')
    vp.hook_addr(B.code('fw_preview_file'), lambda *_: calls.append(('file', text_at(vp.mu.reg_read(A.UC_ARM_REG_R1)))))
    vp.hook_addr(B.code('fw_preview_pool'), lambda *_: calls.append(('pool', vp.mu.reg_read(A.UC_ARM_REG_R1))))
    flows.load_samples(s, [0, 2], settle_ms=15000)   # break120.wav (folder 1), longpad.wav (folder 2: its workspace copy)
    s.run_ms(3000)
    flows.open_menu(s)
    flows.enter_item(s, flows.MENU_SAMPLES)
    flows.enter_item(s, 0, after_ms=800)             # View Sample Pool: the folders
    s.turn(-8, after_ms=300)
    got = []
    for k in range(2):                               # each folder: into its list, click its sample, back
        calls.clear()
        s.tap(BTN_CLICK, after_ms=600)
        s.tap(BTN_CLICK, after_ms=800)
        got.append(list(calls))
        s.tap(BTN_BACK, after_ms=500)
        s.turn(1, after_ms=300)
    check('a pool sample (break120): stock\'s pool preview, its slot', got[0] == [('pool', 0)], str(got[0]))
    check('a streamed sample (longpad): stock\'s file preview, its workspace copy',
          len(got[1]) == 1 and got[1][0][0] == 'file' and got[1][0][1].startswith('workspace/samples/')
          and got[1][0][1].endswith('longpad.wav'), str(got[1]))
    flows.close_menu(s)
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
