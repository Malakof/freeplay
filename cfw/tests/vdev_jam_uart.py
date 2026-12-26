#!/usr/bin/env python3
"""K66 only. Send the captured Echo stress sequence through the real UART driver.

The panel portion already uses the driver. call_fn does not schedule the UART
interrupt when the test advances audio manually. Drain between bounded bursts.
"""
import struct
from unicorn import UC_HOOK_MEM_WRITE
from vdev_midifx import K66, SCRATCH, STOCK_HANDLER
from vdev_scene_echo import Scene, main


def run(ppf, work):
    if not K66:
        raise ValueError('This test requires VPLAY_PROFILE=play-1.6.0-k66')
    scene = Scene(ppf, work)
    vp = scene.vp
    # A millisecond boundary can land inside a stock critical section.
    # Let the panel finish it before freezing foreground time for call_fn.
    # Never clear PRIMASK ourselves or force the UART to drain.
    panel_pc, waited = vp.pc(), 0
    for _ in range(10):
        if not vp.irq_masked():
            break
        scene.s.run_ms(1)
        waited += 1
    print(f"Panel boundary {panel_pc:#x}, waited {waited} ms for an unmasked context at {vp.pc():#x}")
    assert not vp.irq_masked() and not scene.sent, (hex(vp.pc()), scene.sent)
    scene.capture_only = True
    vp.w32(scene.mx + 8, 1536)
    for k in range(16):
        scene.pad(k)
        scene.msg(4, 60, 80, 0)
        scene.msg(5, 60)
        scene.tick(54)
        scene.pad(k, 1)
    for stop in (False, True):
        scene.pad(0)
        for n in range(36, 52):
            scene.msg(4, n, 90, 0)
            scene.msg(5, n)
        scene.tick(3)
        if stop:
            scene.msg(6, 123)
            scene.tick()
        scene.pad(0, 1)
        scene.tick(12)
    packets = scene.sent.copy()
    scene.check('full accelerated run', len(packets) == 277 and scene.balanced(), len(packets))
    scene.capture_only = False
    assert not vp.irq_masked()
    vp.service_irqs()
    tx = bytearray()
    expected = bytearray()
    uart4_data = 0x400ea007
    vp.mu.hook_add(UC_HOOK_MEM_WRITE, lambda mu, access, addr, size, val, ud: tx.append(val & 255),
                   begin=uart4_data, end=uart4_data)
    for i, (kind, key, value, ch, _) in enumerate(packets):
        vp.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, ch, 0, key, value))
        vp.call_fn(STOCK_HANDLER | 1, scene.dev, SCRATCH, max_insns=60000)
        assert not vp.stopped, vp.stopped
        expected.extend([({4: 0x90, 5: 0x80, 6: 0xb0}[kind] | ch), key, value])
        if i % 12 == 11 or i == len(packets) - 1:
            vp.service_irqs()
            assert not vp.stopped and tx == expected, (vp.stopped, i, tx[-9:], expected[-9:])
    scene.check('every Jack byte reaches UART4 in order', len(tx) == 831, len(tx))
    return scene.result()


if __name__ == '__main__':
    main(run)
