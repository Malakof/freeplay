# Developing FreePlay

How to build it, test it and add to it. You'll need to be comfortable with C and a command line, but you don't need any special hardware to start: a virtual Play runs on your computer.

## What's where

| Path | What it is |
|---|---|
| `cfw/src/` | The firmware code, in C. This is where features live. |
| `cfw/targets/` | One folder per firmware version: addresses (`symbols.ld`), offsets (`target.h`) and where each hook goes (`target.json`). |
| `cfw/tools/` | The build: linker, HEX patcher, verifier, disassembler and function matcher. |
| `cfw/vdev/` | The virtual Play. It boots the real firmware in an emulator. |
| `cfw/tests/` | Tests that drive the virtual Play through its own button and pad handlers. |
| `cfw/presets/` | The CC preset list and its source of truth. |
| `patches/` | Original FreePlay 1.0.2 packages in a Git clone only. Jam source archives exclude them. See [NOTICE](../NOTICE.md) for asset provenance. |
| `patcher/` | The Python patcher and the browser patcher. |
| `index.html` | Project overview. The legacy installer lives in `install.html`. |

## Keep the presentation in sync

For each shipped roadmap item, add its identifier to the relevant topic in `index.html`, for example `<dt data-lots="J63 J75">`. The catalogue search accepts these identifiers as well as words. Keep the original Randomize list separate from the Jam modes in the Randomize group.

Run `python3 site/tools/check_catalog.py` from the repository root. It compares identifiers with the campaign table and the combined mode names with `cfw/src/rnd.c`. Read the descriptions and check their links separately. Verify search, All, direct group links and the instrument tour at phone and desktop widths before publishing.

## Setting up

You need Python 3.8 or newer and `clang`. On a Mac, `clang` comes with the Xcode command line tools.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

For virtual SD cards, the emulator uses `mtools` and `mkfs.fat` when available. It falls back to the bundled [Python FAT32 implementation](../cfw/vdev/pyfat.py).

Download the official firmware from Polyend and put the files here. Git ignores them, so they can't be committed by accident:

```
PlayPlus_v1.3.0.ppf
stock_firmware/PolyendPlay_v1.6.0.ppf
```

## Play+ first hardware test

Use the `jam-c25-test.1` source archive in a clean directory. Follow [Setting up](#setting-up) and supply only your own official Play+ 1.3.0 input. This path prepares a private kit without accessing any card. The site and browser patcher cannot build Jam.

```sh
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/c25/playplus-1.3.0
python3 cfw/tools/jam_kit.py cfw/build/c25/playplus-1.3.0 --version C25 --name PlayPlus-C25-Test1
(cd cfw/build/PlayPlus-C25-Test1 && shasum -a 256 -c SHA256SUMS)
```

The kit generator requires exact reference hashes and a passing build report. It refuses to overwrite an existing folder or ZIP. A different compiler may produce different bytes. Stop if the build or verification fails. Read [the complete procedure](jam-c25-install.en.md) before preparing recovery. Keep the ZIP, reports and both images private. Keep any earlier kits in their own folders. Only Play+ is in scope for the first hardware test.

### Reproduce the C25 checks

With the Play+ build above and your own official Play 1.6.0 input in the location listed by the original Play target, run these commands from the same shell. The second image contains both original Play profiles for emulation.

```sh
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/c25/play-1.6.0-k66
python3 cfw/tests/test_jam_slicer_held.py cfw/build/c25
python3 cfw/tests/test_j34_beat.py cfw/build/c25
python3 cfw/tests/test_j35_preview.py cfw/build/c25
python3 cfw/tests/test_j36_stream.py cfw/build/c25
python3 cfw/tests/test_j36_pump.py cfw/build/c25
python3 cfw/tests/test_j42_voices.py cfw/build/c25
python3 cfw/tests/test_j60_reset.py cfw/build/c25
python3 cfw/tests/test_j80_presence.py cfw/build/c25 --all-notes
```

For panel tests, give each image, profile and scenario its own fresh `VPLAY_DIR`. The [busy display test](../cfw/tests/vdev_busy.py) changes the instruction budget and injects input events. It cannot measure physical key response. Run [tool tests](../cfw/tests/test_tools.py) with Clang and ld.lld available for the independent linker check. The ELF comparison no longer needs llvm-objcopy.

For a direct comparison, keep the C24 builds at `cfw/build/c24` in the same workspace. Use the C25 test scripts for both versions. The panel test requires a fresh, separate virtual card directory for each run.

```sh
python3 cfw/tests/test_j36_pump.py cfw/build/c24 cfw/build/c25
python3 cfw/tests/test_j36_pump.py --extended cfw/build/c24 cfw/build/c25
python3 cfw/tests/test_j36_cost.py cfw/build/c24 cfw/build/c25
for rev in c24 c25
do
  dir="$(mktemp -d)"
  VPLAY_DIR="$dir" VPLAY_PROFILE=playplus-1.3.0 python3 cfw/tests/vdev_slicer.py "cfw/build/$rev/playplus-1.3.0/PlayPlus_FreePlay.ppf" --mixed --out "$dir"
done
```

C24 should fail the two Slicer assignments and the final Undo check. Run each panel command separately if the shell exits on a failed check. See [streaming measurements](jam-j36.en.md#c25-streaming) for the limits of the synthetic workload.

### Earlier C24 Test 1

Use the [tagged C24 instructions](https://github.com/Malakof/freeplay/blob/jam-c24-test.1/docs/DEVELOPING.md#play-first-hardware-test) and [C24 digests](jam-c24-install.en.md) to reproduce that kit.

### Earlier C23 Test 1

Use the [tagged C23 instructions](https://github.com/Malakof/freeplay/blob/jam-c23-test.1/docs/DEVELOPING.md#play-first-hardware-test) and [C23 digests](jam-c23-install.en.md) to reproduce that kit.

## C23 source preview

Use the `jam-c23-preview.1` source archive or check out that tag in a fresh directory. It includes the [C23 firmware source](https://github.com/Malakof/freeplay/tree/9556d24b3baf087e4cb81cd164a64365fdb26e5a) and the updated Fill and Jam menu tests. Follow [Setting up](#setting-up) with your own official files. Keep both inputs and outputs private. Use only the emulator. These commands start in the repository root.

```sh
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/c23/playplus-1.3.0
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/c23/play-1.6.0-k66
python3 cfw/tests/test_j34_beat.py cfw/build/c23
python3 cfw/tests/test_j37_loop.py cfw/build/c23
python3 cfw/tests/test_j49_usb.py cfw/build/c23
python3 cfw/tests/test_j54_half.py cfw/build/c23
python3 cfw/tests/test_j68_wander.py cfw/build/c23
python3 cfw/tests/test_j35_preview.py cfw/build/c23
python3 cfw/tests/test_j44_recovery.py cfw/build/c23
python3 cfw/tests/test_j42_voices.py cfw/build/c23
```

The second image contains both original Play profiles. Keep the link maps with the images and compare the build reports with the [C23 results](jam-campagne.en.md#c23). The direct tests above cover the Beat detector, settings recovery and MIDI note releases. For virtual panel checks, follow [Testing](#testing). Each image and profile needs its own fresh boot. Use a separate virtual card for each test. Keep copies of both the project and its workspace before testing another version.

## C22 source preview

Use the `jam-c22-preview.1` source archive or check out that tag in a fresh directory. Follow [Setting up](#setting-up) with your own official files. Keep both inputs and outputs private. Use only the emulator. These commands start in the repository root.

```sh
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/c22/playplus-1.3.0
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/c22/play-1.6.0-k66
python3 cfw/tests/test_j35_preview.py cfw/build/c22
python3 cfw/tests/test_j44_recovery.py cfw/build/c22
python3 cfw/tests/test_j42_voices.py cfw/build/c22
```

The second image contains both original Play profiles. Keep the link maps with the images and compare the build reports with the [C22 results](jam-campagne.en.md#c22). The direct tests above cover the Beat detector, settings recovery and MIDI note releases. For virtual panel checks, follow [Testing](#testing). Each image and profile needs its own fresh boot. Use a separate virtual card for each test. Keep copies of both the project and its workspace before testing another version.

## C18 source preview

Use a fresh checkout of `jam-c18-preview.1` or the matching source archive and follow [Setting up](#setting-up). Supply your own official inputs locally. Keep all generated files private and use only the emulator. No hardware installation is supported for this preview. Run the following commands from the repository root. See [Testing](#testing) for a virtual panel example.

```sh
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/c18/playplus-1.3.0
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/c18/play-1.6.0-k66
python3 cfw/tests/test_j33_thresholds.py cfw/build/c18
python3 cfw/tests/test_j48_meters.py cfw/build/c18
```

The second build contains both original Play profiles. Keep the link maps with the local files and compare the build reports with the [C18 results](jam-campagne.en.md#c18). Give each profile, image and panel test a separate virtual card and boot snapshot. Never reuse a snapshot from another revision. The following J19 instructions reproduce the older public beta.

## Building

Use the [J19 Beta 1 sources](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) or check out `jam-j19-beta.1` in a clean clone of `Malakof/freeplay` to reproduce the [reference hashes](jam-j19.en.md#reproduce-the-checks). You can build either target independently. From the repository root, activate the environment and run the command for your device.

```sh
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/j19-plus
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/j19-play
```

The second command builds a **universal original Play** file with both RT and K66 images. Do not mix the files across models. Preserve all link maps beside the image for [emulated tests and extended MIDI runs](jam-j19.en.md). Use a new virtual card and snapshot directory per board, image and suite. The [Play+ kit instructions](jam-j19-install.en.md) cover recovery precautions.

J19 checks the five stock fonts and Inter with the linked ARM decoder even with `--no-verify`. Install the emulator dependencies first. The kit generator only accepts the documented Play+ digest and matching report. Run `python3 cfw/tools/jam_kit.py cfw/build/j19-plus` to assemble a new local kit. Keep it private.

To build both devices in one run with both stock files present, use the following command.

```
CC=clang .venv/bin/python cfw/build_all.py
```

Your files land in `cfw/release/`, each with a `.md` report listing every changed byte, every hook and the verification results. Builds from Apple's clang and other clang versions may differ in their bytes. That's expected. The bundled legacy installer and patcher have their own pinned output digests. Keep local builds separate.

The build fails on purpose when something doesn't add up: a hook whose stock value isn't what it should be, a changed byte outside the expected areas, or a value in the code that looks like an address but doesn't match a known symbol.

## How a feature gets in

FreePlay doesn't replace the firmware. It adds code and redirects a few things to it:

- **Hooks.** A hook swaps one pointer in a table in the official firmware, or retargets one function call, so the firmware calls FreePlay's code. That code usually calls the original function too. They're all listed in `target.json`.
- **The cave.** A run of unused space inside the official image. All hook targets live here, so a hook always lands on code that exists.
- **The ext region.** New HEX records after the end of the image. Most features live here. The cave checks a header and a checksum (`cfw_ext_ok()`) before calling anything in it, so if an updater ever dropped those records, the device would fall back to stock behaviour and wouldn't crash.
- **Scratch RAM.** `cfw_ram` is a small unused RAM window of 256 bytes, with a 168-byte `cfw_state` in the J19 release. Keep the final four bytes free for the K66 guard and check layout offsets before changing it. Larger state has separate allocations and board-specific limits. See the [J19 memory measurements](jam-j19.en.md#memory).

There are no writable sections and no libc. Avoid struct assignment, because the compiler turns it into a `memcpy` call that doesn't exist. `switch` statements can generate jump tables the verifier can't size. If the build complains, write it as `if` chains or a lookup table.

## Adding a screen

A panel is a stock display widget with its vtable replaced, so the firmware handles caching and drawing it into the frame. `cfw/src/slicer.c` is the best example to copy. It has:

- a `tick` function that runs in the main loop and asks for a redraw when something changed,
- a `render` function that writes an EVE display list,
- an `input` function that returns 1 for every event it uses.

Two things to watch for. The menu screen's update function doesn't run every pass, so drive redraws from your tick. And the display only draws a new frame when a widget changes, so closing a panel needs a redraw of whatever's under it, or a ghost of it stays on screen.

The audio path runs in an interrupt. Code called from `cfw_reader_gain` and `cfw_tgt_note` has to be quick and can't touch the file system or allocate memory.

## Testing

Each test boots a firmware image on the virtual Play and presses the real buttons. A test needs the image's `link.map` next to it, so copy both to a folder first:

```
mkdir -p /tmp/fp && cp cfw/build/playplus-1.3.0/*.ppf /tmp/fp/img.ppf && cp cfw/build/playplus-1.3.0/link.map /tmp/fp/
VPLAY_DIR=/tmp/fp .venv/bin/python cfw/tests/vdev_slicer.py /tmp/fp/img.ppf
```

The first run has to boot the firmware, which takes about 10 minutes. After that, it starts from a snapshot. Use a fresh `VPLAY_DIR` for a new image, since a test can leave files on its virtual card.

`VPLAY_PROFILE` picks the board: the Play+ by default, `play-1.6.0-rt` for the RT Play (the default for a file with an RT image), `play-1.6.0-k66` for the K66 Play (`cfw/vdev/periph_k66.py` and `k66dev.py` model its peripherals and display chips). The universal `PolyendPlay_FreePlay.ppf` boots on both original-Play profiles; each takes its own half. On the K66, `vdev_slice` and `vdev_sliceview` skip themselves, because there's no in-image fallback to test.

`cfw/tests/latency.py <ppf> <boot.snap>` counts the CPU instructions from an input (knob, pad, Menu, encoder) to the screen frame and the pad-LED transfer that show it, plus the bytes sent to the display chip. It compares builds; it isn't a stopwatch for the hardware.

`cfw/tests/run_all.py <work dir>` runs every suite on each board's image, a few at a time (`--boards`, `--only`, `--skip` narrow it down). The main ones:

| Test | Covers |
|---|---|
| `vdev_slicer`, `vdev_startend` | The Slicer, Sample Start / End editor |
| `vdev_mod` | Playheads, Sustain / Release, LFOs, Matrix, live knob pages, CC presets |
| `vdev_pages`, `vdev_shift`, `vdev_decimate`, `vdev_drivetype` | Knob pages, Shift keys, Bit Depth, Overdrive types |
| `vdev_chance`, `vdev_chance_deep`, `vdev_trigless` | Chance pairs, lock trigs |
| `vdev_fill`, `vdev_rnd`, `vdev_scale`, `vdev_iso` | Fill and Randomize types, scale per track, isometric keyboard |
| `vdev_midifx`, `vdev_midiviews` | Arp and Echo, MIDI knob pages |
| `vdev_synthed`, `vdev_patchedit`, `vdev_patchsw`, `vdev_synthrand` | Play+ synths |
| `vdev_browser`, `vdev_smpview`, `vdev_colors`, `vdev_tcol`, `vdev_patcol` | File browser, Sample Pool, colours |
| `vdev_stream`, `vdev_streamplay` | Long samples from the card |
| `vdev_usbaudio` | USB audio |
| `vdev_chrome`, `vdev_screen`, `vdev_perform` | Top bar, screensaver, settings, Perform and the mixer |
| `vdev_svfclick`, `vdev_reverb` | The filter and the reverb without clicks |
| `vdev_stockaudio`, `vdev_stockmidi`, `vdev_stockfiles`, `vdev_stockleds` | The official firmware's sound, MIDI, saved files and pad lights, unchanged where FreePlay isn't meant to change them |
| `vdev_menutree` | Walks every menu in stock and FreePlay and compares them. Rows you add need whitelisting here. |
| `vdev_slice`, `vdev_sliceview`, `vdev_export` | The older Slice panel, used only if the ext region is missing. These tests can't reach it in a normal build, so they're not part of a normal run. Other tests borrow their helpers. |

`vdev_stress` isn't part of a normal run either: it drives the device at random for as long as you like, and checks it never hangs.

What the virtual Play **can't** tell you: real CPU load, audible problems like zipper noise, how pads and the screen really look, and anything about the physical knobs. It runs instructions, not cycles. Test on hardware before you trust something that touches audio.

**A faster loop:** while you're working, build only your target and run only the test you need:

```python
import sys; sys.path.insert(0, 'cfw/tools')
import build
build.build('cfw/targets/playplus-1.3.0/target.json')
```

## Updating the CC presets

Presets live in `cfw/presets/cc_presets.csv`. To regenerate `cfw/src/ccpresets.h`, clone [MIDI Guide](https://github.com/pencilresearch/midi) and run this. It refuses any line whose CC number and parameter name aren't in that device's file:

```
python3 cfw/tools/gen_cc_presets.py path/to/midi
```

## Porting to another firmware version

Most functions in a new firmware are the same as in an old one, apart from addresses. `cfw/tools/sigmatch.py` finds a function from one image in another by its masked bytes. Make a new `cfw/targets/` folder, fill in `symbols.ld` and `target.h`, and let the build tell you what doesn't match. Field offsets can change between versions, even when the code looks the same, so check them. The sample reader's are a good example: they differ between the Play+ and the Play.

## Testing a local patch

The hosted browser installer and default command-line patcher use the original 1.0.2 packages. In a Jam source archive, use the explicit build directory below. To test a different patch, use a separate directory and explicitly select it. For example, after a Play+ build, run these commands from the repository root.

```sh
scratch=$(mktemp -d)
python3 patcher/freeplay_patch.py PlayPlus_v1.3.0.ppf --patches cfw/build/j19-plus --out "$scratch"
cmp "$scratch/PlayPlus_FreePlay.ppf" cfw/build/j19-plus/PlayPlus_FreePlay.ppf
```

Keep official inputs, generated firmware, SD images, snapshots, local kits and user projects private. The [licence inventory](../NOTICE.md) identifies source and data exceptions. A maintenance release would need to update the installer labels, package pins, local files, licence bundle and hardware test record together.
