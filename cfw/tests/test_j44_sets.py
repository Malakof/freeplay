#!/usr/bin/env python3
"""Exercise the real settings reader and writer on in-memory files only.

Usage: python3 cfw/tests/test_j44_sets.py <J19 release root> <candidate root>
The separate virtual-device project test covers the actual factory folders.
"""
from pathlib import Path
import os
import re
import struct
import subprocess
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, PROJECT, WORKSPACE, NAME, LFO, SIZE, UNI, check_formats

SAVE_AS = 1
OP = 0x18
COPY = '/Projects/cfwMod.Copy'
EXTRA = slice(580, 588)


def jam_layout(profile):
    """Ask the target compiler for field offsets, without adding test APIs to the firmware."""
    fields = ('latch cycle_track line pulse_on pulse.state fill palette request cancel drop_latch '
              'reset_history loop_rows frozen hist[0].on hist[0].note hist[0].ch chord[0].held '
              'chord[0].n chord[0].sound chord[0].ch span gates accents').split()
    src = Path(__file__).resolve().parents[1]
    target = src / 'targets' / {PLUS: PLUS, RT: 'play-1.6.0/rt1062', K66: 'play-1.6.0/k66'}[profile]
    values = ','.join(f'__builtin_offsetof(struct jam, {key})' for key in fields)
    code = '#include "jam.h"\nunsigned offsets[] = {' + values + '};\n'
    cmd = [os.getenv('CC', 'clang'), '--target=arm-none-eabi',
           '-mcpu=' + ('cortex-m4' if profile == K66 else 'cortex-m7'), '-mthumb', '-fshort-enums',
           '-DCFW_RELEASE', '-I' + str(src / 'src'), '-I' + str(target), '-x', 'c', '-S', '-emit-llvm', '-', '-o', '-']
    ir = subprocess.check_output(cmd, input=code, text=True)
    offsets = re.findall(r'i32 (\d+)', next(line for line in ir.splitlines() if line.startswith('@offsets =')))
    assert len(offsets) == len(fields)
    return dict(zip(fields, map(int, offsets)))


class Sets(Probe):
    def __init__(self, root, profile):
        super().__init__(root, profile)
        self.jam_fields = jam_layout(profile)
        self.warnings = []
        self.ui_ready = True
        self.e.stub(self.sym['cfw_toast'], self.toast)

    def toast(self, cpu, msg, *_):
        self.warnings.append(cpu.cstr(msg))
        return self.ui_ready and len(self.warnings) > 1  # UI unavailable on first try

    def tick(self, ms=1600):
        self.clock += ms
        self.e.w32(self.b.sym('fw_millis'), self.clock)
        self.call('cfw_mod_tick', self.app)

    def start(self, files, boot):
        self.playing = False
        self.warnings.clear()
        self.files = dict(files)
        self.e.write(self.mod, bytes(16384))
        self.e.w32(self.mod, 0x4d4f4432)
        self.clock = 1000 if boot else 31000
        self.switch('Probe')
        self.save = self.call('cfw_mod_save_data')

    def switch(self, name, op=0):
        self.e.w32(self.project + OP, op)
        self.e.write(self.project + self.b.PROJ_NAME, name.encode().ljust(32, b'\0'))
        self.tick(1)
        self.tick()

    def edit(self, value):
        self.e.w8(self.save + 4, value)
        self.call('cfw_mod_touch')
        self.tick()

    def live(self):
        return bytes(self.e.mu.mem_read(self.save, SIZE))


def exercise(p, reference):
    check_formats(reference, p)
    p.warnings.clear()
    defaults = reference.load()
    assert p.load() == defaults
    current = bytearray(defaults)
    current[4] = 37
    current[LFO + 6:LFO + 8] = UNI
    current[EXTRA] = bytes([254, 147, 229, 2, 1, 2, 4, 8])
    current = bytes(current)
    assert p.load(current) == current
    assert p.call('cfw_fixed_mask', p.save) == 2
    jam = p.call('cfw_jam_state')
    at = {key: jam + offset for key, offset in p.jam_fields.items()}
    messages = []

    def sent(cpu, channel, kind, pitch, velocity):
        messages.append((channel, kind, pitch, velocity))
        return 0

    p.e.stub(p.sym['cfw_jam_send'], sent)
    p.call('cfw_jam_audio', 900, 24000)  # consume reset from the preceding Open
    targets = ['request', 'latch', 'cycle_track', 'line', 'pulse_on']
    for key in targets:
        p.e.w32(at[key], 1)
    for key in ('pulse.state', 'fill', 'loop_rows', 'frozen', 'hist[0].on', 'chord[0].held', 'chord[0].n'):
        p.e.w8(at[key], 1)
    for key, value in [('hist[0].note', 55), ('hist[0].ch', 2), ('chord[0].sound', 73), ('chord[0].ch', 3)]:
        p.e.w8(at[key], value)
    preferences = {'palette': 2, 'span': 7, 'gates': 4, 'accents': 8}
    for key, value in preferences.items():
        p.e.w32(at[key], value)
    p.clock = 34000
    p.switch('Factory')
    assert p.live() == defaults and p.call('cfw_fixed_mask', p.save) == 0
    assert all(not p.e.r32(at[key]) for key in targets), 'session transform leaked into factory set'
    assert all(not p.e.r8(at[key]) for key in ('pulse.state', 'fill', 'loop_rows'))
    assert all(p.e.r8(at[key]) for key in ('cancel', 'drop_latch', 'reset_history'))
    assert all(p.e.r32(at[key]) == value for key, value in preferences.items())
    assert not messages, 'main loop sent a release directly'
    for block in (1000, 1128):
        p.call('cfw_jam_audio', block, 24000)
    assert sorted(messages) == [(2, 5, 55, 0), (3, 5, 72, 0)], messages
    assert all(not p.e.r8(at[key]) for key in ('frozen', 'hist[0].on', 'chord[0].n', 'reset_history', 'cancel'))
    print('PASS frozen Loop and Step ARP released once on the next audio block')
    assert p.files[PROJECT] == current
    assert p.files['/Projects/cfwMod.Factory'] == defaults
    p.switch('Probe')
    assert p.live() == current and not p.warnings
    print('PASS 11 project formats, 10 workspace formats, factory after Jam, saved Fixed and TRG options, global palette')
    for partial in (b'\xfe\x93\x00', b'\x00\x93\xe5'):
        raw = bytearray(current)
        raw[580:583] = partial
        assert p.load(bytes(raw)) == raw and not p.call('cfw_fixed_mask', p.save)
        p.call('cfw_lfo_trigger', 0, 1)
        assert p.live()[EXTRA] == bytes([254, 147, 229, 0, 1, 0, 0, 0])
    # Later Jam files need not play on J19. A known prefix can have a tail
    # because normal saves update in place. Never truncate this tail.
    assert p.load(current + b'extension') == current and p.files[PROJECT] == current + b'extension'
    print('PASS missing marker, first TRG assignment, unknown tail preserved')
    invalid_depth = bytearray(current)
    invalid_depth[LFO + 4] = 101
    invalid = [b'NEW!' + current[4:], current[:-1], bytes(invalid_depth),
               struct.pack('<I', 0x4d4f4635) + bytes(491), b'', b'X']
    for data in invalid:
        for restart in (False, True):
            files = {PROJECT: data}
            if restart:
                files[WORKSPACE] = NAME + current
            p.start(files, restart)
            assert p.live() == (current if restart else defaults)
            assert p.files[PROJECT] == data, 'replaced on boot'
            p.edit(71)
            p.edit(72)
            assert p.files[PROJECT] == data, 'replaced on edit'
            assert p.warnings == ['Settings unsaved'] * 2, p.warnings
            p.switch('Probe', SAVE_AS)
            assert p.files[PROJECT] == data, 'replaced by same name'
            # A different name is not consent to discard unsupported metadata.
            p.files['/Projects/cfwMod.Foreign'] = data
            p.switch('Foreign', SAVE_AS)
            p.edit(72)
            assert p.files['/Projects/cfwMod.Foreign'] == data and p.live()[4] == 72
            assert p.warnings == ['Settings unsaved'] * 4
            p.switch('Copy', SAVE_AS)
            assert p.files[PROJECT] == data and p.files[COPY][4] == 72
            p.edit(31)
            assert p.files[COPY][4] == 31
            p.switch('Clean')
            p.edit(27)
            assert p.files['/Projects/cfwMod.Clean'][4] == 27 and p.files[PROJECT] == data
    p.ui_ready = False
    p.start({PROJECT: invalid[0]}, False)
    for _ in range(260):
        p.tick(1)
    assert len(p.warnings) == 254 and p.files[PROJECT] == invalid[0]
    print('PASS unreadable or unknown project, valid workspace restart, two edits, same-name save and Save As')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        print(board)
        exercise(Sets(Path(sys.argv[2]), board), Probe(Path(sys.argv[1]), board))
