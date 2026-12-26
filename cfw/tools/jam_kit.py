#!/usr/bin/env python3
"""Assemble a reference Play+ kit locally. Never access a card or replace a kit."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CFW = ROOT / 'cfw'
REFERENCES = {
    'J18': ('f1f97d3d6e17164773a110a05784b58ec4a06272',
            '7fab5b7065316323c1fd18ca109befa8e8a25d3f0264bcc572550107f3772a19'),
    'J19': ('696d8cd23979957e7d3e17d7a6e7082b322306eb',
            '63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94'),
    'J24M': ('3280afd0cd1c9dfb6dd1cad4484b3130b3c70908',
             '8f082854adfde5318068b09431c4faf6d9700e02604cd93e84a13f545ba2d447'),
    'J25': ('fe81192ca96ac1e275cbaf56337e112e774e14c3',
            'dd0cd056f0b54b4bd7e9ca327a42736cf03dcaa5c0cb1923d2dc38bf93c9d6c9'),
    'J27': ('b8fa81bbd94de451f79836b97582726538a26ba3',
            'c23359ad04cb99ba45dc6e0bf8d13d3695f7c1a8d361444b56e201191d11a024'),
    'J42A': ('9abeaf5d098a0ef5b4f1270b68e8f85a292fdb32',
             '3913ff3920c28472a6d632ce596f8a5f0b5b186d50d3dfb661c4f20a7c260983'),
    'J44': ('55b0a036f1dba00a066c7229991cd466597947fd',
            '884cf0c29e72ed120ddef14560ef9e1480420547bc130ffd0e8b55efc95bda97'),
    'J43': ('ca37ea03a75c0035e3f9663fcf71729fac30b5cb',
            '0f10512fea9f83069fa55a55d644889e4ab92a5db190b9ae5f72f6a5ca109ff7'),
    'A01': ('9ae180ba066dfdefc9b474a8833ec8e373aac54b',
            'c1e0cedfe35bfeb2bd986bb6e39d0f9a0fbe3bcf0658b68e47dd739445193582'),
    'B01': ('603202f97d022d5ac0fd643e9edd1497d9ceb742',
            'f17aca69cff0a071a02913d4d4a31a01c5267f452309dff6bd8df8b485af6f3f'),
    'C01': ('19761b8ad2bb24c034ee9c757f09f19a6a78097b',
            'f97c52cf47c4081877c1a0e601b8c66651666765873bf3cf8afec245b8e2a04a'),
    'C02': ('e4061bc03a478045b975bfc83f027169c45aa281',
            'c52513ea4a395b401a77441a9a20f19391e5385ada6a3415741687ef16c93f31'),
    'C03': ('f1f2ccf2a400b37481ba242f226bb09e52a6982c',
            '76c1c3911a423635dcf3c419cbd0e70517e5148892522c7c35a85e5df80d715d'),
    'C04': ('ed273b63ea3a15817005438e4393a1d649a94fd3',
            'ea34561b13292f7947df4093e65954bb45ac0306a83cf9c948fc728c973c06ca'),
    'C05': ('eef7eaac76c1f0bb6fdbc4261c5cd2dbdae1eb97',
            '75b862e3481ab572edba19c6ded99349e8f37fc068cf1b0a7ba0d5aef001bf51'),
    'C06': ('e7655babb1b04f1390a55e7b4a800c081bdfe830',
            'b4f41094906cdb938fadf768be0fcd69ae28d99c0d07d49091911a2bb317e38c'),
    'C07': ('d0894cc01b213500aa779f2a7f3c1403f6e8e99f',
            '98b1ef88163e8b9742ff4500866a7e5f1c1f547eff0d1d1eafd88ad016c8b746'),
    'C08': ('bf9f87d39ad1b392b4af7843c37f46864cff684d',
            '3007acf691e403455e08b44063525747df5c2b26e25989f6f8cd3767a5f57204'),
    'C09': ('6beefa957dd7591282cf99e42a21702f41bcac69',
            '1370603ff11766870ac838b56d6e577d959b3012fca06f818971d192315ac748'),
    'C10': ('5d78a77fd1f8401da6cfd2ad028383ff3b04f4d3',
            '08a7bc2a9c5a63c56b8905b69b0801e39ab080fae7e124b157d939528a15e67f'),
    'C11': ('39d77168e078ae31523dc95c9714a3bade5d7ad8',
            'c2dec53f8fd0f198e2768046862bf8e6d361d750fa2bff1bb77ac7e2042bde29'),
    'C12': ('aba841102aac245a0b53d2fe883c4565314d280c',
            '2cbfbee17c45ed4f5386efc9357b7d80f9219af96f80648440d1503a7492c728'),
    'C13': ('c25027252131b0f969526fbb302b6a99d58b5122',
            '687ae45fff6a89a23958f9febee55fd89209e58507802a63d03efc0afd17e59f'),
    'C14': ('494b88339f7063d86c0cf0ec0a0b2859945166ba',
            'b54015b87586f152766035765c983eb8a7fcc70f51adcede9b536cdbb3cf0dde'),
    'C16': ('dfe8d77a171910f80d7890fb44da307767947599',
            'd33ec5b43230c988a952dd2bcfc0e17ab88a22a6e92676e5e06ceb573266653c'),
    'C17': ('21d84f0cb6fa119074f5b88424579df33a4277f7',
            '13531f88142ba8531ba232a2ec07bad697b7e9f4083293c79fcfc65bf9d24777'),
    'C18': ('fe83a5f954dd0943e49a5627bd7c65f3bc9d281c',
            '7c707d2fe428bcd7bf9e62983ed166d3846343506ca855a737f2e24a6276337f'),
    'C22': ('a30180a61fea797b0167316d789a0fb1748b1dcc',
            'c4c0cae6c72cf1a9e508a79dcfe8a748c477222cde0047f9c7725b4424c048dd'),
    'C23': ('9556d24b3baf087e4cb81cd164a64365fdb26e5a',
            '4956f616abdfc29019d633a5387533437ab10476e40dcd8be4514ede4798f1b6'),
    'C24': ('ec6638ea66e66ad3c23f987d45dee8c297146828',
            'c90422cb32653b12c98bc8f5bdd485b03e09b5836bdf45edec804a35d333f251'),
    'C25': ('a748d7898d50877047e2f302ca13b5e5da12af5a',
            '98436079428247bd47ccf033d44a74f1a2b26045a2f64ba7cc38188428f61640'),
}
DEFAULT = 'J19'


def check(data, expected, label):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise SystemExit(f'{label} differs from the reference ({digest}). No kit created.')
    return digest


def assemble(build, output, version=DEFAULT):
    revision, expected = REFERENCES[version]
    target = json.loads((CFW / 'targets/playplus-1.3.0/target.json').read_text())
    original = ROOT / target['input']
    test = build / 'PlayPlus_FreePlay.ppf'
    report = test.with_suffix('.md')
    text = report.read_text()
    if not all(token in text for token in (expected, target['input_sha256'], '| Bytes outside cave+hooks | 0 |',
                                          '- Result: **PASS**', 'separate recovery card')):
        raise SystemExit(f'Missing verified {version} build report or outdated recovery notes. Rebuild first.')
    files = {}
    manifest = []
    for folder, source, digest in [('Installation', test, expected), ('Retour', original, target['input_sha256'])]:
        name = f'{folder}/Firmware/{source.name}'
        files[name] = source.read_bytes()
        manifest.append(f'{check(files[name], digest, name)}  {name}\n')
    files['SHA256SUMS'] = ''.join(manifest).encode()
    files['REVISION'] = (revision + '\n').encode()
    files[report.name] = text.encode()
    files['READ-FIRST.md'] = (ROOT / f'docs/jam-{version.lower()}-install.en.md').read_bytes()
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
    parser.add_argument('--version', choices=REFERENCES, default=DEFAULT)
    parser.add_argument('--name', help='new folder under cfw/build')
    args = parser.parse_args()
    if args.name is None:
        args.name = f'PlayPlus-{args.version}'
    if not args.name or Path(args.name).name != args.name or args.name == '..' or '\\' in args.name:
        parser.error('specify a folder name without a path')
    if any(v != args.version and args.name.startswith(f'PlayPlus-{v}') for v in REFERENCES):
        parser.error('kit name and version disagree')
    assemble(args.build, CFW / 'build' / args.name, args.version)
