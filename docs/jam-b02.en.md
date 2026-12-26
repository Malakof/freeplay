# FreePlay Jam · B02 · Vary

[Guide](../README.md) · [Screenshots](screenshots.md) · [Roadmap](jam-roadmap.en.md) · [Test record](jam-campagne.en.md#b02)

**Prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** Check for **FreePlay Jam B02** in **Settings → Firmware**. Hardware and listening tests are pending. Work on a copy of your set.

**On C22**, press **Save** in Vary to write the preview. **Back** cancels the preview and restores the session commands at Home. See [Save and Redo](jam-c0r.en.md) and [Compare two draws](jam-j79.en.md) for the current behaviour. The instructions below describe B02.

All 63 factory set loads and 141 regression scenarios passed in emulation on B02. A separate test reproduced the P-Lock fault below on all three profiles. [Test results](jam-campagne.en.md#b02).

**In B02, avoid Rnd actions on a P-Lock.** Even after **P-Lock added** appears, the step can trigger a note and send its filter value twice. Hold the step, touch **Chance**, press the lower left button to select **Action 1** and turn the Chance knob to **Play Step**. Release the step. With **Chance 1** set to **Always**, all three emulated profiles sent the filter once with no note. For a fixed value, clear random actions on the other pairs as well. [Three-profile reproduction](jam-campagne.en.md#verrous).

## Vary a bass line and keep its rhythm

**Vary** draws pitches from one track. Listen while the transport runs. Turn down to **0%** for the original bass line, then turn back up to compare the same draw.

1. On **MIDI 1**, enter four notes on steps 1, 5, 9 and 13. Try two Cs, one G and one A. Set **Note** and **Chord** on each step, explicitly switching the chord off. Use the same output on all four steps. For a first listen, turn off Line, Cycles, effects and Live Rec.
2. Select the track with its **column 20** pad. Start playback. Touch **Randomize**, press the lower left screen key for **Type** and turn to **Vary**, the last type.
3. Press the upper left screen key. Turn gradually to **50%**, then **100%**. The amount controls how many steps get a draw. A note can draw its own pitch. In this example C is twice as likely as G. Rests and velocities stay in place.
4. For a fresh draw, select **Type** again and turn one more click to the right. This replaces the previous draw. To keep the idea, listen to the latest setting before pressing **Save**.

<p><a href="../screens/jam/b02-vary.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-vary.png" width="50%" align="top" alt="Vary · Sample track at 100%" title="On the first Sample track, eligible hits draw from pitches already on the row. Turn the top value down to 0% for the original, then back up to compare the same draw."></a><a href="../screens/jam/b02-fill-released.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-fill-released.png" width="50%" align="top" alt="MIDI 1 · manual Fill released" title="Playback continues at 120 BPM. Fill released confirms the end of the Shift and Chance gesture. Vary stays at 100% and the automatic fourth pass can still play."></a></p>

## Preview, write or undo

| Goal | Gesture and result |
|---|---|
| Compare | Keep the page and selection. Turn down to **0%**, then back up to the same amount. |
| Discard | Turn down to **0%** before leaving. The notes in the grid stay intact. |
| Write | Press **Save** in **Randomize**. Only changed pitches are written. A successful write resets the amount to zero. |
| Undo or redo | Press **Back** to return home. Use **Shift + Back** for Undo and **Shift + Perform** for Redo. Check the edit name on screen. |
| Draw again | In **Randomize**, hold **Shift** before pressing **Save**. If you press Save first, the write command has already run. |

**Recall a reference pattern on B02.** Before varying, touch **Note** without turning, press **Back**, then **Save**. Check for **Session saved**. After writing a variation, leave Randomize, touch **Note** again without turning, then press **Back** and **Shift + Save**. Look for **Session recalled**. On all three emulated profiles the original grid came back byte for byte. With **Back** alone the home screen looked the same, but **Shift + Save** showed **Randomization reset** and kept the written notes. A bookmark recalls the pattern. To reverse a single edit, use Undo.

**Save** uses the map published for playback, even when you have just turned the knob. A sounding note keeps its release. Vary leaves effects, routing, Line and Cycles out of the written notes. To keep your work on disk, use **Save Project As** with a new name.

## When you hear no change

| Message | Next step |
|---|---|
| **Select one track** | Select a single row in the visible bank. |
| **Need two pitches** | Enter two different pitches on eligible hits. |
| **No preview** | Wait for the preview to become active before pressing Save. |
| **Source changed** | Check the track and pattern. The amount drops to zero. If you restore the original source, turn back up before drawing again. |
| **No change** | The draw changed no notes. Turn up the amount or draw again from Type. |

<p><a href="../screens/jam/b02-source.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-source.png" width="50%" align="top" alt="Vary · source changed" title="In this test the selection changes just as Save is pressed. Source changed stops the preview without writing notes. Check for 0% before restoring your selection."></a><a href="../screens/jam/b02-unchanged.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-unchanged.png" width="50%" align="top" alt="Vary · second Save at zero" title="No change means the notes are intact. Turn the amount up to compare the same draw. If you have an edit to redo, restore it before pressing Save."></a></p>

**Protect Redo on B02.** If you have just undone an edit and want it back, redo it before pressing Save. Each Save in Randomize creates a history entry. Even at 0% this can discard your previous Redo. In the test, after two empty Saves it took a third Undo to reach the preceding edit. To compare with the original, turn the amount down without pressing Save.

Read the message even if you see a green check mark.

**On Sample**, try the same controls with two pitches of the same sound. Sample start stays intact. **On MIDI and synths**, notes below 12, chords, steps without their own note and steps that could inherit a chord are excluded. Rests, automation-only steps and steps past the track length are skipped. Later modulation may still make two different pitches sound alike.

## Vary timing and accents

In [Cycles](jam-j14.en.md), set MIDI 1 to four passes with **Base**, **Soft**, **Loud** and **Long Soft**. Each physical visit to step 1 advances Cycles, even on a rest. A repeat on that step keeps the same style. A live key does not count as a pass. In Live Rec the counter still advances when a held key prevents the programmed hit. **Cycles → Off** restores the base gate and velocity.

[Auto Fill](jam-b01.en.md) follows its own reference track. With tracks of 15 and 16 steps, the fourth Cycles pass and the Fill can drift apart. Live Rec suspends automatic Fill. To restart, leave Live Rec, stop playback and wait until the stop is visible before starting again. **Fill released** means that you released the manual control. The automatic fourth pass can continue.

**Keyboard and Live Rec.** To keep the preview, press **Save** before recording new notes. Recording on an empty step can change the source, show **Source changed** and reset Vary to 0%. Turning it back up then recalculates the preview from the new grid. On an occupied step the key plays its own pitch and the grid can still play the Vary preview. At unison the grid can release and retrigger the held note.

The project gains no fields. Factory and older sets open with no Vary preview. Songs saved using Jam features may require this firmware. Keep the originals.
