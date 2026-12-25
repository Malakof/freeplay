# J1 · Playing with Call & Response

[Français](jam-j1.fr.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.en.md)

[Revision J1](https://github.com/Malakof/freeplay/tree/33ec72fdde344f2e27f33a63fc2377f086f465ba) brings **Call & Response** and two MIDI fixes to the Play+ running 1.3.0 and both versions of the original Play running 1.6.0. [Beat Slicer](beat-slicer.md) remains exclusive to the Play+. Testing used emulated firmware. No physical unit was flashed. The 1.0.2 installers in this repository do not include J1.

The figures below are for J1. [Revision J2](jam-j2.en.md) builds on J1 with pitch variations within a scale, note length variations, three arpeggiator patterns and a 1/2 rate.

| Choose a type | Listen to the response |
|---|---|
| [![Type on MIDI track 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/response.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/response.png) | [![Randomize at 100%](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/amount.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/amount.png) |

1. Program four or eight notes on a MIDI or sample track. **Reselect the track after entering the steps.** The values stay blank until you make a selection.
2. Open **Randomize**, select the **Type** row and turn the knob to **Call & Response**. On sample tracks, Start Scatter comes next.
3. Return to the top row and start playback. At 100% with eight notes, notes 5 through 7 copy the pitches of notes 1 through 3. Note 8 takes the pitch of note 4 and moves it by one or two degrees of the track’s scale. The rhythm, velocities and controller values stay in place.
4. Turn the amount back to 0% to hear the original phrase. Press **Save** in Randomize to keep what you hear. To undo, press **Back** to leave the page, then **Shift + Back**.

Each track gets its own response. The generator works through the selected steps in order, skipping rests, lock-only trigs and MIDI **No Note** steps. With five notes, the middle note stays the same. The percentage sets the chance of replacing each response note, including the last one. The random seed stays the same from preview to Apply. Near either end of the pitch range, the last note can move in the opposite direction. See [envyu’s original algorithm](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416).

**Playing a MIDI drum machine?** Each note number can trigger a different instrument. To keep the same drums, try varying velocity, chance or repeats instead of pitch.

## DS drums without a firmware change

The [desktop kit generator](../cfw/tools/ds_kit.py) uses the drum models and mutations from a local copy of [envyu DS](https://github.com/envyuu/play-envyu/tree/f82b95f/fw). You’ll need a C compiler and Python 3.

```sh
python3 cfw/tools/ds_kit.py ../play-envyu DS-Jam.zip --seed 42
```

Unzip the archive and copy the **DS Jam** folder into **Samples** on your SD card. Load the WAVs like any other samples. Each model produces three versions. A uses the original settings, B adds a slight mutation (60/255) and C adds a stronger one (160/255). The files are 16-bit mono at 44.1 kHz. Change the seed for new variations. Use a new archive name for each export.

A virtual Play+ running official firmware 1.3.0 loaded and played the first kick. The kit contains 24 sounds across Kick, Kick 2, Snare, Snare 2, Hat, Clap, Tom and Cowbell. The WAVs contain no DS preset headers. You can sequence, filter and slice them with the existing sample player. Model editing, on-device mutations, eight levels of Undo and synth modulation still need to be ported.

## MIDI fixes

- [FreePlay #5](https://github.com/sloppyjoo/freeplay/issues/5) · The arpeggiator display now stops drawing if you release the last note between the chord lookup and the read. An ARM test forces this timing. No crash has been reproduced on hardware.
- [FreePlay #7](https://github.com/sloppyjoo/freeplay/issues/7) · When the driver receives All Notes Off (CC123), it releases the arpeggio and active echoes for that port and channel, cancels pending repeats and forwards the original CC. The firmware masks interrupts while updating the queue, then restores the previous interrupt mask before sending messages to the drivers.

## Available space

These figures show the block FreePlay adds to each firmware image, in bytes, including its header. Each board has its own memory map. RAM and total flash capacity are separate measurements.

| Target | Block size | Used in J1 | Free |
|---|---:|---:|---:|
| Play+ 1.3.0 | 143,360 | 132,884 | **10,476** |
| Play 1.6.0 RT1062 | 65,536 | 56,672 | **8,864** |
| Play 1.6.0 K66 | 71,936 | 60,448 | **11,488** |

B1 left 1,808 bytes free on Play+. J1 moves the icons into space FreePlay reclaims by compressing fonts. The same layout works on Play RT. K66 already stored its icons there. The block limits stay the same. On Play+, the figures show the space left before padding the block to 140 KiB. The new Randomize type uses space reclaimed from the Auto Name lists elsewhere in flash.

To test the linker, three temporary builds included an extra 36 KiB (36,864 bytes, 4-byte alignment) in the font area. The block fit on all three profiles and was then removed. This test showed that constant data fits. Running a synth also requires processing code, voice memory and enough time to finish each audio block.

For reference, the ARM object files for the five envyu DS sources total 34,191 bytes on the Play+ M7 and 35,549 on the K66 M4 at `-Oz`, before linking and excluding the screen drawing code and LFO. The engine alone takes 17,490 and 18,250 bytes respectively. Its voice driver assumes the K66 sample player layout. Each board needs its own gain, envelope and buffer handling. The proposed next step is to render a preview in RAM in small batches, followed by a Mutate / Undo editor, asynchronous saving and a live engine test under load.

## Tests on emulated firmware

| Suite | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| ARM checks during the build | 7/7 | 7/7 | 9/9 |
| MIDI FX | 33/33 | 20/20 | 20/20 |
| Randomize, all types | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |

Two fallback checks apply only to boards with a separate extension. The tests drive the virtual panel through a sequence of button presses and knob turns, monitor the MIDI Jack driver and check per-track scales, pitch limits, preview, Apply and Undo. The extended Play+ MIDI FX suite also covers USB, internal synths and immediately retriggering the same pitch.

Play+ also passed 5/5 MIDI interrupt cases, 24/24 Beat tests, 12/12 MIDI view checks, 11/11 Firmware page checks and 2/2 startup checks with the extension missing. Both audio comparisons matched the official firmware exactly. Both MIDI comparisons passed with the same 24 note messages. The timing of the first CC123 sent by Stop differed by one audio block, within the test’s two-block tolerance.

The builds used Apple Clang 17 and local copies of the official firmware images. After [installing the dependencies](DEVELOPING.md), run these commands from the repository root. Use a separate test directory for each firmware image and profile.

```sh
export CC=clang CFW_RELEASE=1
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/jam-playplus
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/jam-play
python3 cfw/tests/midi_interrupt.py cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
VPLAY_PROFILE=playplus-1.3.0 VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_response.py cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
for profile in play-1.6.0-rt play-1.6.0-k66; do
    VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_response.py cfw/build/jam-play/PolyendPlay_FreePlay.ppf
done
```

**Still to check on hardware** · Latency under load, retriggering at the exact moment you press Stop, a slow SD card, long sessions and installing the firmware itself. Emulation cannot guarantee recovery after an interrupted update.
