#!/usr/bin/env python3
"""Open locally supplied factory projects on the virtual Play+ and both Plays.

  python3 cfw/tests/vdev_factory_projects.py RELEASE_ROOT "/path/to/Projects" --jobs 4

RELEASE_ROOT holds playplus-1.3.0/ and play-1.6.0-k66/ with the .ppf files and
maps, and boot/<profile>/{*.boot.snap,sd.img} from clean virtual boots of these
same images. Use --profile to run a single board, --project to select one name.
Only temporary copies reach the firmware. No transport start, audio or exports.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import time

import boards
from vdev_slice import Device
from vdev_factory_pack import pool, shape
from vdev_mod import SAVE_SIZE
from vdev_projdir import FOLDER
from vdev_sliceview import link_symbol
import pyfat

PLUS, RT, K66 = 'playplus-1.3.0', 'play-1.6.0-rt', 'play-1.6.0-k66'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
        return h.hexdigest()


def manifest(project):
    return {f.relative_to(project).as_posix(): digest(f)
            for f in project.rglob('*') if f.is_file()}


def card_files(fs, root):
    """FAT is case insensitive. Read back the firmware's copies, including subfolders."""
    def walk(path):
        for name, attr, _ in fs.listdir(path):
            p = path + '/' + name
            if attr & pyfat.ATTR_DIR:
                yield from walk(p)
            else:
                yield p[len(root) + 1:].casefold(), hashlib.sha256(fs.read_file(p)).hexdigest()
    return dict(walk(root))


def open_project(d, image, name):
    s, v = d.s, d.vp
    b = boards.of(v)

    def string(addr):
        return bytes(v.mu.mem_read(addr, 40)).split(b'\0')[0].decode('latin1')

    def selection():
        view = v.r32(FOLDER[b.profile] - 0x28 + 4)
        count, array = v.r32(view + 0x38), v.r32(view + 0x58)
        require(0 < count <= 40, 'Unexpected Open Project list')
        rows = [string(v.r32(array + 4 * i)) for i in range(count)]
        return v.r32(view + 0x34), rows

    def settings():
        addr = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
        require(addr and not v.stopped, 'Missing mod_save')
        return bytes(v.mu.mem_read(addr, SAVE_SIZE))

    def stopped():
        seq = v.r32(v.profile['app'] + b.APP_SEQ_PTR)
        return not (v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 1)

    baseline = settings()
    require(stopped() and not list(pool(v)), 'Expected stopped, empty project')
    # Only the version and the four unassigned LFO presets have nonzero defaults.
    require(baseline[:4] == b'>FOM' and not any(baseline[4:20] + baseline[52:]),
            'Non-neutral settings in boot snapshot')
    # Front-panel inputs only. A clean boot starts at File, then New Project.
    s.run_ms(24)
    s.tap(6, hold_ms=30, after_ms=40)    # Menu
    s.tap(0, hold_ms=30, after_ms=40)    # File
    s.turn(1, after_ms=40)
    s.tap(0, hold_ms=40, after_ms=60)    # Open Project
    cursor, rows = selection()
    row = '/' + name
    require(row in rows, 'Project absent from Open Project list')
    s.turn(rows.index(row) - cursor, after_ms=40)
    cursor, rows = selection()
    require(rows[cursor] == row, 'Wrong project selected')
    prev = v.card.reads, v.card.writes
    s.tap(9, hold_ms=40, after_ms=40)    # Open, third soft key
    for _ in range(600):
        s.run_ms(80)
        project = v.r32(v.profile['app'] + b.APP_PATMGR)
        current = v.card.reads, v.card.writes
        if (current == prev and string(project + b.PROJ_NAME) == name and
                string(project + b.PROJ_DIR) == '/Projects' and v.r32(project + 0x18) == 0):
            break
        prev = current
    else:
        raise RuntimeError('Open Project did not finish')
    require(stopped() and not d.menu_is_open(), 'Not back at stopped project')
    require(settings() == baseline, 'Project without sidecar changed mod_save')
    # Some Play+ projects start on synth tracks only.
    require(any(d.is_on(t, i) for t in range(16) for i in range(64)), 'Empty active pattern')
    require(not v.stopped, 'Emulation stopped')
    return Counter(pool(v))


def run(profile, image, snap, project):
    start = time.monotonic()
    original = manifest(project)
    files = {path.casefold(): sha for path, sha in original.items()
             if not any(n.startswith('.') for n in Path(path).parts)}
    # Some releases include unrelated, incomplete subprojects under a demo.
    # Preserve and hash them too. Only samples/ contributes to this project's pool.
    samples = {p for p in files if p.startswith('samples/') and p.endswith('.wav')}
    wavs = Counter(shape(str(project / p)) for p in original if p.casefold() in samples)
    patterns = sum(p.startswith('patterns/') and p.endswith('.pattern') for p in files)
    require(patterns and wavs and 'settings' in files, 'Incomplete factory project')
    try:
        with tempfile.TemporaryDirectory(prefix='factory-project-') as tmp:
            os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
            card = Path(tmp) / 'sd.img'
            shutil.copyfile(snap.parent / 'sd.img', card)
            target = '/Projects/' + project.name
            with closing(pyfat.Fat32(card)) as fs:
                require(all(n == 'globalSettings' for n, _, _ in fs.listdir('/Projects')) and
                        fs.read_file('/workspace/cfwMod') is None,
                        'Expected clean boot SD')
                for path in sorted(original):
                    if path.casefold() in files:
                        fs.write_file(target + '/' + path, (project / path).read_bytes())
            d = Device(str(image), str(snap))
            try:
                actual = open_project(d, image, project.name)
            finally:
                d.vp.card.f.close()
            require(actual == wavs, f'Sample pool mismatch ({sum(actual.values())}/{sum(wavs.values())})')
            with closing(pyfat.Fat32(card)) as fs:
                require(card_files(fs, target) == files, 'Project on virtual card changed')
                ws = card_files(fs, '/workspace')
            # Stock can update the settings format in /workspace. The project
            # itself, patterns, variations and sample data must stay identical.
            require('settings' in ws, 'Missing workspace settings')
            for ext in ('.pattern', '.track', '.wav'):
                prefix = 'samples/' if ext == '.wav' else 'patterns/'
                wanted = {p: h for p, h in files.items() if p.startswith(prefix) and p.endswith(ext)}
                found = {p: h for p, h in ws.items() if p.endswith(ext)}
                require(found == wanted, f'Workspace {ext} mismatch ({len(found)}/{len(wanted)})')
            require(ws.get('samples/samplesmetadata') == files['samples/samplesmetadata'],
                    'Workspace sample metadata mismatch')
            changed = 'updated' if ws['settings'] != files['settings'] else 'identical'
    finally:
        require(manifest(project) == original, 'Factory source changed')
    return (f'{patterns} patterns, {sum(wavs.values())} WAVs, workspace settings {changed}, '
            f'{time.monotonic() - start:.1f} s')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('projects', type=Path)
    parser.add_argument('--profile', choices=[PLUS, RT, K66])
    parser.add_argument('--project', help='exact project name')
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    tasks, sources = [], {}
    for profile in ([args.profile] if args.profile else [PLUS, RT, K66]):
        groups = ['Demo Projects']
        if profile == PLUS:
            groups.insert(0, 'Play+ Demo Projects')
        projects = [p for group in groups for p in sorted((args.projects / group).iterdir())
                    if p.is_dir() and not p.name.startswith('.') and (not args.project or p.name == args.project)]
        if not projects:
            continue
        folder = args.release / (PLUS if profile == PLUS else K66)
        image, = folder.glob('*.ppf')
        sha = digest(image)
        boot = args.release / 'boot' / profile
        snap, = boot.glob(f'*{sha[:10]}*.boot.snap')
        sources[boot / 'sd.img'] = digest(boot / 'sd.img')
        sources[snap] = digest(snap)
        print(profile, sha, len(projects), 'projects', flush=True)
        tasks.extend((profile, image, snap, p) for p in projects)
    require(tasks, 'No matching projects')
    passed = 0
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        futures = {executor.submit(run, *task): (task[0], task[-1].name) for task in tasks}
        for future in as_completed(futures):
            try:
                details = future.result()
            except Exception as exc:
                print('FAIL', *futures[future], exc, flush=True)
            else:
                passed += 1
                print('PASS', *futures[future], details, flush=True)
    require(all(digest(f) == sha for f, sha in sources.items()), 'Clean boot changed')
    print(f'{passed}/{len(tasks)} passed')
    return passed == len(tasks)


if __name__ == '__main__':
    raise SystemExit(0 if main() else 1)
