# Vary Links

Use **Vary Links** to rearrange a melody while keeping the same pairs of
successive pitches. Try 48, 48, 55, 60, 48 on five hits. One draw gives
48, 55, 60, 48, 48. Both lines have the same four moves, the same first
and last notes and the same return to the start.

<p><a href="../screens/jam/j64-menu.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@84eaffe206b1f53f3282ad7201901a70461fcb66/screens/jam/j64-menu.png" width="33%" align="top" alt="Vary Links enabled in the Jam menu" title="Turn Randomize down to 0% before switching Vary Links on. New and Open restore the Off default. Save As keeps the current session setting."></a><a href="../screens/jam/j64-links.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@84eaffe206b1f53f3282ad7201901a70461fcb66/screens/jam/j64-links.png" width="33%" align="top" alt="MIDI 1 · Links at 100%" title="LINKS appears above the Vary label when linked transitions are in use. This MIDI track has repeated pitches that allow the player to exchange complete paths."></a><a href="../screens/jam/j64-run.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@84eaffe206b1f53f3282ad7201901a70461fcb66/screens/jam/j64-run.png" width="33%" align="top" alt="MIDI 1 · Links with Vary Run" title="Run makes another draw every four loops. A short melody may sound the same on the next pass. Freeze the current draw before applying it with Save."></a></p>

## Try it

1. Set the Randomize amount to **0%**. In **Menu → Jam**, turn **Vary
   Links** on. The default is Off.
2. Select a whole Sample or MIDI track with column 20. Use single notes.
   Leave rests wherever you like.
3. Touch **Randomize**. Tap the lower left button, choose **Vary** with
   the Randomize knob, then tap the upper left button. Look for **LINKS**
   on the page. Turn Randomize up to **100%**.
4. To hear another order, select the lower row and turn the Randomize
   knob one click past Vary. The usual [A/B comparison](jam-j79.en.md)
   and [four-loop Run](jam-j60.en.md) controls still apply. A short
   phrase can give the same result more than once.
5. To cancel, turn the amount down to **0%**. To keep a changed preview,
   press **Save** while you can still hear it. For Run, freeze the draw
   first. Use **Shift + Back** from home to undo the edit.

<p><a href="../screens/jam/j64-a.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@84eaffe206b1f53f3282ad7201901a70461fcb66/screens/jam/j64-a.png" width="50%" align="top" alt="MIDI 1 · Vary A with Links" title="Vary A recalls the previous draw without changing the amount. Compare the order of the notes with B while the timing and velocities stay on the original steps."></a><a href="../screens/jam/j64-b.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@84eaffe206b1f53f3282ad7201901a70461fcb66/screens/jam/j64-b.png" width="50%" align="top" alt="MIDI 1 · Vary B with Links" title="Vary B restores the current draw. The same successive pitch pairs occur in both versions. Cancel at 0% or press Save to keep the preview."></a></p>

## Which lines can change?

Find three visits to the same pitch with different paths between them.
Links exchanges the two paths. A single repeated pitch or two identical
paths give nothing to swap. At lower amounts only the beginning of the
phrase can move. You may hear the original until the amount covers a
complete exchange. Raising the amount can choose another exchange.

Links checks the whole row. **No linked paths** resets the amount to 0%.
It means there is no usable exchange or the line has an ineligible step. Check that the entire row
is selected, with no lock-only steps, missing notes, MIDI No Note values
or MIDI chords. To vary a less repetitive line, set Randomize to **0%**
and turn **Vary Links** off.

The rule stays with the active preview until it ends. Turn down to 0%
before changing the option. New and Open end the Links preview and switch Links off. Save As keeps
the live setting. The project stores the notes you apply and no new
preference.

The guarantee covers pitch order across occupied steps. Timing, rests
and velocities stay on their original steps. Skipped hits, repeats and
other playback effects can change which pitch pairs reach the output.

## C08 checks

[Source and package identifiers](jam-campagne.en.md#c08) · [Play+ kit](jam-c08-install.en.md) · [Listening comparison](jam-j64.en.md)

[The linked test](../cfw/tests/test_j64_links.py) checked that an active preview and its saved pitches agree. Open and New retired the preview and turned Links off even with the same selection and buffer. Save As kept the setting. The two bank checks with Links off matched C07 on all three profiles.

[The panel test](../cfw/tests/vdev_j64_links.py) covered both Sample and MIDI on each profile. The MIDI case compared the emulated Jack notes against the preview. Neither a hardware receiver nor listening quality is covered by this test.
