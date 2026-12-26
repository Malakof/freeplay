# FreePlay Jam · Length and Vary

[Guide](../README.md) · [Fill key and temporary Fill](jam-j63.en.md#try-a-temporary-fill) · [C23 controls](jam-roadmap.en.md#c23-controls) · [Screenshots](screenshots.md) · [Roadmap](jam-roadmap.en.md)

**Play+ 1.3.0 and Play 1.6.0 RT and K66.** Try these gestures on a copy of a project. The Length examples come from B2R. The Vary instructions follow [the current controls](jam-c0r.en.md).

## Check the target before turning Length

Select MIDI 1 in column 20. Touch **Volume** to open Velocity and press the lower left key **once** for Note Length. Check the track name. In the first picture, the two selected notes on steps 1 and 6 last 2.25 steps each.

<p><a href="../screens/jam/j28-length.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d263a0ff73ba8fac330fb2f40472038ebbea27f3/screens/jam/j28-length.png" width="33%" align="top" alt="MIDI 1 · length 2.25" title="The selected notes on MIDI 1 last 2.25 steps at velocity 93. Check the track name before turning the encoder. A Project heading would change the default for new notes."></a><a href="../screens/jam/j28-double.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d263a0ff73ba8fac330fb2f40472038ebbea27f3/screens/jam/j28-double.png" width="33%" align="top" alt="MIDI 1 · length reset to 1.00" title="Two quick presses of the lower left key reset both selected notes to one step in this test. Shift did not protect the notes. Check their length before saving."></a><a href="../screens/jam/j28-default.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d263a0ff73ba8fac330fb2f40472038ebbea27f3/screens/jam/j28-default.png" width="33%" align="top" alt="Project · length 1.25" title="After the selection disappears, the encoder edits the project default. A new note lasts 1.25 steps here even though the two existing notes still last 2.25 steps."></a></p>

- **Avoid a second quick press.** In the emulator, pressing the lower left key again with Shift just 165 ms after entering Length reset both notes from 135 to 60 ticks. The change happened before releasing Shift. Use Undo from the grid and check both notes if this happens.
- **Watch for Project.** Releasing Shift can clear all 64 selected positions, whichever key comes up first. In a separate test, turning one click after losing selection set the next note to 75 ticks. Both existing notes still lasted 135 ticks. Check the project default as well as the old notes.

The 126 emulated cases included a second track as a control. An explicit Shift hold event could retain the selection. Waiting alone did not guarantee that event. The timing on physical keys still needs measurement. Keep Shift with the lower left key available for ordinary edits.

## Compare four draws by hand

For the two most recent draws, try [Previous](jam-j79.en.md). From Home, Save stores a session. To write a draw, keep Vary open.

Select a single row in column 20. Touch **Randomize**, select **Type** with the lower left key and turn to **Vary**. Select the upper value and turn to 100%. For each new draw, return to **Type** and turn one click farther right. You can also hold **Shift first**, then press **Save** on Type. Pressing Save first can write the preview immediately.

<p><a href="../screens/jam/j60-vary.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d263a0ff73ba8fac330fb2f40472038ebbea27f3/screens/jam/j60-vary.png" width="50%" align="top" alt="Track 1 · Vary during playback" title="Vary is at 100% on one Sample track at 120 BPM. Turn the amount down to zero and back up to compare the original with the same draw while the source stays unchanged."></a><a href="../screens/jam/j60-two-tracks.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d263a0ff73ba8fac330fb2f40472038ebbea27f3/screens/jam/j60-two-tracks.png" width="50%" align="top" alt="Vary · two tracks selected" title="Select one track appears when a second track joins the selection. Vary drops to zero. Select only the row you intend to change before turning the amount up again."></a></p>

| To do this | Use this control |
|---|---|
| Keep the latest draw | Leave Vary selected and stop rerolling. With an unchanged source, turn the amount to 0% and back to 100% to compare the same draw. |
| Stop the preview | Press Back to cancel the draw and return to 0%. Stop alone can leave a preview active. |
| Write the draw | Release held steps. Press Save inside Vary. With Run active, the first press freezes it. At Home use Shift + Back to undo and Shift + Perform to redo. |
| Recover from a second selected row | Select a single row again. Adding a second track disables the preview and resets the amount. |

The 24 emulator runs cover both banks on each profile. The 64-hit tests used a prepared row at rest. Each of four deliberate rerolls changed the seed once. The full 1,040-byte plan returned after turning down and back up. Short playback checks used four notes entered on the panel. They do not establish continuous four-pass evolution, audio quality or physical timing.

For a replay, use a fresh virtual boot for each bank and case. Pass the local firmware path, `sample` or `midi`, and the case name in that order. Run [the draw test](../cfw/tests/vdev_j60a.py) with `four` and `controls`, [the exit test](../cfw/tests/vdev_j60a_exit.py) with `exits` and [the focus test](../cfw/tests/vdev_j60a_focus.py) with `focus`. See [Vary](jam-b02.en.md) for a bass line to try.
