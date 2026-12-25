#!/usr/bin/env python3
"""Render one-shots from a local play-envyu checkout (tested at f82b95f).

python3 cfw/tools/ds_kit.py /path/to/play-envyu kit.zip [--seed 42]
Only the host needs a C compiler. The WAVs are ordinary PCM with no DS metadata.
"""
import argparse
import array
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
import zipfile

MODELS = ('Kick', 'Kick2', 'Snare', 'Snare2', 'Hat', 'Clap', 'Tom', 'Cowbell')
RENDER = r"""
#include <stdio.h>
#include <stdlib.h>
#include "ds_play.h"
#include "ds_edit.h"
uint8_t *ds_host_base;
int main(int argc, char **argv) {
    if (argc != 4) return 1;
    const unsigned models[] = {DS_KICK, DS_KICK2, DS_SNARE, DS_SNARE2, DS_HAT, DS_CLAP, DS_TOM, DS_COWBELL};
    unsigned id = atoi(argv[1]), amount = atoi(argv[2]);
    uint32_t seed = strtoul(argv[3], NULL, 10);
    if (id >= sizeof(models) / sizeof(*models)) return 1;
    ds_par_t p = {0};
    ds_defaults(models[id], &p);
    if (amount) ds_edit_mutate(&p, seed, amount);
    ds_voice_t v;
    ds_init(&v, seed);
    ds_trigger(&v, &p);
    float tmp[DS_BLOCK];
    int16_t out[DS_BLOCK];
    for (unsigned i = 0; i < 8 * 44100 / DS_BLOCK; ++i) {
        int more = ds_render(&v, &p, tmp, out, DS_BLOCK);
        if (fwrite(out, sizeof(*out), DS_BLOCK, stdout) != DS_BLOCK) return 1;
        if (!more) return 0;
    }
    return 2;
}
"""


def render(exe, model, amount, seed):
    data = subprocess.check_output([exe, str(model), str(amount), str(seed)])
    samples = array.array('h', data)
    peak = max(map(abs, samples))
    if not peak:
        raise ValueError(f'Silent render for {MODELS[model]}')
    # Leave room to mix the hits and taper the last 2 ms of the voice.
    gain = min(1.0, 24000 / peak)
    for i, sample in enumerate(samples):
        samples[i] = round(sample * gain * min(1, (len(samples) - i - 1) / 88))
    if sys.byteorder == 'big':
        samples.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setparams((1, 2, 44100, 0, 'NONE', ''))
        wav.writeframes(samples.tobytes())
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('envyu', type=Path, help='local checkout of play-envyu')
    parser.add_argument('output', type=Path, help='new zip file')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    fw = args.envyu.resolve() / 'fw'
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / 'render'
        src = Path(tmp) / 'host.c'
        src.write_text(RENDER)
        subprocess.run([os.environ.get('HOST_CC', 'cc'), '-std=gnu11', '-O2', '-DHOST_TEST',
                        '-I', fw, src, fw / 'ds.c', fw / 'ds_edit.c', fw / 'ds_play.c', '-lm', '-o', exe],
                       check=True)
        files = {}
        for variant, amount in enumerate((0, 60, 160)):
            for i, name in enumerate(MODELS):
                seed = (args.seed + 101 * i + 1021 * variant) & 0xffffffff
                path = f'Samples/DS Jam/{i+1:02d} {name} {"ABC"[variant]}.wav'
                files[path] = render(exe, i, amount, seed)
        files['Credits/play-envyu.txt'] = (fw.parent / 'LICENSE').read_bytes()
        files['Credits/NOTICE_DS.md'] = (fw / 'NOTICE_DS.md').read_bytes()
        with zipfile.ZipFile(args.output, 'x') as out:
            for name, data in files.items():
                entry = zipfile.ZipInfo(name)
                entry.create_system = 3  # Unix file mode
                entry.external_attr = 0o100644 << 16
                out.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)


if __name__ == '__main__':
    main()
