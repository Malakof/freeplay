# Weighted variation changes

**Menu → Jam → Chain** offers **V1:V2 3:1** and **V1:V2 1:3** alongside ordinary alternation. Prepare both slots and arm the [same two-variation pair](jam-j56.en.md). Each draw gives the favoured variation three chances in four. If the current slot wins, it keeps playing. The clock uses four visits to step one between decisions. A manual choice interrupts the chain.

The generator starts again when you change the setting. The choices are deterministic, with no promise of an exact ratio in any given performance. A pair with an empty slot cannot arm. An ineligible window makes no draw. No sequence or setting is written by the generator.

The [linked test](../cfw/tests/test_j56_chain.py) compares both directions over 64 four-turn decisions each. The model below explores a wider design space.

## Earlier offline experiment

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

### Reproduce the comparison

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
