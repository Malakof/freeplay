# Chain two variations

**Menu → Jam → Chain** starts at **Off**. It affects one open variation row. Choose **V1 V2** for one pass per variation, **V1 V2 x4** for four passes per variation, or [a weighted sequence](jam-j70.en.md).

1. With playback stopped, prepare a forward track with a note in each of variations 1 and 2. Use normal speed and at least four steps per variation.
2. Keep Auto Fill and Live Rec off. Choose Chain, return to the ordinary step grid and open just that track’s variations with its third side pad.
3. Tap V1 and V2 in turn, ending on the one you want to hear first. Wait for **Chain ready V1 V2**. An empty slot cannot arm the pair.
4. Start playback. Leave the variation row open. Chain asks for a switch near the beginning of the last pass. The original variation manager applies it at the track boundary.

Before or during playback, a manual pad press takes priority. A knob touch, encoder turn or key other than Play also disarms Chain. Tap and release the playing slot alone to [withdraw an outstanding switch](jam-j56-cancel.en.md). Closing the view stops new requests. A pending switch still belongs to the original sequencer and can take effect at Stop. If you interrupt the chain, stop and visit the two slots again. Turn Chain off to return to ordinary variation control. Opening a project clears Chain.

### Limits

The clock counts visits to step one. Other play directions and speeds can change that meaning. Chain skips the change if the input is busy for the entire first step. At high tempos, a long press on Play can delay the first change. Release Play promptly. Chain never writes a note or copies a variation. The project still records ordinary changes to the active slot.

[Panel test](../cfw/tests/vdev_j56_chain.py) · [Linked guards](../cfw/tests/test_j56_chain.py)

## Changing variations by hand

Use column 19 to show a track's variations. Choose a variation on that
row. While stopped, the grid changes at once. During playback, allow
for the end of the track before expecting a new phrase.

[In C13, tap and release the playing variation on its own](jam-j56-cancel.en.md) to withdraw the request before the track wraps. The example below records the earlier behaviour.

## A pending change in C05

Prepare two MIDI tracks, 15 and 16 steps long, on different Jack
channels. Fill Variation 1 and Variation 2 with different pitches.
Leave Variation 3 empty.

Start both tracks on Variation 1. Select Variation 2, then tap the
currently playing Variation 1 before the first loop ends. Watch each
track as it returns to its first step. In the C05 P2 emulator exercise,
**both tracks changed to Variation 2**. Tapping the current slot did
not cancel the pending change. Stop and select the intended slot explicitly to
restore it.

| Track | Length | Variation 1 | Variation 2 | Change at the virtual Jack driver |
| --- | ---: | ---: | ---: | --- |
| MIDI 1 | 15 | 60 | 67 | Step 1 after the first 15 hits |
| MIDI 2 | 16 | 61 | 68 | Step 1 after the first 16 hits |

The first track also received a request for the empty slot and more
than one request for Variation 2. The second track used only the two
filled slots. The test recorded the pad events, sampled LEDs, active
indices, step bytes and MIDI output. It checked the empty slot while
stopped.

A separate private Play RT probe requested empty Variation 3 on both
tracks while playing. It counted 31 paired notes in the first pass
and no new attacks in the short window before Stop. Both rows showed
an empty Variation 3. That probe is outside the two tests below.

## Baseline checks

Run both checks for the C05 P2 baseline. The panel test
`cfw/tests/vdev_j56_manual.py` records the changes and uses
`Trace.finish` to pair MIDI notes. Pass the resulting `evidence.json`
to [the weights experiment](jam-j70.en.md) to assert the transition.
That script also tests a proposed manual-priority rule offline.
The recorded playback ended on Variation 2. Applying every request
at a hypothetical decision point leaves the model on Variation 1.
