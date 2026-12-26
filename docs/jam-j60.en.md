# FreePlay Jam · Four loops with Vary

[Guide](../README.md) · [Vary basics](jam-b02.en.md) · [Compare two draws](jam-j79.en.md)

## Try Vary Run

**C06 emulator build.** C05 and the public J19 release have no automatic rerolls. Hardware and listening checks are pending. **Vary Run** changes the preview after four loops of one track. The original pattern stays in place. You can listen to a draw for longer, stop on a favourite and write just that draw.

1. Choose one track with several different pitches and a steady rhythm. Set MIDI chords to Off. Select the track in column 20 and release the pad.
2. Touch **Randomize**. Press the lower left button, then turn the Randomize knob to **Vary**. Tap the upper left button and raise the amount to its hard stop. If **Vary A** or **Vary B** is visible, the two draws belong to [Previous](jam-j79.en.md). The message **Clear A/B at 0%** leaves both draws available. Finish comparing them first. Turn the amount all the way down and back up to leave the comparison on the chosen draw.
3. With the amount already at the stop, press the **lower left** button and keep it down. Add the **upper left** button. With both down, turn the **main encoder** one click clockwise. Release both, in either order. Finish within about 750 ms, before a long press. Check for **Vary Run**.
4. Start forward playback with the centre button. The first step of that track begins loop one. You should hear a new draw on loop five, then every four loops. Repeat adds notes within a loop. A draw can sound like its predecessor. If **Vary late** appears, the current draw plays for another loop before the next attempt.
5. To freeze, repeat the same two-button gesture and release both before the next boundary. Check that the lower row reads **Vary** again. Run keeps only the current draw. If the track has already changed, Previous cannot bring back the earlier one. The current preview keeps playing. **Save** alone during a run also freezes it.
6. To write the frozen pitches, release Save, stop playback, check that **Vary** is still showing at 100%, then press **Save** on its own. From home, use **Shift + Back** to undo and **Shift + Perform** to redo. Use **Save Project As** for a separate copy.

<p><a href="../screens/jam/j60-run.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-run.png" width="50%" align="top" alt="Vary Run armed on a sample track" title="At the upper stop, hold the lower left button, add the upper left and turn the main encoder one click clockwise. Vary Run prepares a new draw for loop five."></a><a href="../screens/jam/j60-frozen.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-frozen.png" width="50%" align="top" alt="Vary after freezing the current draw" title="Repeat the gesture to freeze the preview. The Run label disappears and the same draw continues playing. Saving is a separate action."></a></p>

<p><a href="../screens/jam/c06-midi-armed.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-midi-armed.png" width="50%" align="top" alt="MIDI 1 · Vary Run at 100%" title="On MIDI 1 at 240 BPM, Vary Run is armed. Press Play to count loops from the first step of the selected track. A single Save during Run freezes the current draw."></a><a href="../screens/jam/c06-midi-frozen.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-midi-frozen.png" width="50%" align="top" alt="MIDI 1 · Vary frozen at 100%" title="The lower row now says Vary. The amount is still 100% and the draw is frozen. Stop and press Save again to write it, or turn the amount to 0% to hear the original."></a></p>

**Order matters.** Upper then lower selects Type. A clockwise click there rerolls immediately. Upper alone plus a clockwise click at the hard stop is Previous. Keep Shift up and leave the Randomize knob alone while using the two-button gesture. Two clicks, a long press or a different control can cancel the gesture. A different edit returns you to manual control.

Stop, leaving the page, changing the target or turning the amount down ends the run. **Stop** can leave the current preview active. On C22, pressing **Back** in Vary also stops the preview and resets the amount to **0%**. To keep the current pitches, freeze the run and press **Save** again before leaving. Touching **Filter** also ended the preview in the test. On MIDI tracks the same knob opens **CC**. Turning the knob can edit the selected notes.

<p><a href="../screens/jam/j60-clear-pair.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-clear-pair.png" width="50%" align="top" alt="Clear A/B at 0% on MIDI 1" title="An A/B comparison already owns the two draws. The attempted start keeps both available. Choose a draw and lower the amount to zero before starting a run."></a><a href="../screens/jam/j60-late.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-late.png" width="50%" align="top" alt="Vary late on Play RT" title="The next draw missed its deadline in this delayed preparation test. The sequencer keeps playing the current draw for another loop before trying again."></a></p>

## Play four changes by hand

Select **Vary**, set the amount and return to **Type**. Start playback without arming a run.

1. Count four loops of that track.
2. After the last step of loop four and before the next downbeat, turn **Type** one more click clockwise. Let the new draw play for another four loops.
3. For the next change, press **Shift** first, then press **Save** and release both. Pressing **Save** first can write the current draw.
4. Repeat steps 2 and 3. You now have four changes. Each takes effect as soon as the preview updates. At fast tempos, allow time for both button presses before the next note.

Keep the current draw by leaving the controls alone. Use [Previous](jam-j79.en.md) at the upper stop to compare it with the preceding draw. Set the amount to **0%** to hear the original line and clear the pair.

## C17 panel checks

On all three virtual panels, Sample and MIDI each completed two automatic changes on a four-step pattern. The draw changed at the start of loop five and loop nine. After ten loops, touching Filter or CC stopped Run before the next change. The constant pattern, a stable draw after exit and the empty Undo log were checked through the first 52 step visits. The MIDI run also compared Jack pitches and paired the releases.

During playback, Save froze the preview across the next boundary. While stopped, the gesture also froze it. A separate stopped test returned to a displayed **0%** before the first automatic change, with steps, selection and Undo unchanged. The Sample check followed triggers and preview data without testing audible pitches. These checks do not cover every way of leaving [Vary](jam-c0r.en.md#boundaries). On C06, Back could leave a preview active.

## C06 checks

[Source revision](https://github.com/Malakof/freeplay/commit/e7655babb1b04f1390a55e7b4a800c081bdfe830) · [Private Play+ kit identification](jam-c06-install.en.md) · [Save at zero](jam-c0r.en.md)

All 36 targeted emulator checks passed across Play+ 1.3.0, Play 1.6.0 RT and Play 1.6.0 K66. Each used a fresh virtual session from the boot of its own image.

| Check | Runs | What was verified |
|---|---:|---|
| [Save and release](../cfw/tests/vdev_j60a_save.py) | 12 | Both banks, with and without a lost release. The freeze press did not write the draw. |
| [Redo at zero](../cfw/tests/vdev_j58_return.py) | 3 | A clockwise click while Save was down changed the preview to 1%. Turning back to 0% and pressing Save preserved Redo. |
| [Run and Save](../cfw/tests/vdev_j60a_run.py) | 6 | One bank per profile in playback. Save froze the draw across the boundary and the next Save after Stop wrote it. On the other bank a forced late update with transport stopped did not cause a write. |
| [Change target](../cfw/tests/vdev_j60a_target.py) | 12 | Changing tracks or requesting another pattern ended Run in both banks. The pattern test checks the request and exit only. |
| [Uninterrupted playback](../cfw/tests/vdev_j60a_wait.py) | 3 | Four steps per loop. Changes at visits 17 and 33. Leaving the page after visit 40 prevented another change through visit 52. |

The [project test](../cfw/tests/test_j61_load.py) checked New, Open with and without Jam data, and an exact 2,376-byte Save As block on every profile. Run and Save ownership live in memory only. The [warm restart test](../cfw/tests/test_j60_reset.py) rejected old state from layout 21 on all three profiles.

The Opus 5.6 xhigh review found that an earlier guard could mistake a menu for the editor. C06 now checks which editor is visible before accepting the gesture. The direct stack frame of the cycle visit grew from 16 to 32 bytes. Free append space is 192 bytes on Play+, 500 on Play RT and 6,560 on Play K66. Measure interrupt stack depth, timing, late updates and button releases on hardware. The sound and ease of the gesture still need a musician’s judgment.
