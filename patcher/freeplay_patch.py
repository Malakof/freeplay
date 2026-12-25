#!/usr/bin/env python3
"""FreePlay patcher: turns YOUR official Polyend .ppf into the FreePlay build of the same version.

    python3 freeplay_patch.py PlayPlus_v1.3.0.ppf               (or Polyend's zip as downloaded)
    python3 freeplay_patch.py PolyendPlay_v1.6.0.ppf

Download the official firmware from polyend.com. The patcher checks its SHA-256 against the
versions in ../patches, applies only FreePlay's own bytes (hook words, patch code, new records)
in place, and checks that the result is byte-identical to the build the FreePlay authors tested.
SD card files, for a version that has any, come from ../sd (each file checked).
It never contains or downloads Polyend firmware. Python 3.8+, no other packages.

The bundled patches produce upstream 1.0.2. Build Jam J18 from source (docs/DEVELOPING.md).
Keep a separate recovery card with just the official file under /Firmware.
Follow the device manual for recovery. Reset may select a file at random on Play+.
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ppf import PPF  # noqa: E402


LEGACY_OUTPUTS = {
    "PolyendPlay_FreePlay.ppf": "2c16bd9990fc9a4b43238703a5ea2fb546c25272452d0b60826ad9221881f50b",
    "PlayPlus_FreePlay.ppf": "50003bdbc3dfaf15a76bab56121beee5f7c0ae2fa2fac092a333d2c96d40b842"
}


def main():
    ap = argparse.ArgumentParser(description='Apply FreePlay to an official Polyend Play / Play+ .ppf')
    ap.add_argument('ppf', help='the official firmware file from polyend.com')
    ap.add_argument('--patches', default=os.path.join(HERE, '..', 'patches'))
    ap.add_argument('--out', help='local output directory (default: FreePlay-build/<model>)')
    a = ap.parse_args()

    bundled = os.path.realpath(a.patches) == os.path.realpath(os.path.join(HERE, '..', 'patches'))
    if bundled:
        print('Bundled patches build FreePlay 1.0.2. For Jam J18 see docs/DEVELOPING.md.')
    data = open(a.ppf, 'rb').read()
    if zipfile.is_zipfile(a.ppf):   # Polyend's download: the .ppf inside (not macOS's __MACOSX / ._ copies)
        z = zipfile.ZipFile(a.ppf)
        names = [n for n in z.namelist() if n.lower().endswith('.ppf') and '__MACOSX/' not in n
                 and not os.path.basename(n).startswith('._')]
        if not names:
            print('No .ppf file in that zip.')
            return 1
        data = z.read(names[0])
    sha = hashlib.sha256(data).hexdigest()
    pkgs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(a.patches, '*.patch.json')))]
    match = [p for p in pkgs if p['input_sha256'] == sha]
    if not match:
        print(f'Unknown input (SHA-256 {sha}).')
        print('Supported official files:')
        for p in pkgs:
            print(f"  {p['input']}  ({p['device']})  SHA-256 {p['input_sha256']}")
        return 1
    pkg = match[0]
    if bundled and LEGACY_OUTPUTS.get(pkg['output']) != pkg['output_sha256']:
        print('Unexpected bundled version. Use --patches with a separate directory for custom patches.')
        return 1
    stock = PPF(text=data)
    out = stock.patched({int(k, 16): bytes.fromhex(v) for k, v in pkg['patches'].items()})
    for ap_ in pkg['appends']:
        out = out.appended(int(ap_['after'], 16), {int(k, 16): bytes.fromhex(v) for k, v in ap_['blobs'].items()})
    if out.sha256() != pkg['output_sha256']:
        print('The result does not match the tested build. Nothing written.')
        return 1
    sd = os.path.join(HERE, '..', 'sd')
    for n, h in pkg['sd'].items():
        f = os.path.join(sd, n)
        if not os.path.exists(f) or hashlib.sha256(open(f, 'rb').read()).hexdigest() != h:
            print(f'sd/{n} does not match the tested build. Nothing written.')
            return 1
    od = os.path.realpath(a.out or os.path.join('FreePlay-build', pkg['output'].split('_')[0]))
    if os.path.basename(od).lower() == 'firmware':
        print('Choose a local build directory outside the Firmware folder.')
        return 1
    os.makedirs(od, exist_ok=True)
    path = os.path.join(od, pkg['output'])
    for filename in os.listdir(od):
        if filename.lower().endswith('.ppf') and filename != pkg['output']:
            print('Another image is present. Choose a separate output directory.')
            return 1
    if os.path.lexists(path):
        if not os.path.isfile(path) or os.path.islink(path) or open(path, 'rb').read() != out.text:
            print('Refusing to overwrite an existing image. Choose a new output directory.')
            return 1
    else:
        # Remove only a file we created, including when close() reports a full disk.
        f = open(path, 'xb')
        try:
            with f:
                f.write(out.text)
        except BaseException:
            os.unlink(path)
            raise
    print(f"Wrote {path}")
    print(f"  {pkg['device']}, SHA-256 {pkg['output_sha256']} (identical to the tested build)")
    if pkg['sd']:   # (a version with SD card files; 1.0 needs none)
        os.makedirs(os.path.join(od, 'FreePlay'), exist_ok=True)
        for n in pkg['sd']:
            shutil.copyfile(os.path.join(sd, n), os.path.join(od, 'FreePlay', n))
        print(f"Wrote {os.path.join(od, 'FreePlay')} ({', '.join(pkg['sd'])}): copy its files to /FreePlay on the SD card.")
    print('Use an empty /Firmware folder on a test card and keep the official file on a separate recovery card.')
    print('See the device manual before using Settings > Firmware > Update Firmware.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
