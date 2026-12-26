# Loop in a dense MIDI phrase

**J39 · C16 in emulation.** In Creative Perform, select the MIDI tracks you want to loop **before** the busy part plays. Loop still remembers up to 32 attacks from the latest beat. When the history fills, a selected note can now survive a burst on a different row.

## Try it

1. On a project copy, place a bass note on MIDI 1. Place a fast phrase on other MIDI tracks. Choose separate output channels.
2. Select MIDI 1 in column 20 and enter Perform in **Creative** mode. Let a full beat play. Hold the top pad in column 15 for the beat you just heard.
3. Listen for the bass. Try column 16 to reverse the fragment. The eight pad lengths and the release gesture follow [Loop and reverse](jam-j10.en.md).
4. Release the latest pad to resume the sequencer. Let another beat play before changing the target and capturing again. Stop clears the history.

If there is no MIDI selection, a pad can trigger an original Perform effect. A tap can latch it. Check the lit pads and tap any latched effect again to release it.

## What the display means

| Message | What to do |
| --- | --- |
| **Loop empty** | The selected rows supplied no attack in this capture. Release the pad, check the selection and let new notes play. |
| **Loop short** | The first cut crosses a gap in a requested row. Release the pad, let a fresh beat play and try again with fewer simultaneous tracks. |

<p><a href="../screens/jam/j39-loop-short.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@ab18b7f2f4ee35a0d55e2c783cbb7490658d2c40/screens/jam/j39-loop-short.png" width="50%" align="top" alt="Loop short on MIDI 1" title="A note the selected row needed may be missing from the first cut. The green check only marks the message. Release the pad, play a fresh beat and try a smaller selection."></a><a href="../screens/jam/j39-loop-empty.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@ab18b7f2f4ee35a0d55e2c783cbb7490658d2c40/screens/jam/j39-loop-empty.png" width="50%" align="top" alt="Loop empty on MIDI 1" title="No selected attack was found in the capture window. Choose a MIDI row before the next beat and let it play before pressing the Loop or Reverse pad."></a></p>

Read the words in the message. The green check appears for both warnings. Only the first pad of a hold can show a warning. A note dropped from another row does not trigger it. A previous hold can leave a gap because Loop stops recording while frozen. Resizing or reversing the same fragment shows the pad name even if a longer cut includes a gap. Slowing the tempo cannot recover an expired warning.

## When an entire chord cannot play at once

Loop can capture 32 attacks but sends at most two new notes per audio block on each external port. When the block fills, the first waiting note gets the next turn. Keep the same pad held to let later voices through. Changing the cut or selection starts a new pass.

In a [linked comparison](../cfw/tests/test_j39_rotation.py) at 120 BPM, the shortest cut on one channel reached 12 of 32 pitches in C13. C16 reached all 32 over the same 96 blocks. Both schedules sent 190 attacks. Each pitch in the new schedule repeated five or six times. The deferred notes can spread over many blocks, so a large chord can sound like an arpeggio. Use a longer cut or fewer notes to keep a chord together.

These counts describe calls made by the emulator. They do not measure an external synth or MIDI cable. The effect clock reads the project tempo. A separately displayed incoming tempo alone does not establish that Loop is following it.

Muted tracks do not claim new entries. If all 32 entries belong to selected rows, another selected attack replaces the oldest one. A new selection cannot restore a discarded note. The latest completed selection controls priority, so a change at the same instant as an attack may take effect on the next one.

This capture stays in memory. It does not write a variation. If an older attack was discarded, its release can shorten another held note on the same channel and pitch. Use separate routes for the first check. Verify the sound, note endings and timing on the instrument before relying on a dense passage.

The [linked tests](../cfw/tests/test_j39_priority.py) compare the same 33 attacks on C06 and C07. The [virtual panel](../cfw/tests/vdev_j39_priority.py) uses a controlled sequence of Jack messages. These tests do not measure physical ports, CPU deadlines or listening quality.

## Retriggered notes

A release carries a channel and a pitch. When two notes share both, the player cannot always tell which attack the release belongs to. An older release in the same audio block as a replacement no longer shortens the replacement in the test. A genuine release in that block can also be ignored. If the stale release arrives 512 samples later it can cut a 3,968-sample note to 512 samples. Even a refused attack can have a release. Keep simultaneous parts on separate channels.

[The duration test](../cfw/tests/test_j39_coincident.py) also checks a displaced note and a refused attack. An earlier C07 trial stretched a retrigger to 11,136 samples. The included version restored 3,968 in that case on all three emulated profiles. [Dense output tests](jam-j40.en.md) still limit the shortest cut.

[Combined checks](jam-campagne.en.md#c07) · [Play+ kit identification](jam-c07-install.en.md)

[Combined C16 checks](jam-campagne.en.md#c16) · [Play+ kit](jam-c16-install.en.md)

The result assumes a stable selection and a positive beat length. Changing the cut every block can still leave only two pitches audible. A test that injected a zero beat length directly into the audio callback during a selection change exposed old pending attacks on both builds. The project tempo path supplies a fallback. This has not been reproduced with a physical clock.
