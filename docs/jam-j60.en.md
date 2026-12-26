# FreePlay Jam · Four loops with Vary

[Guide](../README.md) · [Vary basics](jam-b02.en.md) · [Compare two draws](jam-j79.en.md)

## Try Vary Run

This section covers the separate J60 test build. C05 and the public J19 release support no automatic rerolls. Hardware and listening checks are pending. **Vary Run** changes the preview after four loops of one track. The original pattern stays in place. You can listen to a draw for longer, stop on a favourite and write just that draw.

1. Choose one track with several different pitches and a steady rhythm. Set MIDI chords to Off. Select the track in column 20 and release the pad.
2. Touch **Randomize**. Press the lower left button, then turn the Randomize knob to **Vary**. Tap the upper left button and raise the amount to its hard stop. If **Vary A** or **Vary B** is visible, the two draws belong to [Previous](jam-j79.en.md). The message **Clear A/B at 0%** leaves both draws available. Finish comparing them first. Turn the amount all the way down and back up to leave the comparison on the chosen draw.
3. With the amount already at the stop, press the **lower left** button and keep it down. Add the **upper left** button. With both down, turn the **main encoder** one click clockwise. Release both, in either order. Finish within about 750 ms, before a long press. Check for **Vary Run**.
4. Start forward playback with the centre button. The first step of that track begins loop one. You should hear a new draw on loop five, then every four loops. Repeat adds notes within a loop. A draw can sound like its predecessor. If **Vary late** appears, the current draw plays for another loop before the next attempt.
5. To freeze, repeat the same two-button gesture and release both before the next boundary. Check that the lower row reads **Vary** again. Run keeps only the current draw. If the track has already changed, Previous cannot bring back the earlier one. The current preview keeps playing. **Save** alone during a run also freezes it.
6. To write the frozen pitches, press **Save** on its own with **Vary** showing. From home, use **Shift + Back** to undo and **Shift + Perform** to redo. Use **Save Project As** for a separate copy.

<p><a href="../screens/jam/j60-run.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-run.png" width="50%" align="top" alt="Vary Run armed on a sample track" title="At the upper stop, hold the lower left button, add the upper left and turn the main encoder one click clockwise. Vary Run prepares a new draw for loop five."></a><a href="../screens/jam/j60-frozen.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-frozen.png" width="50%" align="top" alt="Vary after freezing the current draw" title="Repeat the gesture to freeze the preview. The Run label disappears and the same draw continues playing. Saving is a separate action."></a></p>

**Order matters.** Upper then lower selects Type. A clockwise click there rerolls immediately. Upper alone plus a clockwise click at the hard stop is Previous. Keep Shift up and leave the Randomize knob alone while using the two-button gesture. Two clicks, a long press or a different control can cancel the gesture. A different edit returns you to manual control.

Stop, leaving the page, changing the target or turning the amount down ends the run. **Back** and **Stop** can leave the current preview active. To leave without applying anything, turn the amount to **0%** first. Touching the **Filter** knob also ended the preview in the test. On MIDI tracks the same knob opens **CC**. Turning the knob can edit the selected notes.

<p><a href="../screens/jam/j60-clear-pair.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-clear-pair.png" width="50%" align="top" alt="Clear A/B at 0% on MIDI 1" title="An A/B comparison already owns the two draws. The attempted start keeps both available. Choose a draw and lower the amount to zero before starting a run."></a><a href="../screens/jam/j60-late.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3508eb8abf7dc8ee1f7e15f1733927302a2e3c99/screens/jam/j60-late.png" width="50%" align="top" alt="Vary late on Play RT" title="The next draw missed its deadline in this delayed preparation test. The sequencer keeps playing the current draw for another loop before trying again."></a></p>

## Play four changes by hand

Select **Vary**, set the amount and return to **Type**. Start playback without arming a run.

1. Count four loops of that track.
2. After the last step of loop four and before the next downbeat, turn **Type** one more click clockwise. Let the new draw play for another four loops.
3. For the next change, press **Shift** first, then press **Save** and release both. Pressing **Save** first can write the current draw.
4. Repeat steps 2 and 3. You now have four changes. Each takes effect as soon as the preview updates. At fast tempos, allow time for both button presses before the next note.

Keep the current draw by leaving the controls alone. Use [Previous](jam-j79.en.md) at the upper stop to compare it with the preceding draw. Set the amount to **0%** to hear the original line and clear the pair.
