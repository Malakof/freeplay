#!/usr/bin/env python3
"""Assemble the reference Play+ J18 kit locally. Never access a card or replace a kit."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CFW = ROOT / 'cfw'
REF = 'f1f97d3d6e17164773a110a05784b58ec4a06272'
EXPECTED = '7fab5b7065316323c1fd18ca109befa8e8a25d3f0264bcc572550107f3772a19'


def check(data, expected, label):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise SystemExit(f'{label} differs from the reference ({digest}). No kit created.')
    return digest


def assemble(build, output):
    target = json.loads((CFW / 'targets/playplus-1.3.0/target.json').read_text())
    original = ROOT / target['input']
    test = build / 'PlayPlus_FreePlay.ppf'
    report = test.with_suffix('.md')
    text = report.read_text()
    if not all(token in text for token in (EXPECTED, target['input_sha256'], '| Bytes outside cave+hooks | 0 |',
                                          '- Result: **PASS**', 'separate recovery card')):
        raise SystemExit('Missing verified J18 build report or outdated recovery notes. Rebuild first.')
    files = {}
    manifest = []
    for folder, source, digest in [('Installation', test, EXPECTED), ('Retour', original, target['input_sha256'])]:
        name = f'{folder}/Firmware/{source.name}'
        files[name] = source.read_bytes()
        manifest.append(f'{check(files[name], digest, name)}  {name}\n')
    files['SHA256SUMS'] = ''.join(manifest).encode()
    files['REVISION'] = (REF + '\n').encode()
    files[report.name] = text.encode()
    for lang, name in [('fr', 'LIRE-AVANT.md'), ('en', 'READ-FIRST.md')]:
        files[name] = (ROOT / f'docs/jam-j18-install.{lang}.md').read_bytes()
    for path in [ROOT / 'LICENSE', ROOT / 'NOTICE.md', *sorted((CFW / 'licenses').glob('*.txt'))]:
        files['Licences/' + path.name] = path.read_bytes()
    files['Licences/Inter-LICENSE.txt'] = (CFW / 'fonts/LICENSE.txt').read_bytes()
    archive = output.with_name(output.name + '.zip')
    if output.exists() or archive.exists() or output.is_symlink() or archive.is_symlink():
        raise SystemExit(f'Choose a new kit name. Refusing to replace {output} or its archive.')
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp) / output.name
        zipped = Path(tmp) / archive.name
        with zipfile.ZipFile(zipped, 'x', compression=zipfile.ZIP_DEFLATED) as z:
            for name, body in files.items():
                dest = folder / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
                z.writestr(f'{output.name}/{name}', body)
        with zipfile.ZipFile(zipped) as z:
            for name, body in files.items():
                if z.read(f'{output.name}/{name}') != body or (folder / name).read_bytes() != body:
                    raise SystemExit(f'Kit verification failed for {name}')
        folder.rename(output)
        zipped.rename(archive)
    print(f'Local kit at {output}. Keep the ZIP private. Never extract it onto the card.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, help='Play+ image and report directory')
    parser.add_argument('--name', default='PlayPlus-J18', help='new folder under cfw/build')
    args = parser.parse_args()
    if not args.name or Path(args.name).name != args.name or args.name == '..' or '\\' in args.name:
        parser.error('specify a folder name without a path')
    assemble(args.build, CFW / 'build' / args.name)
