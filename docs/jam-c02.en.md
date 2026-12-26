# FreePlay Jam C02 · Cycles, Slicer pins and Vary together

[Guide](../README.md) · [Beta progress](jam-roadmap.en.md#beta-progress) · [Test report](TESTING.md#send-a-test-report) · [Source e4061bc](https://github.com/Malakof/freeplay/tree/e4061bc03a478045b975bfc83f027169c45aa281)

**Development build for the emulator.** The current public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). Hardware, uninterrupted playback under load, recovery and listening checks remain open. Keep your original sets and work on a duplicate.

## Identify your build

<p><a href="../screens/jam/c02-version.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@16eddc48b5ad76de1980e6dc2f62507a2ec0b139/screens/jam/c02-version.png" width="50%" align="top" alt="Settings · Firmware · FreePlay Jam C02 on Play+" title="Photograph the second and third rows. This virtual Play+ shows FreePlay Jam C02 on 1.3.0 and Build 2097. The build number alone does not identify a Jam revision. Leave Update Firmware alone."></a></p>

The second line gives the Jam revision and base version. Include both and the build number in [a test report](TESTING.md#send-a-test-report). A photo is enough if the controls stop responding.

## Try three ideas

| Goal | Exercise | Watch for |
|---|---|---|
| Move a bass part across the scale | [Choose a degree in Cycles](jam-j52.en.md) and listen through four passes. Play the keyboard over the sequence. | A live key keeps its original pitch. Check the first and last note of a recording. |
| Keep a kick while moving other slices | [Pin the original kick in PLACE](jam-j65.en.md). Reroll, then go Back to discard. | All uses of that same slice stay put. Check the sample and cut points if the source changes. |
| Compare the last two ideas | [Compare two Vary draws](jam-j79.en.md) at 100%. Save one, return home and try Undo and Redo. | Hold the lower-left button and turn once within 750 ms. A second movement can cancel a pending swap. |

**Before saving**, verify the target on screen. Back can leave Vary active. Bringing its amount to zero can help you listen to the original. Pressing Save at zero can still clear Redo. [Length and Vary precautions](jam-gestures.en.md) and [Repeat limits](jam-b2r.en.md) still apply.

## What was measured

The release configuration was rebuilt for Play+ 1.3.0, Play 1.6.0 RT and Play 1.6.0 K66. Both original Play targets share one package. Each boot used its own emulator profile and virtual card. The results here belong to the second C02 build.

| Profile | Boot and build checks | Matching object files | Bytes free in the appended region | First allocation check |
|---|---:|---:|---:|---|
| Play+ | 7/7 | 52 | 472 | 48,240 bytes left in the 64 KiB arena |
| Play RT | 7/7 | 47 | 508 | 48,328 bytes left in the 64 KiB arena |
| Play K66 | 9/9 | 50 | 7,368 | A separate 4,096-byte allocation succeeded |

The [allocation probe](../cfw/tests/vdev_steps_memory.py) takes one reading. Memory use can grow. K66 uses the stock allocator. The stack analysis paired 997, 930 and 922 sections respectively. The K66 guard objects account for 69 sections without paired frame data. Play+ has 122 bytes left in its names region. Measure interrupt load and stack peaks on the actual boards before claiming headroom.

- [Cycles](../cfw/tests/test_j52_degrees.py) passed 928 major-scale walks and the old styles on each profile. The [keyboard and Live Rec check](../cfw/tests/vdev_j52_keys.py) ran again with all three features present.
- [Shuffle](../cfw/tests/test_j65_pins.py) kept the unpinned reference across 50 rerolls per profile. [Vary followed by Shuffle](../cfw/tests/vdev_j65_pins.py) passed the two Undo and two Redo checks. Keep checking both orders during playback.
- [Vary](../cfw/tests/vdev_j79_previous.py) passed comparison and context changes in both banks. The [timing probe](../cfw/tests/vdev_j79_timing.py) accepted turns at 749 and 750 ms and rejected the turn at 751 ms. A separate [cross-check](../cfw/tests/vdev_j58_cross.py) covered the fourth degree pass.
- [Pulses](../cfw/tests/vdev_c01_pins.py) matched B2R across 72 cases including 1,272 stored step bodies. The 64 pin bits occupy eight bytes. The other 56 bytes remain reserved inside Jam.

## Holding a note while comparing variations

On each board profile, [two independent runs](../cfw/tests/vdev_j79_held.py) used the same MIDI row with Vary at 100%, Cycles and the Fall 3 contour. One run switched draws three times during long notes, the other kept the same draw. The Jack output contained 30 attacks and 30 matching releases in each run, 180 pairs in all. Each pair of runs matched in timing, channel and velocity. Nineteen pitches changed per profile. No held note was cut short. The note crossing Save had the same pitch in both draws. Eighteen more attacks followed Save.

Run the test once with no extra argument and once with `--sham`. Use a fresh virtual card for each run. These checks cover one MIDI channel. Eight simultaneous rows, USB and receivers on real hardware remain separate tests.

## Existing sets and reset

The [set checks](../cfw/tests/test_j44_sets.py) covered 11 project formats and 10 workspace formats per profile, including a factory load after Jam. Absent settings return to neutral values. Existing recognised values stay in place. These three prototypes use session state. New projects saved with Jam features may require Jam.

The saved modulation block stays at 2,376 bytes. The live block grows from 9,884 to 9,892 bytes, including 2,096 for Thin and 4,116 for Jam. The Slicer takes 912 bytes on Play+ and 664 on either Play. The boot display clears the RAM layout marker, and the layout check for version 19 discards the old page pointers. A new modulation block starts cleared. Old emulator memory snapshots must never be reused.

The first integration run exposed a test that read the TRG phase eight bytes too early. The second build checks offsets at compile time. The corrected probe observes the expected phase on all three profiles.

### Factory sets and panel checks

C02 opened 63 factory examples on virtual cards. Play+ passed 27, Play RT and Play K66 passed 18 each. The 24 targeted emulator scenarios per profile also passed, including Cycles, Vary, Slicer pins and their interactions. Each result matched its build and boot image. These results apply to C02 only.

## Outstanding tests

Complete the long MIDI and panel stress campaigns on C02. Check simultaneous routes, forced sample-pool contention, eight-row playback with Cycles and Line, and held notes across changes. Check listening, physical controls and recovery separately. A pass in one profile or on an earlier build cannot establish those results.
