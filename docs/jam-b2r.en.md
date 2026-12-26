# FreePlay Jam · B2R · Keeping a filter lock after a repeat

[Français](jam-b2r.fr.md) · [Guide](../README.md) · [Screenshots](screenshots.md) · [Results in French](jam-campagne.fr.md#b2r)

**B2R r1 emulator prototype.** In the second bank, a note can repeat with a changing filter. The next step can send a filter value without playing a new note. B2R keeps the preceding repeat effect out of that filter send. Hardware and listening tests are pending. Do not install.

## Try two steps on MIDI 1

1. Work on a copy of the pattern. Set MIDI 1 to Jack on channel 1. Use an instrument that receives filter cutoff on CC 74.
2. Place a note on the first step. Hold its pad and touch **Chance**. Use the bottom-left key to select **Action 1**. Turn the Chance knob to **Rnd Repeat**. Leave **Chance 1** on **Always**.
3. Release the first pad and press **Back**. Hold the second step pad. Set cutoff to **45**. Click the encoder to lock the step. Release the pad. Check for **P-Lock added**. Leave this second step on **Always** and **Play Step** with no other pair or cutoff modulation. If **Filter CC** is selected in Randomize, check that its amount is **0%**.
4. Start playback. The second step should send a single value of 45 on CC 74 without a new note attack. Touching a pad can trigger a separate preview. Use a MIDI monitor to tell them apart. The screenshot shows the setting of 45. Look for **P-Lock added** to confirm the lock.

<!-- REPEAT SHOTS -->
<p><a href="../screens/jam/b2r-repeat.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2r-repeat.png" width="50%" align="top" alt="MIDI 1 · Rnd Repeat on step one" title="Step one on MIDI 1 has Chance 1 set to Always and Action 1 set to Rnd Repeat. The next step will change the filter without playing a new note."></a><a href="../screens/jam/b2r-cutoff.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2r-cutoff.png" width="50%" align="top" alt="MIDI 1 · cutoff on step two" title="Step two on MIDI 1 shows a Cutoff value of 45 on CC 74. Hold the pad and click the encoder to lock the step, then look for P-Lock added."></a></p>
<!-- END REPEAT -->

Emulator tests also covered the USB driver and CC 105 on Play+ Synth 1. Check the knob assignment on your instrument. Its controller number can differ.

## What you can change

- To draw a new cutoff value, choose **Rnd Cutoff CC** in a pair on the locked step. First set **Filter CC** to **0%** in Randomize. When that pair wins, its draw may replace 45 or land on 45 again. On Play RT with Filter CC at 100%, three different draws all produced the same output value of 107. The global preview can replace the draw or the locked value itself. With Play Step and a lock at 91 it also produced 107. Check the amount in Randomize before closing the page.
- For a steady line, return **Action 1** to **Play Step** on step one and turn off programmed repeats that modulate the filter. **An ordinary note can still inherit a filter change** on the same track, even when you hear no repeat.
- To remove the lock, hold the second pad and click the encoder. Check for **P-Lock off**. That step can now play a note. To undo the last edit, return home and press **Shift + Back**. Check the step before continuing.

No format changes. Older sets keep their settings and missing settings stay neutral. Keep a copy of factory sets. New sets may require FreePlay Jam.

The [Vary and bookmark instructions](jam-b2l.en.md) still apply. After **Back**, the Vary amount can stay active and **Save** can still target Vary. Touch **Note** without turning, then press **Back** before setting or recalling a bookmark. Even a Save that changes no notes can clear Redo and leave an empty Undo entry. On B2R, a zero-dose Save also cleared Redo with an original Randomize type. After a refusal, check the notes after each Undo. Cycle degree styles and Slicer pins are separate experiments.
