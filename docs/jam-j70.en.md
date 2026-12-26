# Weighting a variation change

This is an offline experiment. It adds no settings to a project and
sends no pad events to the player. The [manual variation test](jam-j56.en.md)
checks what the existing controls do.

Imagine two filled variations and a third empty one. Give them weights
3, 1 and 100. Remove the empty slot before drawing. After four passes,
Variation 1 then has three tickets and Variation 2 has one. The empty
slot has none. With no tickets, keep playing the current slot.

The model accepts a manual selection even for an empty slot. The last
such request at a decision point takes priority, consumes no random
draw and restarts the four-pass count. This rule assumes that the
pending selection can be replaced. The panel test shows why this
requires further work.

## Reproduce the comparison

Run `python3 cfw/tests/test_j70_weights.py`. The test enumerates
1,536 combinations of three occupancy flags, three weights from 0 to 3
and three starting slots. All 3,831 individual ticket or fallback cases
are checked. With seed 6470, 1,024 decisions produced 783 choices of
Variation 1, 241 of Variation 2 and none of Variation 3.

Pass one or more paths to the manual test's `evidence.json` as additional
arguments. Keep `result.json` and `variation.json` alongside each file.
The check compares the recorded Jack events with the two track lengths,
then submits the recorded choices to the model. Each request is placed
at a hypothetical decision point. The model does not reconstruct the
device's clock.
