# FreePlay Jam · J79 · Compare two Vary draws

[Guide](../README.md) · [Prototype status](jam-roadmap.en.md#beta-progress) · [Vary basics](jam-b02.en.md)

*These screenshots show the isolated emulator trial. [C02](jam-c02.en.md) combines all three prototypes.*

**Try this at 100% on one track.** The comparison lives on the Randomize page. You can compare the notes while the transport runs or check the selected draw with playback stopped. Hardware and listening checks are pending.

1. Choose a sample or MIDI track with at least two different pitches. Select the track with its pad in column 20. Release the pad.
2. Touch **Randomize**. Press the lower left button and turn the Randomize knob clockwise to **Vary**. Tap the upper left button and turn the amount all the way up. This is your first draw.
3. Press the lower left button again. Turn **Type** one more step clockwise. This draws a new proposal and the screen shows **Vary B**. Tap and release the upper left button to return to the amount.
4. With the amount already at the upper stop, press the upper left button again. While pressing it, promptly turn the **main encoder** one click clockwise. Release the button. **Vary A** recalls the previous draw. Repeat the gesture to return to **Vary B**. Leave the Randomize knob alone during this gesture and keep Shift up.

<p><a href="../screens/jam/j79-a.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@fe7e7d1f6fdc411e5427772cdf24cacf4d4e8408/screens/jam/j79-a.png" width="50%" align="top" alt="MIDI 1 · previous Vary draw" title="Vary A recalls the previous draw on MIDI 1. With the amount at its upper stop, press the upper left key and turn the main encoder one click clockwise before releasing the key."></a><a href="../screens/jam/j79-b.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@fe7e7d1f6fdc411e5427772cdf24cacf4d4e8408/screens/jam/j79-b.png" width="50%" align="top" alt="MIDI 1 · latest Vary draw" title="Vary B restores the more recent draw. The same gesture switches back to A. Pressing Save writes the selected draw and ends the comparison. On C22, Back stops the preview without writing it."></a></p>

**Keep the button down for the turn.** Tapping and releasing it first only selects the row. Start the turn immediately, within about 750 ms of the press. A long-press event or another control cancels the gesture. A turn that brings the amount up to the stop only sets the amount.

Use one deliberate click. If two clicks arrive before the next preview update, the comparison is cancelled. If the second arrives after the switch, the first switch stands. Each press allows at most one switch. Check the letter before trying again.

If the screen already reads **100%**, turning the amount a little farther before pressing the button ensures it is at the stop. **No previous** means you need a second draw. If you reroll immediately, that message can linger briefly. Follow the A or B next to **Vary**. Two different draws may sound alike.

## Keep one, or return to the original

- To get another pair, reroll from **Type**. Your current draw becomes **A** and the new draw becomes **B**. Holding **Shift** before pressing **Save** on the Randomize page also rerolls. Pressing **Save** first can write the notes.
- Use the amount to hear less of the chosen draw. Return to the upper stop to switch again. At **0%** you hear the original line and the comparison ends. Turning back up restores the last chosen draw on an unchanged source.
- On C22, **Back** stops the preview, returns the amount to **0%** and ends the comparison. Lift your finger from Randomize before using the Home commands. **Save** stores a session and **Shift + Save** recalls it. To hear the last draw again, open Randomize and raise the amount on the unchanged source. A change of bank, selection, source pitches or type ends the comparison.
- To write the chosen preview into the pattern, press **Save** on its own while Vary is open. This ends the comparison even if **Vary no edit** appears. In that case the draw and your pending Redo remain available. After a successful write, return home and use **Shift + Back** to undo or **Shift + Perform** to redo the edit. See [Save and Redo](jam-c0r.en.md) for exceptions. Use **Save Project As** for a separate project copy.
