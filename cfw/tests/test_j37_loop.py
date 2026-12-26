#!/usr/bin/env python3
"""Exercise the actual linked and stock resident reader with synthetic PCM.

No device, file system or SD boot. Audio block allocation, the volume LUT,
physical transmit/release, and the engine pointers are in-memory fixtures.
"""
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, A, SIZE


def engine(root, profile):
    from test_j32_cuts import Slicer, SHIFT
    d = Slicer(root, profile)
    b, e = d.b, d.e
    e.w8(d.save + 532, 0)
    # Junk in former keyboard and chance fields is ignored until explicitly armed.
    e.write(d.save + 1324, b'legacy!!')
    original, grid = d.image()
    e.w8(d.fw['cfw_ram'] + SHIFT, 1)
    def tap(key, track=0):
        for v in (b.IN_PRESS, b.IN_RELEASE):
            assert e.call(d.cfw['cfw_slicer_engine'], d.app, track, b.IN_KEY, key, v)
    tap(b.BTN_TOP)
    tap(b.BTN_BOT)
    saved, steps = d.image()
    assert steps == grid and saved[:1328] == original[:1328] and saved[1332:] == original[1332:]
    assert saved[1328:1332] == bytes([0xd7, 0x37, 1, 254])
    assert d.toasts[-1] == 'Loop: short forward'
    tap(b.BTN_BOT)
    assert d.toasts[-1] == 'Loop Off'
    tap(b.BTN_BOT)
    assert d.image() == (saved, grid)
    assert e.call(d.cfw['cfw_slicer_engine'], d.app, 0, b.IN_ENC, 0, 1)
    assert e.r8(d.save + 532) == 2 and not e.r8(d.save + 1330)
    assert d.image()[1] == grid
    print(profile, 'engine on, off, restored and disabled by Slice, grid intact', flush=True)
    return saved[1328:1332]


def check(root, profile):
    p = Probe(root, profile)
    b, e = p.b, p.e
    plus = profile == PLUS
    data = bytearray(p.load())
    data[1328:1332] = engine(root, profile)
    assert p.load(data) == data
    p.playing = True
    p.call('cfw_mod_tick', p.app)
    p.call('cfw_ram_check')
    ram = b.sym('cfw_ram')
    e.w8(ram + 51, 1)
    st, voices, pool, pcm, inst, block = (e.alloc(n) for n in (256, 1024, 1024, 32768, 2048, 0x208))
    e.w32(st, 0x5354524d)
    e.w32(st + 64, voices)
    e.w32(ram + 160, st)
    e.w32(p.save + SIZE, inst)
    rd = inst + b.INST_READER
    e.w32(voices, rd)
    e.w32(voices + 4, pcm)
    e.w32(voices + 8, 0xffffffff)
    e.w32(pool + b.POOL_DATA, pcm)
    e.w32(pool + b.POOL_CAP, 16384)
    e.stub(p.sym['cfw_app_pool'], lambda *_: pool)
    e.write(pcm, struct.pack('<8192h', *([18000] * 4096 + [-18000] * 4096)))
    e.write(pcm + 16384, struct.pack('<8192h', *([-14000] * 4096 + [14000] * 4096)))
    table = {PLUS: 0x20037EAC, RT: 0x2002793C, K66: 0x20001C28}[profile]
    if plus:
        e.mu.mem_map(0x20037000, 4096)
    lut = e.alloc(20002)
    e.write(lut, struct.pack('<10001H', *(8192 * i // 7600 for i in range(10001))))
    e.w32(table, lut)

    def allocate(cpu, channels, *_):
        cpu.write(block, bytes(0x208))
        cpu.w32(block + 4, channels)
        return block

    e.stub(b.sym('fw_audio_alloc'), allocate)
    e.stub(b.sym('fw_audio_transmit'), lambda *_: 0)
    e.stub(b.sym('fw_audio_release'), lambda *_: 0)
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)

    def start(a, z, speed):
        e.write(rd, bytes(128))
        e.w8(rd+b.RD_ACTIVE, 1)
        for k, x in [(b.RD_DATA, pcm), (b.RD_START-8, 1), (b.RD_START-4, 8192),
                     (b.RD_START, a), (b.RD_END, z), (b.RD_BLOCK0, a >> 7), (b.RD_BLOCK1, z >> 7),
                     (b.RD_ATTACK_END, (a>>7)+1), (b.RD_DECAY_START, (z>>7)-1), (b.RD_POS, a),
                     (0x54 if plus else 0x50, 7600), (0x6c if plus else 0x64, 0xffff)]:
            e.w32(rd+k, x)
        e.write(rd+b.RD_STEP, struct.pack('<f', speed))

    def render():
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis'))+3)
        p.call('cfw_st_update', rd)
        return (e.r32(rd+b.RD_POS), e.r32(rd+b.RD_GAIN), e.r16s(rd+b.RD_LEVEL),
                *struct.unpack('<128h', e.mu.mem_read(block+8, 256)))

    for a,z,speed in [(0, 8192, 1), (73, 7941, 48000/44100), (111, 7111, 2), (112, 7112, .5)]:
        start(a,z,speed)
        rows = []
        seams = []
        for _ in range(500):
            row = render()
            if rows and rows[-1][0] > row[0]:
                seams.append((rows[-1][-1], row[3]))
            rows.append(row)
            if not e.r8(rd + b.RD_ACTIVE) or len(seams) == 3:
                break
        print(profile, a, z, speed, len(rows), seams, flush=True)
        assert len(seams) == 3 and not any(x or y for x,y in seams), [r[:4] for r in rows[-8:]]
        assert any(row[3] > 1000 for row in rows) and any(row[3] < -1000 for row in rows)

    # Exercise a sustained voice with Release and both Play+ PCM planes.
    e.w8(p.save+4, 100)
    e.w8(p.save+12, 35)
    start(39, 8067, .91)
    if plus:
        e.w32(rd+b.RD_START-8, 2)
        e.w32(rd+b.RD_DATA+4, pcm+16384)
    last = right = None
    joined = False
    for _ in range(90):
        row = render()
        ch2 = struct.unpack('<128h', e.mu.mem_read(block+0x108, 256))
        if last and row[0] < last[0]:
            assert last[-1] == row[3] == 0
            assert not plus or right[-1] == ch2[0] == 0
            joined = True
            break
        if plus and row[3] > 1000:
            assert ch2[0] < 0
        last, right = row, ch2
    assert joined
    e.w8(p.save+4, 0)
    e.w8(p.save+12, 0)

    # Compare optional settings to the old one-shot result, through the
    # same block path, including malformed and historical extension bytes.
    def once():
        start(0, 8192, 1)
        result = []
        while e.r8(rd + b.RD_ACTIVE):
            result.append(render())
            assert len(result) <= 66
        return result

    enabled = bytes(e.mu.mem_read(p.save + 1324, 8))
    e.write(p.save + 1324, bytes(8))
    old = once()
    for payload in (b'legacy!!', enabled[:-1]+bytes([1]), enabled[:6]+bytes([2,253])):
        e.write(p.save + 1324, payload)
        assert once() == old
    e.write(p.save + 1324, enabled)
    for offset in (45, 46):  # audition and pool busy
        e.w8(ram + offset, 1)
        assert once() == old
        e.w8(ram + offset, 0)
    e.w8(p.save + 532, 2)
    assert once() == old
    e.w8(p.save + 532, 0)
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 0)
    assert once() == old
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)

    # A shortened window, reverse scan, out-of-range pitch, non-resident
    # size, invalid end, inactive reader or loud level all veto a rewind.
    for field, value in [(b.RD_REVERSE, 1), (b.RD_START, 8000), (b.RD_STEP, 0x40400000),
                         (b.RD_START-4, 131072), (b.RD_END, 8193), (b.RD_LEVEL, 700),
                         (b.RD_ACTIVE, 0)]:
        start(0, 8192, 1)
        e.w32(rd+b.RD_POS, 8100)
        if field in (b.RD_REVERSE, b.RD_ACTIVE):
            e.w8(rd+field, value)
        else:
            e.w32(rd+field, value)
        p.call('cfw_mod_wrap', rd)
        assert e.r32(rd+b.RD_POS) == 8100, (field, value)
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 0)
    p.playing = False
    p.call('cfw_mod_tick', p.app)
    e.w32(p.save + SIZE, inst)
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)
    assert once() == old
    print(profile, 'PASS default, old settings, neighbours, preview, offline, speed, limits, Stop', flush=True)


if __name__ == '__main__':
    for profile in sys.argv[2:] or (PLUS, RT, K66):
        check(Path(sys.argv[1]), profile)
