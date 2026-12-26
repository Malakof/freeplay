#!/usr/bin/env python3
"""Play+ only. Explore actual synth patch setters and one-level Undo on a fresh blank boot."""

import hashlib
import struct
from vdev_jam import main, device, link_symbol
from vdev_synthrand import Synth, SYNTHMGR, NONE
import flows


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    syn = Synth(d, 0)
    ctx = SYNTHMGR - 0x270C + 0x4460
    assert v.r32(ctx + 0x18) == SYNTHMGR - 0x270C and v.r32(ctx + 0x40) == 0

    def invoke(name, *args):
        return v.call_fn(link_symbol(ppf, name), *args)

    def get(i, mapped=False):
        return invoke('cfw_patch_get', syn.patch(), i, 4 if mapped else 0)

    def put(i, bits, mapped=False):
        invoke('cfw_patch_set', syn.patch(), i, 8 if mapped else 16, bits)

    def raw(n):
        return tuple(get(i) for i in range(n))

    def digest(words):
        return hashlib.sha256(struct.pack(f'<{len(words)}I', *words)).hexdigest()

    def bits(x):
        return struct.unpack('<I', struct.pack('<f', x))[0]

    params = syn.params()
    print('VAP', len(params), [q[0] for q in params[:20]], flush=True)
    cutoff = next(i for i, desc in enumerate(params) if 'Cutoff' in desc[0])
    print('Cutoff', cutoff, params[cutoff][0], flush=True)
    assert 'Cutoff' in params[cutoff][0]
    n = len(params)
    start = raw(n)
    syn.clear_modified()
    # Host bridge, one existing destination. No connection to a MIDI macro
    # table and no live clock. Read each signed triangle sample from ARM.
    readings = []
    for phase, expected in ((0, 0), (1 << 29, 16384), (1 << 30, 32767), (1 << 31, -1), (3 << 30, -32766), (0, 0)):
        wave = invoke('cfw_lfo_eval', 1, phase, 0)
        wave -= (1 << 32) if wave >> 31 else 0
        assert wave == expected, (phase, wave, expected)
        put(cutoff, bits(0.5 + 0.3 * wave / 32768), True)
        readings.append(get(cutoff))
    assert readings[0] == readings[-1] and len(set(readings)) >= 3
    put(cutoff, start[cutoff])
    assert raw(n) == start
    print('J30 VAP triangle raw readbacks', digest(readings), flush=True)
    put(cutoff, bits(0.23), True)
    own = get(cutoff)
    assert own != NONE and own != start[cutoff]
    flag = syn.modified()
    assert not flag
    if get(cutoff) == own:
        put(cutoff, start[cutoff])
    assert raw(n) == start
    put(cutoff, bits(0.23), True)
    put(cutoff, bits(0.86), True)
    other = get(cutoff)
    if get(cutoff) == own:
        put(cutoff, start[cutoff])
    assert own != other and get(cutoff) == other
    put(cutoff, start[cutoff])
    assert raw(n) == start
    print('J30 VAP cutoff readback, conditional return and external overwrite PASS', flag, flush=True)
    # A draw during modulation captures the live value in its Undo snapshot.
    put(cutoff, bits(0.23), True)
    preview = raw(n)
    assert preview[cutoff] == own
    invoke('cfw_rand_do', ctx)
    assert raw(n) != preview
    invoke('cfw_rand_undo', ctx)
    assert raw(n) == preview and preview != start
    put(cutoff, start[cutoff])
    assert raw(n) == start
    print('J30 Undo after Randomize restored the previewed cutoff', flush=True)
    ram = d.cfw_ram
    region = bytes(v.mu.mem_read(ram, 160))
    marker = struct.pack('<I', 0x524E4431)
    assert region.count(marker) == 1
    seed = ram + region.index(marker) + 4

    def replay(parent, key):
        assert raw(len(parent)) == parent
        syn.clear_modified()
        assert not syn.modified()
        v.w32(seed, key)
        invoke('cfw_rand_do', ctx)
        answer = raw(len(parent))
        assert answer != parent and syn.modified()
        invoke('cfw_rand_undo', ctx)
        assert raw(len(parent)) == parent
        print('J78 variant', key, len(answer), digest(answer), flush=True)
        return answer

    first = replay(start, 0x357AD938)
    second = replay(start, 0x426CAA15)
    assert first != second and replay(start, 0x357AD938) == first
    # A renamed folder alone would not demonstrate identity. Exercise a
    # same-object edit while all legacy identity fields are unchanged.
    v.w32(seed, 0x357AD938)
    invoke('cfw_rand_do', ctx)
    assert raw(n) == first
    put(cutoff, bits(0.17), True)
    changed = raw(n)
    assert changed != first and changed != start
    invoke('cfw_rand_undo', ctx)
    assert raw(n) == start
    print('J78 existing Undo also withdrew a subsequent same-object edit', flush=True)
    v.w32(seed, 0x357AD938)
    invoke('cfw_rand_do', ctx)
    assert raw(n) == first
    print('J78 VAP parent', digest(start), flush=True)
    flows.open_menu(s)
    for index in (4, 0, 0):
        flows.enter_item(s, index, after_ms=240)
    s.turn(2, after_ms=360)
    print('Model', d.texts()[-10:], flush=True)
    s.tap(flows.BTN_ENTER, after_ms=1100)
    params = syn.params()
    print('PERC', len(params), [(i, params[i][0]) for i in (0, 1, 9, 10, 49, 54)], flush=True)
    assert len(params) == 84 and params[49][0] == 'Kick Level' and params[54][0] == 'Tom Level'
    n = len(params)
    parent = raw(n)
    v.eve.cmd_log.clear()
    invoke('cfw_rand_undo', ctx)
    s.run_ms(200)
    print('Undo toast', d.texts()[-4:], flush=True)
    assert "Patch changed, can't undo" in d.texts()
    assert raw(n) == parent
    print('J78 changed patch refused PASS', digest(parent), flush=True)
    # Inspect the real metadata through PATCH_VT_METADATA (target.h).
    patch = syn.patch()
    meta = v.call_fn(v.r32(v.r32(patch) + 0x50), patch)
    sec = v.r32(meta + 0x50)
    assert v.r32(meta + 0x54) >= sec + 2 * 0x48
    for page, otherids, name in ((range(9), range(9, 18), 'Kick'), (range(9, 18), range(9), 'Tom')):
        title = bytes(v.mu.mem_read(v.r32(sec), v.r32(sec + 4))).decode('latin1')
        ids = [v.r32(i + 4) for i in range(v.r32(sec + 0x3c), v.r32(sec + 0x40), 8) if v.r32(i) == 1]
        print('Section', title, ids, flush=True)
        assert title.split()[0] == name and sorted(ids) == list(page)
        sec += 0x48
        i = next(i for i in page if not params[i][1] and not params[i][2] and params[i][3] != NONE)
        assert params[i][0] == ('Pitch' if name == 'Kick' else 'Body Attack')
        put(i, bits(0.27), True)
        changed = raw(n)
        assert changed[i] != parent[i] and all(changed[k] == parent[k] for k in otherids)
        put(i, parent[i])
        assert raw(n) == parent
        print('J50', name, 'parameter', i, params[i][0], 'return and neighbour PASS', flush=True)
    before = replay(parent, 0x357AD938)
    assert replay(parent, 0x357AD938) == before
    assert before[49] != parent[49] and before[54] != parent[54]
    print('PERC affected mixer IDs', [i for i in range(49, 59) if before[i] != parent[i]], flush=True)
    return True


if __name__ == '__main__':
    main(run)
