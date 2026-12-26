# Changing variations by hand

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

## Before automating a change

Follow Actions is a proposal. A controller needs a way to see queued
changes and let a manual choice take priority. It must identify empty
slots before selecting them. Check Auto Fill, a full project round
trip and the receiving instrument separately.

Run both checks for the C05 P2 baseline. The panel test
`cfw/tests/vdev_j56_manual.py` records the changes and uses
`Trace.finish` to pair MIDI notes. Pass the resulting `evidence.json`
to [the weights experiment](jam-j70.en.md) to assert the transition.
That script also tests a proposed manual-priority rule offline.
The recorded playback ended on Variation 2. Applying every request
at a hypothetical decision point leaves the model on Variation 1.
