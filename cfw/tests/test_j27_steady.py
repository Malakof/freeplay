#!/usr/bin/env python3
"""Replay 480,910 Drift blocks after a single attack, with no phase or counter writes.

python3 cfw/tests/test_j27_steady.py cfw/build/post19/c18-p1
Pass a profile as the second argument to run just that board.
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from test_j23_lfo import AMOUNT, FILTER, K66, LFO, MASK, PLUS, RT, SIZE, UNI, Probe
from test_j27_matrix import LOCAL, drift

PROFILES = (PLUS, RT, K66)
# Drift, rate index 79. Pin the reference step independently of the linked value.
STEP = 201650432
BLOCKS = 480910


def run(root, profile):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    symbols = folder / {PLUS: 'link.map', RT: 'link_rt1062.map', K66: 'link_k66.map'}[profile]
    for path in (image, symbols):
        print(profile, path.name, sha256(path.read_bytes()).hexdigest())

    p = Probe(root, profile)
    e, b = p.e, p.b
    ram, ms = b.sym('cfw_ram'), b.sym('fw_millis')
    p.call('cfw_ram_check')
    e.w8(ram + 51, 1)
    # Use the linked page lookup and sample target getter for the entire replay.
    page = 0x20024000
    e.w32(ram + 128, page)
    e.w32(page, 0x50414732)
    del e.stubs[p.sym['cfw_pages_slot'] & ~1]
    slot = p.call('cfw_pages_slot', 1, 0)
    assert slot == page + 272
    e.w32(slot, p.mod)

    fixture = bytearray(p.load())
    fixture[LFO + 8:LFO + 16] = bytes([6, 0, 79, 5, 100, 0]) + UNI
    fixture[AMOUNT + 14 * 9 + FILTER] = 50  # LFO 2, track 2
    fixture[580:588] = bytes([254, 147, 229, 0, 0, 2, 0, 0])
    assert p.load(bytes(fixture)) == fixture
    assert e.r32(p.mod + 2512 + 4) == STEP
    local = p.call('cfw_jam_state') + 4136 + 8 * 2 * 4 * 4
    assert local == p.mod + 9576 and LOCAL.size == 84
    row = local + LOCAL.size

    inst = e.alloc(1024)
    e.w32(p.save + SIZE + 4, inst)
    vt = b.sym('fw_inst_vt_sample')
    e.w32(inst, vt)
    targets = [e.call(e.r32(vt + 0x18), inst, i) for i in range(12)]
    assert targets == [inst + 4 + 16 * i for i in range(12)]
    for i, addr in enumerate(targets):
        base = 500 if i < 8 else 123
        e.write(addr, struct.pack('<6h4B', 0, base, 0, 0, 0, 1000, 2, 0, 0, 0))

    assert e.r8(row + 80) == e.r8(row + 81) == 0
    e.trace.clear()
    assert p.call('cfw_tgt_note', targets[8]) == 123
    assert e.r8(row + 81) == 2  # Start actually armed track 2
    origin = e.r32(ms) + 3
    fn, reader = p.sym['cfw_mod_block'], inst + b.INST_READER
    digest, tail = sha256(), []
    for n in range(BLOCKS + 1):  # update zero consumes the single attack
        elapsed = n * 128000 // 44100
        e.w32(ms, origin + elapsed)
        e.call(fn, reader, max_insns=0)
        r = LOCAL.unpack(e.mu.mem_read(row, LOCAL.size))
        phase, cycle, wave = r[1], r[9], r[17]
        cutoff = e.r16s(targets[1] + 2)
        assert not e.trace and r[24:] == (2, 0), (n, r[24:], e.trace)
        clock = elapsed * STEP
        expected = 1 + (clock >> 32)
        assert phase == clock & MASK and cycle == expected, (n, phase, cycle, clock)
        ref = drift(clock & MASK, (1 << 24) + (2 << 20) + expected)
        assert wave == ref and cutoff == 500 + ((ref >> 2) * 1000 >> 14), (n, wave, ref, cutoff)
        digest.update(struct.pack('<IIIhh', elapsed, phase, cycle, wave, cutoff))
        if n >= BLOCKS - 2:
            tail.append(cutoff)
        if n <= 3 or n % 75000 == 0 or n >= BLOCKS - 4:
            print(profile, n, elapsed, hex(phase), cycle, 'Filter', cutoff, 'Drift', wave, flush=True)
    assert tail == [614, 609, 612] and cycle == 65536
    print('PASS', profile, BLOCKS, 'continuous blocks, one Start, trace SHA-256', digest.hexdigest())


if __name__ == '__main__':
    args = sys.argv[2:]
    if not __debug__ or len(sys.argv) not in (2, 3) or args and args[0] not in PROFILES:
        raise SystemExit(__doc__ + '\nRun with assertions enabled.')
    for board in args or PROFILES:
        run(Path(sys.argv[1]), board)
