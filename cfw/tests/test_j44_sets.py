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
LOAD_WORKSPACE = 2
OP = 0x18
COPY = '/Projects/cfwMod.Copy'
EXTRA = slice(580, 588)


def jam_layout(profile):
    """Ask the target compiler for field offsets, without adding test APIs to the firmware."""
    fields = ('chain energy live_cc reply usb_grid usb_route usb_abort key_reply key_phase key_abort key_ch key_note trg_half wander melody latch cycle_track line pulse_on auto_ref auto_len auto_warn pulse.state fill palette request cancel drop_latch '
              'reset_history loop_rows frozen dest hist[0].on hist[0].note hist[0].ch chord[0].held '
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
        self.shown = []
        self.ui_ready = True
        self.e.stub(self.sym['cfw_toast'], self.toast)

    def toast(self, cpu, msg, *_):
        self.warnings.append(cpu.cstr(msg))
        if not self.ui_ready or len(self.warnings) == 1:  # UI unavailable on first try
            return False
        self.shown.append(self.warnings[-1])
        return True

    def tick(self, ms=1600):
        self.clock += ms
        self.e.w32(self.b.sym('fw_millis'), self.clock)
        self.call('cfw_mod_tick', self.app)

    def start(self, files, boot, op=0, name='Probe'):
        self.playing = False
        self.warnings.clear()
        self.shown.clear()
        self.files = dict(files)
        self.e.write(self.mod, bytes(16384))
        self.e.w32(self.mod, 0x4d4f4432)
        self.clock = 1000 if boot else 31000
        self.switch(name, op)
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
    targets = ['request', 'latch', 'cycle_track', 'line', 'pulse_on', 'auto_ref', 'trg_half', 'wander',
               'key_reply', 'usb_grid', 'chain', 'energy', 'live_cc', 'reply']
    for key in targets:
        p.e.w32(at[key], 1)
    for key in ('pulse.state', 'fill', 'auto_len', 'auto_warn', 'loop_rows', 'frozen', 'hist[0].on', 'chord[0].held', 'chord[0].n'):
        p.e.w8(at[key], 1)
    for key, value in [('hist[0].note', 55), ('hist[0].ch', 2), ('chord[0].sound', 73), ('chord[0].ch', 3)]:
        p.e.w8(at[key], value)
    preferences = {'palette': 2, 'span': 7, 'gates': 4, 'accents': 8}
    for key, value in preferences.items():
        p.e.w32(at[key], value)
    p.e.write(at['dest'], bytes(range(1, 9)))
    p.clock = 34000
    p.switch('Factory')
    assert p.live() == defaults and p.call('cfw_fixed_mask', p.save) == 0
    assert all(not p.e.r32(at[key]) for key in targets), 'session transform leaked into factory set'
    assert all(not p.e.r8(at[key]) for key in ('pulse.state', 'fill', 'auto_len', 'auto_warn', 'loop_rows'))
    assert all(p.e.r8(at[key]) for key in ('cancel', 'drop_latch', 'reset_history'))
    assert all(p.e.r32(at[key]) == value for key, value in preferences.items())
    assert not any(p.e.mu.mem_read(at['dest'], 8)), 'MIDI destination leaked into new display'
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
    invalid = [b'NEW!' + current[4:], current[:-1], current[:SIZE // 2], bytes(invalid_depth),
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



class FileFaults(Sets):
    """Fail one requested operation and record the real file modes."""
    def __init__(self, root, profile):
        self.fault = None
        self.full = False
        self.opens = []
        super().__init__(root, profile)

    def fail(self, stage):
        if self.fault == (stage, self.path, self.mode):
            self.fault = None
            return True
        return False

    def open_file(self, e, obj, path, mode, last):
        self.path, self.mode = e.cstr(path), mode
        self.opens.append((self.path, mode))
        if self.path.startswith('/Projects/cfwMod.'):
            assert not (mode & 8), 'CREATE_ALWAYS on project file'
        return not self.fail('open') and super().open_file(e, obj, path, mode, last)

    def write_file(self, e, obj, buf, size, last):
        if self.fail('write') or (self.full and self.path == PROJECT):
            size //= 2
        return super().write_file(e, obj, buf, size, last)

    def close_file(self, *_):
        return not self.fail('close')


def failed_opens(p):
    read, update, create = p.b.FA_READ, p.b.FA_WRITE, 0x06
    assert p.b.FA_WRITE_NEW & 8 and (update | 4) == create
    defaults = p.load()
    valid = bytearray(defaults)
    valid[4] = 29
    valid = bytes(valid)
    old = struct.pack('<I', 0x4d4f4635) + valid[4:500]
    foreign = '/Projects/cfwMod.Other'
    for data in (valid, old, b'unknown', valid + b'extension'):
        for case in ('open', 'restart', 'same', 'other', 'first'):
            path = foreign if case == 'other' else PROJECT
            # First Save can set the directory without replacing stock's name.
            if case in ('same', 'other', 'first'):
                if case == 'first':
                    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
                p.start({}, False)
                p.files[path] = data
            p.opens.clear()
            p.fault = ('open', path, read)
            if case == 'restart':
                p.start({path: data, WORKSPACE: NAME + defaults}, True)
            elif case == 'open':
                p.start({path: data}, False)
            elif case == 'first':
                p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
                p.e.w32(p.project + OP, SAVE_AS)
                p.tick()
            else:
                p.switch('Other' if case == 'other' else 'Probe', SAVE_AS)
            assert p.fault is None and p.files[path] == data and p.live() == defaults, case
            p.edit(68)
            p.tick()
            p.tick()
            assert p.warnings == ['Settings unsaved'] * 2, (case, p.warnings)
            assert p.shown == ['Settings unsaved']
            assert p.files[path] == data and p.files[WORKSPACE][32:] == p.live()
            assert [mode for name, mode in p.opens if name == path] == [read, create], case
            count = len(p.opens)
            for _ in range(20):
                p.tick()
            assert len(p.opens) == count, 'unbounded autosave after failed exclusive open'
            p.switch('Other' if case == 'other' else 'Probe', SAVE_AS)
            p.edit(69)
            assert p.files[path] == data, 'same-name Save unlocked project'
            p.switch('Copy', SAVE_AS)
            assert p.files[path] == data and p.files[COPY][4] == 69
            p.edit(70)
            assert p.files[COPY][4] == 70 and p.files[path] == data
    print('PASS transient read-open fault, restart, same-name Save, Save As, first Save and bounded retries')

    # Absent on a clean boot. Just leaving the factory set must not create
    # settings. An explicit Save As can first establish the source was absent.
    p.start({foreign: valid}, True)
    p.switch('Other')
    assert PROJECT not in p.files and p.files[foreign] == valid
    p.start({foreign: valid}, True)
    p.opens.clear()
    p.switch('Other', SAVE_AS)
    assert p.files[PROJECT] == defaults and p.files[foreign] == defaults
    assert [(path, mode) for path, mode in p.opens if path != WORKSPACE] == [
        (PROJECT, create), (foreign, read), (foreign, update)]
    p.start({foreign: valid}, True)
    p.fault = ('open', PROJECT, create)
    p.switch('Other', SAVE_AS)
    assert p.fault is None and PROJECT not in p.files and p.files[foreign] == valid
    # A true New is named Project. A nondefault root name without
    # a readable project folder is an uncertain legacy restore.
    for source in ('Project', 'Probe'):
        p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
        p.start({foreign: valid}, True, LOAD_WORKSPACE, source)
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        p.switch('Other', SAVE_AS)
        assert '/Projects/cfwMod.' + source not in p.files
        assert p.files[foreign] == (defaults if source == 'Project' else valid)
        p.switch('Copy', SAVE_AS)
        assert p.files[COPY] == defaults
    print('PASS clean boot Save As, refused source creation, plain Open and unsaved source')

    # No workspace and no edit yet. Saving under another name immediately
    # after boot must not require a failed exclusive create to arm protection.
    p.opens.clear()
    p.fault = ('open', PROJECT, read)
    p.start({PROJECT: valid, foreign: old}, True)
    assert p.fault is None and (PROJECT, create) not in p.opens
    p.switch('Other', SAVE_AS)
    assert p.files[PROJECT] == valid and p.files[foreign] == old
    assert [mode for name, mode in p.opens if name == foreign] == [create]
    p.switch('Copy', SAVE_AS)
    assert p.files[COPY] == defaults
    # Once the new copy is saved, another explicit Save As can again
    # overwrite an existing recognized file, including the original name.
    p.edit(64)
    p.switch('Other', SAVE_AS)
    assert p.files[foreign][4] == 64 and p.files[PROJECT] == valid
    p.switch('Probe', SAVE_AS)
    assert p.files[PROJECT][4] == 64
    print('PASS immediate Save As from uncertain source and normal overwrite from validated source')

    # A previous fault can leave a valid but different workspace. The first
    # successful read on restart must not silently overwrite the project.
    p.fault = ('open', PROJECT, read)
    p.start({PROJECT: valid}, False)
    p.edit(51)
    p.start(p.files, True)
    p.edit(52)
    assert p.live()[4] == 52 and p.files[WORKSPACE][36] == 52 and p.files[PROJECT] == valid
    p.switch('Probe', SAVE_AS)
    assert p.files[PROJECT] == valid
    p.switch('Copy', SAVE_AS)
    assert p.files[COPY][4] == 52
    p.switch('Probe')
    assert p.live() == valid
    p.edit(53)
    assert p.files[PROJECT][4] == 53
    p.start(p.files, True)
    p.edit(54)
    assert p.files[PROJECT][4] == 54 and not p.warnings, 'normal matching restart was locked'
    print('PASS divergent restart protected, explicit Open and matching restart remain writable')

    for stage in ('write', 'close'):
        p.opens.clear()
        p.fault = (stage, PROJECT, create)
        p.start({}, False)
        assert p.fault is None
        if stage == 'write':
            assert len(p.files[PROJECT]) == SIZE // 2
        p.tick()
        assert p.files[PROJECT] == defaults and not p.warnings
        assert [mode for name, mode in p.opens if name == PROJECT] == [read, create, update]
        p.edit(60)
        p.switch('Other')
        p.switch('Probe')
        assert p.live()[4] == 60 and not p.warnings
    p.fault = ('open', PROJECT, update)
    tail = valid + b'extension'
    p.start({PROJECT: tail}, False)
    assert p.fault is None and p.files[PROJECT] == tail
    p.edit(58)
    assert p.files[PROJECT][4] == 58 and p.files[PROJECT][SIZE:] == b'extension'
    print('PASS short first write, failed close and transient write-open with extension')

    p.full = True
    p.start({}, False)
    p.opens.clear()
    p.tick()
    assert not p.warnings
    p.tick()
    assert p.warnings == ['Save failed'] and not p.shown
    p.tick()
    assert p.shown == ['Save failed']
    for _ in range(17):
        p.tick()
    assert p.opens.count((PROJECT, update)) == 20
    assert p.warnings == ['Save failed'] * 2 and p.shown == ['Save failed']
    assert len(p.files[PROJECT]) == SIZE // 2
    p.full = False
    p.tick()
    assert p.files[PROJECT] == defaults
    p.full = True
    p.edit(41)
    p.edit(42)
    assert p.shown == ['Save failed']
    p.edit(43)
    assert p.shown == ['Save failed'] * 2
    p.full = False
    p.tick()
    assert p.files[PROJECT][4] == 43 and p.files[WORKSPACE][32:] == p.files[PROJECT]
    print('PASS third failure, refused toast, one accepted warning, 20 retries, edits and rearming')


def new_project(p):
    defaults = p.load()
    saved = bytearray(defaults)
    saved[4] = 33
    saved = bytes(saved)
    existing = '/Projects/cfwMod.Project'
    name = b'Project'.ljust(32, b'\0')
    for early, prior in ((False, None), (True, None), (True, NAME + saved), (True, name + saved), (True, b'bad')):
        files = {existing: saved, '/Projects/Project/settings': b'stock'}
        if prior is not None:
            files[WORKSPACE] = prior
        p.start(files, early, LOAD_WORKSPACE)
        p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
        p.opens.clear()
        p.switch('Project', LOAD_WORKSPACE)
        assert p.live() == defaults, 'New inherited another project with the same name'
        p.edit(28)
        assert p.files[existing] == saved and p.files[WORKSPACE][36] == 28
        assert not any(path == existing for path, _ in p.opens)
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        p.switch('Copy', SAVE_AS)
        assert p.files[COPY][4] == 28 and p.files[existing] == saved
    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
    # At / the default name can be a previously unsaved New. The workspace
    # stays live even when identical to the namesake, but never owns that file.
    for value in (saved, defaults):
        p.start({existing: saved, '/Projects/Project/settings': b'stock', WORKSPACE: name + value},
                True, LOAD_WORKSPACE, 'Project')
        assert p.live() == value
        p.edit(40)
        assert p.files[existing] == saved and p.files[WORKSPACE][36] == 40
    p.start({PROJECT: saved, '/Projects/Probe/settings': b'stock', WORKSPACE: NAME + saved}, True, LOAD_WORKSPACE)
    assert p.live() == saved
    p.edit(51)
    assert p.files[PROJECT][4] == 51 and not p.warnings
    print('PASS New ignores namesake before and after 30 s, saved workspace still writable on restart')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        print(board)
        exercise(Sets(Path(sys.argv[2]), board), Probe(Path(sys.argv[1]), board))
        failed_opens(FileFaults(Path(sys.argv[2]), board))
        new_project(FileFaults(Path(sys.argv[2]), board))
