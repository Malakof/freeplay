# J28 · Shorten the next MIDI notes in Perform

[Guide](../README.md) · [Note Length](jam-gestures.en.md#check-the-target-before-turning-length) · [Cycles](jam-j14.en.md)

**C04 emulator prototype.** The public J19 release has no temporary gate. Hold the lower left key to play the next notes on one MIDI row at half their usual length. The notes return to their current length when you release the key. An attack that has already started keeps its scheduled end.

## Find the empty preset card

1. On a copy of a pattern, choose the MIDI bank. Use a simple phrase with a gap between notes. Return home and enter **Perform** with the right soft key. In **Menu → Jam**, leave **Perform FX** on **Creative**.
2. With no pads or keys down, tap **Shift** once and release it. This clears your selection. Look for **PRESET** and **Not selected**. The second line refers to the preset. The top left corner still shows the track name after you select one.
3. Tap the rightmost pad in column 20 for **one** MIDI track. Check the name at the top. Start playback, release Play, then hold the **lower left key alone**. Look for **TEMP GATE** and **1/2**.
4. Turn the encoder to the right for shorter notes or left for longer ones. Release the key to finish. Each new hold starts at half length. At rest you can check the display before starting playback.

<p><a href="../screens/jam/j28-perform.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@81f783fb2163d748fe03a1e45fcf00c1dbab1689/screens/jam/j28-perform.png" width="50%" align="top" alt="Perform with the Note editor still visible" title="Perform is lit in orange but the previous Note and Length editor is still open. Wait for the empty preset card before trying a temporary gate. Avoid a double press that could reset note lengths."></a><a href="../screens/jam/j28-preset.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@81f783fb2163d748fe03a1e45fcf00c1dbab1689/screens/jam/j28-preset.png" width="50%" align="top" alt="Perform with no preset selected" title="On this Play+ trial, tapping Shift alone cleared the selection and displayed PRESET and Not selected. Select a single MIDI row again with its rightmost pad before holding the lower left key."></a></p>

<p><a href="../screens/jam/j28-gate.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@81f783fb2163d748fe03a1e45fcf00c1dbab1689/screens/jam/j28-gate.png" width="50%" align="top" alt="TEMP GATE at one half on MIDI 1" title="Hold the lower left key by itself. Each new hold starts at half length. The change applies to the next sequencer notes on MIDI 1. Release the key to resume the original lengths."></a></p>

| One hold | How long is a note of 135 ticks? |
|---|---:|
| 3/4 | 101 ticks |
| 1/2 | 67 ticks |
| 1/4 | 33 ticks |
| 1/8 | 16 ticks |

The reduction follows Cycles. Short first reduces 135 ticks to 67. A half hold reduces that to 33. Durations round down to a minimum of one tick. The other tracks keep playing at their own lengths, even on the same Jack channel.

## Return to the original length

- Release the lower left key. Stopping, leaving the page or changing the selection also ends the effect. After cancellation the encoder controls the current page immediately. Release the key before editing again.
- Entering Perform can leave the previous editor on screen. Check for the empty preset card before holding the key. Avoid Shift combinations and quick double presses on Note Length. They can clear the selection or reset an ordinary length.
- This gesture affects upcoming sequencer attacks. Keyboard input and generated Loop notes are outside its scope. It writes no steps or project settings and adds no Undo entry. Edit the base length on the ordinary Note Length page.

## C04 measurements

The [C04 source](https://github.com/Malakof/freeplay/commit/ed273b63ea3a15817005438e4393a1d649a94fd3) adds the gate to [C03](jam-j62.en.md). Use the [development kit notes](jam-c04-install.en.md) for version identification. Keep this build on your computer.

- The [linked tests](../cfw/tests/test_j28_gate.py) passed 980 cases per profile, including the interaction with Cycles. With the gate inactive, 7,800 results per profile matched C03. All 288 Fill decisions matched the expected result.
- The hold uses eight of the 56 reserved session bytes. The layout marker changes to 20 to reject stale session pointers after a restart. No setting is added to the 2,376-byte save block.
- The 149 rebuilt ARM objects matched the linked build. Compared with C03, flash use increases by 944 bytes on Play+, 1,028 on Play RT and 995 on Play K66. The append region has 224, 500 and 7,064 bytes free respectively. Placement still matters.
- The trigger frame stays at 56, 64 and 64 bytes. The Cycles parameter function stays at 16 on Play+ and grows from 16 to 24 on both Play targets. These are individual frames. Peak stack use and audio deadlines still require board measurements.
- An announced pattern change cancels the hold. If a new buffer arrives before the foreground code recognises it, the first attack can use the original trigger without Cycles. If the sequencer still presents the old context and pattern number, the gate can remain active until it sees the change. A lost release can leave the gate held. Stop and release the key before trying again.

In a separate test of 40 simulated attacks per profile, the same loop kept the half gate at 67 ticks. A change of active pattern number before the next attack restored 135 ticks. Stop during an attack preserved that note and restored the next. The order of real transport events still needs checking.

Recheck [both release orders with Shift](../cfw/tests/vdev_j28_gate.py), wake from sleep and [return to Vary](../cfw/tests/vdev_j28_vary.py) on the combined panel. A direct button test with a simulated screen checks routing only.

## Earlier panel observations

These Play+ captures show the earlier Perform screens and an experimental gate. They help identify the correct page. The first Jack timing check missed its tolerance. A 67-tick note lasted 46 audio blocks against a continuous estimate of 48.09. In a later Play RT run, a second track with the same length written explicitly gave the same 46 blocks. The combined build still needs a check of both tracks, Stop, screen wake and a return to Vary on each target.

The feature remains experimental. Hardware timing, internal synth response and listening checks are outstanding. [Send a test report](TESTING.md#send-a-test-report).
