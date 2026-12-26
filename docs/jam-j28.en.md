# J28 · Shorten the next MIDI notes in Perform

[Guide](../README.md) · [Note Length](jam-gestures.en.md#check-the-target-before-turning-length) · [Cycles](jam-j14.en.md)

**Separate emulator prototype.** The current [C03 build](jam-j62.en.md) and public J19 release have no temporary gate. Hold the lower left key to play the next notes on one MIDI row at half their usual length. The notes return to their current length when you release the key. An attack that has already started keeps its scheduled end.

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

## Test status

These Play+ captures show the earlier Perform screens and an experimental gate. They help identify the correct page. The first Jack timing check missed its tolerance. A 67-tick note lasted 46 audio blocks against a continuous estimate of 48.09. In a later Play RT run, a second track with the same length written explicitly gave the same 46 blocks. The combined build still needs a check of both tracks, Stop, screen wake and a return to Vary on each target.

The feature remains experimental. Hardware timing, internal synth response and listening checks are outstanding. [Send a test report](TESTING.md#send-a-test-report).
