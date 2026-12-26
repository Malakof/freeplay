#!/usr/bin/env python3
"""J44. Compare settings generations before widening on a simulated restart.

Run python3 cfw/tests/test_j44_recovery.py RELEASE_ROOT without -O.
Uses linked ARM code with in-memory files and no boot.
"""
from pathlib import Path
import struct
import sys

from test_j23_lfo import PROJECT, WORKSPACE, NAME, SIZES, SIZE, AMOUNT, PLUS, RT, K66
from test_j44_sets import FileFaults, LOAD_WORKSPACE, SAVE_AS, COPY, EXTRA


def encode(data, size):
    """Keep the original field positions of each legacy settings format."""
    raw = data[:36] + data[AMOUNT:AMOUNT + 224] if size == 260 else data[:size]
    assert len(raw) == size
    return struct.pack('<I', 0x4d4f4634 + SIZES.index(size)) + raw[4:]


class Recovery(FileFaults):
    short = False
    first_ms = None

    def tick(self, ms=1600):
        if self.first_ms is not None:
            self.clock = self.first_ms - ms
            self.first_ms = None
        super().tick(ms)

    def read_file(self, cpu, obj, buf, size, last):
        if self.short and self.path == PROJECT:
            self.short = False
            size //= 2
        return super().read_file(cpu, obj, buf, size, last)


def check(root, profile):
    p = Recovery(root, profile)
    defaults = p.load()
    project = bytearray(defaults)
    project[4] = 58
    cache = bytearray(defaults)
    cache[4] = 16
    for length in SIZES:
        saved = encode(project, length)
        for previous in SIZES[1:]:
            work = NAME + encode(cache, previous)
            files = {PROJECT: saved, WORKSPACE: work}
            p.opens.clear()
            p.start(files, True, LOAD_WORKSPACE)
            if previous < length:
                assert p.live() == project, (length, previous, p.live()[4])
                assert p.files == files and p.warnings == ['Project chosen'] and not p.shown
                p.tick()
                assert p.shown == ['Project chosen'] and p.files == files
                assert all(mode == p.b.FA_READ for _, mode in p.opens)
                p.edit(62)
                assert p.files[PROJECT] == p.live() and p.live()[4] == 62
            else:
                assert p.live() == cache and p.files == files
                p.edit(63)
                assert p.files[PROJECT] == saved and p.shown == ['Settings unsaved']
                p.switch('Probe', SAVE_AS)
                assert p.files[PROJECT] == saved and p.live()[4] == 63
                p.switch('Copy', SAVE_AS)
                assert p.files[COPY] == p.live() and p.live()[4] == 63
                p.switch('Probe')
                assert p.live() == project
            assert p.files[WORKSPACE] == NAME + p.live()
    print('PASS', profile, '11 project × 10 workspace formats, stale, divergent, same-name Save, Save As, Open')

    # A full, valid prefix can have a tail. Never infer age from its length.
    project[EXTRA] = bytes.fromhex('fe 93 e5 08 01 02 04 08')
    project[-1] = 4
    tail = b'future data'
    new = bytes(project) + tail
    # The 588-byte decimator layout includes eight nonzero ERODE values.
    cache[572:580] = bytes(range(1, 9))
    cache[EXTRA] = bytes([1, 100, 79, 12, 45, 98, 1, 7])
    legacy = encode(cache, 588)
    p.start({PROJECT: legacy}, True)
    assert p.live() == cache and p.files[PROJECT] == legacy
    assert not p.call('cfw_fixed_mask', p.save)
    p.call('cfw_lfo_trigger', 0, 1)
    triggered = bytearray(cache)
    triggered[EXTRA] = bytes.fromhex('fe 93 e5 00 01 00 00 00')
    assert p.live() == triggered
    p.tick()
    assert p.files[PROJECT] == triggered
    print('PASS', profile, '588-byte ERODE, first TRG assignment only, CRUSH intact')
    work = NAME + legacy
    files = {WORKSPACE: work, PROJECT: new}
    # Simulate a later edit made by an older release after a downgrade.
    # Signatures order the layouts, never the dates of the user's edits.
    downgraded = bytearray(encode(project, 588))
    downgraded[4] = 23
    downgraded[EXTRA] = cache[EXTRA]
    recent = {PROJECT: new, WORKSPACE: NAME + bytes(downgraded)}
    p.ui_ready = False
    p.start(recent, True, LOAD_WORKSPACE)
    assert p.live() == project and p.files == recent
    p.edit(65)
    p.tick()
    assert p.live()[4] == 65 and p.files == recent and not p.shown
    p.ui_ready = True
    p.tick()
    assert p.shown == ['Project chosen'] and p.files[PROJECT] == p.live() + tail
    p.tick()
    assert p.files[WORKSPACE] == NAME + p.live() and len(p.shown) == 1
    for target, op in (('Clean', 0), ('Project', LOAD_WORKSPACE)):
        p.ui_ready = False
        p.start(recent, True, LOAD_WORKSPACE)
        if op:
            p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
        p.switch(target, op)
        assert p.live() == defaults and p.files[PROJECT] == new
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        p.ui_ready = True
    print('PASS', profile, 'downgrade edit and upgrade, rejected toast, deferred save, Open and New')
    p.fault = ('open', PROJECT, p.b.FA_READ)
    p.start(files, True, LOAD_WORKSPACE)
    assert p.fault is None and p.files == files and p.live() == cache
    p.start(p.files, True, LOAD_WORKSPACE)
    assert p.files == files and p.live() == project
    assert p.call('cfw_fixed_mask', p.save) == 8
    p.edit(71)
    assert p.files[PROJECT] == p.live() + tail and p.live()[4] == 71

    for bad in (b'', new[:SIZE - 1], b'BAD!' + new[4:], new[:4] + bytes([101]) + new[5:]):
        p.start({WORKSPACE: work, PROJECT: bad}, True, LOAD_WORKSPACE)
        assert p.live() == cache and p.files[WORKSPACE] == work and p.files[PROJECT] == bad
        p.edit(72)
        p.switch('Probe', SAVE_AS)
        p.switch('Copy', SAVE_AS)
        assert p.files[PROJECT] == bad and p.files[COPY] == p.live() and p.live()[4] == 72

    p.start({PROJECT: bytes(cache), WORKSPACE: work}, True, LOAD_WORKSPACE)
    p.edit(75)
    assert p.files[PROJECT][4] == 75 and not p.warnings
    p.start({PROJECT: new, WORKSPACE: NAME + bytes(cache) + tail}, True, LOAD_WORKSPACE)
    p.edit(47)
    assert p.files[PROJECT] == new and p.files[WORKSPACE] == NAME + p.live() + tail

    # At / the stock settings path, then the Jam file, must both open.
    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
    path = '/Projects/Probe/settings'
    files = {WORKSPACE: work, PROJECT: new, path: b'stock'}
    for fault in (path, PROJECT, 'short'):
        if fault == 'short':
            p.short = True
        else:
            p.fault = ('open', fault, p.b.FA_READ)
        p.opens.clear()
        p.start(files, True, LOAD_WORKSPACE)
        assert not p.short and p.fault is None and p.files == files and p.live() == cache
        assert all(mode == p.b.FA_READ for _, mode in p.opens)
        p.start(p.files, True, LOAD_WORKSPACE)
        assert p.live() == project and p.files == files
    # Failed stock ownership check, then explicit Save with or without
    # rewriting the name. Neither path may convert failure into permission.
    for rewrite in (False, True):
        p.fault = ('open', path, p.b.FA_READ)
        p.start(files, True, LOAD_WORKSPACE)
        assert p.fault is None and p.files == files
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        if rewrite:
            p.switch('Probe', SAVE_AS)
        else:
            p.e.w32(p.project + 0x18, SAVE_AS)
            p.tick()
        p.edit(17)
        p.tick()
        assert p.files[PROJECT] == new and p.live()[4] == 17 and p.shown
        p.switch('Copy', SAVE_AS)
        assert p.files[PROJECT] == new and p.files[COPY] == p.live() and p.live()[4] == 17
        p.switch('Probe')
        assert p.live() == project and p.files[PROJECT] == new
        p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
    print('PASS', profile, 'ownership failure, explicit Save and first Save, Save As, Open')
    for bad in (b'NEW!' + new[4:], b'', new[:SIZE - 1]):
        p.start({**files, PROJECT: bad}, True, LOAD_WORKSPACE)
        assert p.live() == cache and p.files[WORKSPACE] == work and p.files[PROJECT] == bad
        p.edit(64)
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        p.switch('Copy', SAVE_AS)
        assert p.files[PROJECT] == bad and p.files[COPY] == p.live() and p.live()[4] == 64
        p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
    for orphan in ({}, {PROJECT: new}, {PROJECT: b'unknown'}):
        p.opens.clear()
        p.start({WORKSPACE: work, **orphan}, True, LOAD_WORKSPACE)
        assert p.live() == cache and p.files == {WORKSPACE: work, **orphan}
        p.edit(49)
        assert p.files[WORKSPACE] == NAME + p.live() and p.files.get(PROJECT) == orphan.get(PROJECT)
        assert all(name != PROJECT for name, _ in p.opens)
    p.start({WORKSPACE: work, path: b'stock'}, True, LOAD_WORKSPACE)
    assert p.live() == cache and PROJECT not in p.files and p.files[WORKSPACE] == work
    p.edit(52)
    assert p.files[PROJECT] == p.live() and p.live()[4] == 52
    print('PASS', profile, 'root-path workspace, folder and sidecar faults, short read, orphan, missing file')

    # A named root workspace can have no usable Jam cache at all.
    # This includes a real two-LFO file, readable only as a project.
    for raw in (None, b'broken', NAME + encode(cache, 260), b'Other'.ljust(32, b'\0') + legacy, work):
        for ownership in ('known', 'failed', 'missing'):
            for rewrite in (False, True):
                files = {PROJECT: new}
                if raw is not None:
                    files[WORKSPACE] = raw
                if ownership != 'missing':
                    files[path] = b'stock'
                if ownership == 'failed' and raw == work:
                    continue  # Valid cache with failed ownership is covered above.
                if ownership == 'failed':
                    p.fault = ('open', path, p.b.FA_READ)
                elif raw == work:
                    p.fault = ('open', WORKSPACE, p.b.FA_READ)
                p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
                p.start(files, True, LOAD_WORKSPACE)
                assert p.fault is None and p.files == files
                assert p.live() == (project if ownership == 'known' else defaults)
                p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
                if rewrite:
                    p.switch('Probe', SAVE_AS)
                else:
                    p.e.w32(p.project + 0x18, SAVE_AS)
                    p.tick()
                assert p.files[PROJECT] == new
                p.edit(17)
                if ownership == 'known':
                    assert p.files[PROJECT] == p.live() + tail and p.live()[4] == 17
                else:
                    p.tick()  # creation failure is reported on the following tick
                    assert p.files[PROJECT] == new and p.shown
                    p.switch('Copy', SAVE_AS)
                    assert p.files[COPY] == p.live() and p.live()[4] == 17
                    assert p.files[PROJECT] == new
    print('PASS', profile, 'missing, rejected or unreadable cache at root, ownership, Save and Save As')
    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')

    # Do not extend the 30 s cache window. Even at or after the boundary
    # a named legacy root must check its own folder before allowing Save.
    for when in (29999, 30000, 30001, 31000):
        for rewrite in (False, True):
            latest = NAME + bytes(cache)
            files = {path: b'stock', PROJECT: new, WORKSPACE: latest}
            p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
            p.opens.clear()
            p.first_ms = when
            p.start(files, True, LOAD_WORKSPACE)
            assert ((WORKSPACE, p.b.FA_READ) in p.opens) == (when < 30000)
            assert p.live() == (cache if when < 30000 else project) and p.files == files
            p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
            if rewrite:
                p.switch('Probe', SAVE_AS)
            else:
                p.e.w32(p.project + 0x18, SAVE_AS)
                p.tick()
            assert p.files[PROJECT] == new
            p.edit(76)
            assert p.files[PROJECT] == (new if when < 30000 else p.live() + tail)

            # No confirmed owner. Only exclusive creation may resolve an
            # absent vs unreadable directory, including the first Save.
            for existing in (None, b'foreign', new):
                files = {} if existing is None else {PROJECT: existing}
                p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
                p.first_ms = when
                p.start(files, True, LOAD_WORKSPACE)
                assert p.live() == defaults and p.files == files
                p.opens.clear()
                p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
                if rewrite:
                    p.switch('Probe', SAVE_AS)
                else:
                    p.e.w32(p.project + 0x18, SAVE_AS)
                    p.tick()
                    p.tick()
                assert [mode for name, mode in p.opens if name == PROJECT] == [0x06]
                assert p.files[PROJECT] == (defaults if existing is None else existing)
                p.edit(73)
                assert p.files[PROJECT] == (p.live() if existing is None else existing)
                if existing is not None:
                    assert p.shown and p.shown[-1] == 'Settings unsaved'
            # New always starts neutral. Explicit Open of the namesake
            # should load its own settings even inside the boot window.
            named = '/Projects/cfwMod.Project'
            p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
            p.first_ms = when
            p.start({named: new, WORKSPACE: b'Project'.ljust(32, b'\0') + legacy},
                    True, LOAD_WORKSPACE)
            p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
            p.switch('Project', LOAD_WORKSPACE)
            assert p.live() == defaults
            p.edit(18)
            assert p.files[named] == new
            p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
            p.switch('Project')
            assert p.live() == project and p.files[named] == new
    print('PASS', profile, '29999/30000/30001/31000 ms, exclusive first Save, New then namesake Open')
    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')

    # A late initial tick cannot compare the workspace. Neither an empty
    # boot placeholder nor the first named session may overwrite it at rest.
    for when in (30000, 30001, 31000):
        for placeholder in (False, True):
            for name, folder in (('Project', b'/\0'), ('Probe', b'/\0'), ('Probe', b'/Projects\0')):
                work_name = name.encode().ljust(32, b'\0')
                files = {path: b'stock', PROJECT: new, WORKSPACE: work_name + bytes(cache),
                         '/Projects/cfwMod.Project': new}
                p.first_ms = when
                p.ui_ready = False
                p.opens.clear()
                if placeholder:
                    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
                    p.start(files, True, LOAD_WORKSPACE, '')
                    p.tick()
                    assert p.files == files and not p.warnings
                    p.e.write(p.project + p.b.PROJ_DIR, folder)
                    p.switch(name, LOAD_WORKSPACE)
                else:
                    p.e.write(p.project + p.b.PROJ_DIR, folder)
                    p.start(files, True, LOAD_WORKSPACE, name)
                p.tick()
                assert p.live() == (defaults if name == 'Project' else project)
                assert p.files == files and not p.shown
                p.ui_ready = True
                p.tick()
                p.tick(3000)
                assert p.files == files and p.shown == ['Cache skipped']
                assert not any(f == WORKSPACE or mode != p.b.FA_READ for f, mode in p.opens)
                p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
                p.switch(name)
                assert p.live() == project and p.files[WORKSPACE] == work_name + bytes(project)
                p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
                p.switch('Project', LOAD_WORKSPACE)
                assert p.live() == defaults and p.shown == ['Cache skipped']
                assert p.files[WORKSPACE] == b'Project'.ljust(32, b'\0') + defaults
    print('PASS', profile, 'late empty placeholder, unsaved, root and saved restart, single notice, Open, New')

    # A second warning can hide the first. At rest neither the uncertain
    # folder nor the rejected project file permits replacing the cache.
    for folder in (b'/\0', b'/Projects\0'):
        files = {path: b'stock', PROJECT: new, WORKSPACE: NAME + bytes(cache)}
        if folder == b'/\0':
            p.fault = ('open', path, p.b.FA_READ)
        else:
            files[PROJECT] = b'unknown'
        p.e.write(p.project + p.b.PROJ_DIR, folder)
        p.opens.clear()
        p.first_ms = 30000
        p.start(files, True, LOAD_WORKSPACE)
        p.tick()
        p.tick(3000)
        assert p.fault is None and p.shown == ['Cache skipped', 'Settings unsaved']
        assert p.live() == defaults and p.files == files
        assert all(f != WORKSPACE and mode == p.b.FA_READ for f, mode in p.opens)
        p.e.write(p.project + p.b.PROJ_DIR, b'/Projects\0')
        p.switch('Copy', SAVE_AS)
        assert p.files[PROJECT] == files[PROJECT] and p.files[COPY] == defaults
        assert p.files[WORKSPACE] == b'Copy'.ljust(32, b'\0') + defaults
    p.e.write(p.project + p.b.PROJ_DIR, b'/\0')
    print('PASS', profile, 'late unreadable folder or rejected project, both warnings, idle protection, Save As')

    # A root-path New called Project never takes over its saved namesake.
    named = '/Projects/cfwMod.Project'
    p.opens.clear()
    p.start({named: new, '/Projects/Project/settings': b'stock',
             WORKSPACE: b'Project'.ljust(32, b'\0') + legacy}, True, LOAD_WORKSPACE, 'Project')
    assert p.live() == cache and all(name != named for name, _ in p.opens)
    p.edit(48)
    assert p.files[named] == new
    print('PASS', profile, 'fault then restart, partial or invalid data, tails, equal after widening, New')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
