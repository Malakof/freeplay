# Beat Slicer for Play and Play+

[C25 results](jam-campagne.en.md#c25) · [Beat on Play RT and K66](jam-j35b.en.md) · [Play+ BeatRAM imports](jam-j34.en.md#two-seconds-of-stereo-on-play)

**C25.** Use a short resident mono sample on original Play in emulation. Play+ can also analyse stereo. A fresh qualifying BeatRAM import can extend its range. The screenshots and historical B1 checks below describe the original Play+ prototype.

## Try it on the virtual Play+

1. Load a short sample and give a sample track at least one trig. Beat analyses the sample of the first active trig. Play the track once so the voice is ready for pad audition.
2. Open **Sample Start / End**. Hold Shift, press the upper left key for **ENGINE**, turn the encoder to **Slice**, release Shift and press Back to unlatch ENGINE.
3. With **SLICES** selected, tap that key again. **BEAT PREVIEW** shows a temporary list. Turn the encoder or Sample Start knob for sensitivity 1–16. Higher levels retain quieter attacks. Shift and encoder zoom the waveform. The lit pads select and audition the proposed slices.
4. **CANCEL** or **Back** discards the proposal. **APPLY** replaces the track's cut list, including any manual cuts. In Jam, use [Shift + Back in CUT](jam-j32.en.md) to restore the previous cuts before leaving or editing again. It becomes available when the detector has a usable result and at least 500 ms have passed since opening. This protects against a quick double tap.
5. After APPLY the editor selects **CUT**. The next encoder movement fine-tunes one cut. Press **SLICES** to return to the count control, where turning the encoder creates equal divisions. As in FreePlay, manually moving a cut also updates existing trigs matching its old boundaries.
6. APPLY leaves the sequencer untouched. Use **Shift + lower left key** for **PLACE**, choose the placement method and click the encoder to write steps. Back cancels the placement plan.

| Open Beat from SLICES | Preview the eight detected slices |
|---|---|
| [![SLICES with the Beat prompt](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/slices.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/slices.png) | [![Beat preview at sensitivity 8](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/attacks.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/attacks.png) |
| **No usable internal cuts** | **Sample over the analysis limit** |
| [![Low sensitivity, no hits](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/low.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/low.png) | [![Sample too long](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/stream.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/stream.png) |

These are display captures from the virtual device. A silent sample or an overly high threshold leaves APPLY hidden and the preview pads dark. Try raising sensitivity or cancelling. Pad audition requires that the track's voice last played this sample.

After applying, the fourth cut in this test is selected at 457 ms. Press the upper key once to return to SLICES. Turning there replaces the detected plan with equal divisions.

[![CUT selected after APPLY](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/applied.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/applied.png)

## Scope and limits

- The detector uses the attack envelope and the 16 sensitivity thresholds from [play-envyu f82b95f](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/slview.c#L306-L402). The first slice starts at zero. Up to 31 internal cuts are retained in time order, strongest first when capacity is reached. The normal manual editor still supports up to 64 slices.
- The PCM data must be fully resident and smaller than 256 KiB as 16-bit audio. At 44.1 kHz that allows up to 65,535 stereo frames (about 1.49 s) or 131,071 mono frames (about 2.97 s). A two-second stereo loop at that rate exceeds the limit. The regular FreePlay slicer remains available on longer samples.
- The scan runs on UI passes, outside the audio interrupt. It advances by at most 2,284 new frames per pass at supported rates, with bounded local lookback to refine transients. It checks the current track, sample index, data pointers, rate, channels, length and residency before using the proposal. Neither the detector nor its scratch state writes to the SD card.
- Mono uses the pool's duplicated channel pointer. Stereo onset strength and the small-sample waveform use both channels, including right-only and anti-phase hits. Grouping uses refined onset positions and an approximately 25 ms minimum spacing. This detects attacks, with no tempo or beat-grid inference.
- No new firmware hook, flash region or project field was introduced. The Play+ target uses `-fomit-frame-pointer` across its C build for space. The tested host compiler is Apple Clang 17. This changes code generation beyond the slicer, so hardware validation of the upstream release does not carry over.
- Separate [MIDI and ARP findings](jam-playplus.en.md) are reported upstream. Prototype MIDI fixes are separate from B1.

## Historical checks for B1

The compiler and offline verifier accepted the Play+ image on Apple Clang 17. The source build and the local patcher produced identical files from the same official input. The verified image contained 101,974 records with valid checksums, all within the application interval from `0x60030000` through `0x601b3aff`. The extension retained 1,808 bytes of padding. These checks cover file layout and emulated execution. They do not exercise a physical updater.

The B1 build's SHA-256 is `125a0cd69387ab6a645ab214cc64aa0c820d9b5a11d8cd57c5a28f417a9b3ddb`. The virtual UI run uses the same application with the preceding source build ID. The last source change preserved the original Play code generation. Rebuilding with the UI run's build ID reproduced its entire file byte for byte. The default rebuild differs only in the four ID bytes and their line checksum.

For the original Play targets, the compiled text sections of the shared slicer, streaming and waveform modules were compared to upstream using each processor's flags. Those sections matched. No original Play image was installed or qualified.

Related bug reports include the [missing symbol export on public checkouts](https://github.com/sloppyjoo/freeplay/issues/4), the [right-only waveform](https://github.com/sloppyjoo/freeplay/issues/6), the [Apple Clang reverb slot limit](https://github.com/sloppyjoo/freeplay/issues/8) and [Beat window boundaries](https://github.com/envyuu/play-envyu/issues/5).

## Test the current version locally

Follow the [development prerequisites](DEVELOPING.md), including the virtual environment and your own official `PlayPlus_v1.3.0.ppf` at the repository root. The build checks the input digest. From the repository root on macOS, with that environment active, run the following.

```sh
clang -std=c11 -O1 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -fno-sanitize-recover=all -Icfw/src cfw/src/beat.c cfw/tests/beat_test.c -o /tmp/freeplay-beat-test
/tmp/freeplay-beat-test

out=cfw/build/playplus-1.3.0
CFW_RELEASE=1 CC=clang python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$out"
export VPLAY_PROFILE=playplus-1.3.0
work=$(mktemp -d)
image="$out/PlayPlus_FreePlay.ppf"
VPLAY_DIR="$work/stereo" python3 cfw/tests/vdev_beat.py "$image"
VPLAY_DIR="$work/mono" python3 cfw/tests/vdev_beat.py "$image" --mono
for suite in slicer safestart fwpage midifx chance reverb
do
  VPLAY_DIR="$work/$suite" python3 "cfw/tests/vdev_$suite.py" "$image" || break
done
```

The tests use generated PCM transients, real firmware button inputs and a virtual SD card. The detector tests check sensitivity ordering, onset spacing, boundary conditions, stereo and capacity. The device tests check display labels, pads, voice-reader boundaries, cancellation, placement and saved cut data. The safe-start test omits the extension from the virtual image. It cannot validate physical flashing or recovery.

For C25, read the [Play+ test and recovery precautions](jam-c25-install.en.md). The [J19 test limits](jam-j19.en.md) describe the earlier build.

Before considering hardware, review the [Play+ emergency procedure, section 11.4](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=237) and the [FreePlay recovery notes](../README.md#going-back-to-the-official-firmware). Keep a full SD backup and a separate recovery card containing only known-good official Play+ firmware in its Firmware folder. No test here establishes real-time headroom under full load, reliable physical controls, electrical stability or a guaranteed recovery.

## Edit held steps

Use a Slice track with sixteen equal slices and two occupied steps. Work on a copy with playback stopped.

1. Hold the first step, open Start / End and tap slice 3. Release the step. Leave the second step playing the whole sample.
2. With no steps held, tap slice 8. Return Home. Hold both steps and open Start / End. Turn the encoder one click right. The assigned hit advances to slice 4. The whole hit takes slice 8, whichever step comes first on the grid.
3. Release both steps. Return Home and press Shift + Back once to restore the previous pair. Inside the Slicer this shortcut restores cuts instead.
4. To check the first click separately, set two slices with the cut near the beginning. Select slice 1, return Home and hold a whole hit. Turn Sample Start one click right immediately. Expect TRIG and slice 1. Release, return Home and undo once to restore the whole hit. Repeat with a deliberate touch and pause before turning. Report any difference between the two gestures.

[Compare C24 and C25](jam-campagne.en.md#c25)
