"""Safe start (canvas 50, screen.c; K66: guard.c): with the appended records missing (VPLAY_DROP_APPENDED=1, as if
the updater had not written them) the Play boots as stock and says "FreePlay extras off: reinstall" once (during the
boot snapshot: the toast object still holds the text afterwards). On the Play+ / RT the in-image code checks the
block (cfw_ext_ok, cfw_view.ext 3 = missing and said); on the K66 the guard stubs do (cookie word 0x1fff90fc).

usage: vdev_safestart.py <patched.ppf>   (exit status 0 = all pass)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
os.environ['VPLAY_DROP_APPENDED'] = '1'
from vdev_slice import Device, boot_snapshot  # noqa: E402
import boards  # noqa: E402


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'safestart')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    snap = os.path.join(work, os.path.basename(ppf) + '.noext.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(500)
    ui = vp.r32(d.listener + 8)
    toast = ui + boards.of(vp).UI_TOAST
    blob = bytes(vp.mu.mem_read(toast, 0x200))
    ptrs = [int.from_bytes(blob[i:i + 4], 'little') for i in range(0, 0x200, 4)]
    k66 = vp.profile['name'].endswith('k66')
    ram, flash = ((0x1fff0000, 0x20030000), (0x400, 0x100000)) if k66 else ((0x20000000, 0x20080000), (0x60000000, 0x60800000))
    said = b'extras off' in blob or any((ram[0] <= p_ < ram[1] or flash[0] <= p_ < flash[1]) and
                                        b'extras off' in bytes(vp.mu.mem_read(p_, 32)) for p_ in ptrs)
    vp.eve.cmd_log.clear()
    s.run_ms(6000)
    n2 = sum('extras off' in t for t in d.texts())
    if k66:
        # guard.c cookie, XORed with the block's sum word: SAID = missing, and the notice given
        ext = vp.r32(0x1fff90fc) ^ vp.r32(boards.of(vp).sym('cfw_guard_block') + 8)
        once = ext == 0x42414423
    else:
        ext = vp.mu.mem_read(vp.profile['cfw_ram'] + 0x08 + 0x2b, 1)[0]   # cfw_view.ext: 3 = missing, said
        once = ext == 3
    ok = [said, n2 == 0 and once]
    print(f"{'PASS' if ok[0] else 'FAIL'} the notice was given (the toast holds it)")
    print(f"{'PASS' if ok[1] else 'FAIL'} once (later draws {n2}, ext {ext})")
    print(f'{sum(ok)}/{len(ok)} passed')
    return 0 if all(ok) else 1


if __name__ == '__main__':
    sys.exit(main())
