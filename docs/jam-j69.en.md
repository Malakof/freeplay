# What remains after a track pass?

**J69 study.** The [Loop pads](jam-j10.en.md) can repeat a fragment of the latest beat. They provide no reliable whole-pass record for copying to a variation. Stop clears that history. No take or copy gesture has been added.

## The pass boundary

The [emulator test](../cfw/tests/test_j69_take.py) plays a single MIDI row with one short note on each step. It sets the track length to 15 and then 16 steps. At the first returning note, it compares the outgoing Jack events with the attacks in the preceding beat. The test counts three or four previous notes inside that beat, depending on the audio block at the boundary. Earlier entries can remain in the ring. It checks which attacks fit the time window without pressing a Loop pad. Stop removes the history, and the first 16 steps of that row and the saved settings remain unchanged.

## Before a copy can work

A separate model considers a stopped track with exactly one identified note and one release per position. It refuses an incomplete pass, a missing release, ambiguous origin, overlapping notes, an occupied target, Pulses, source changes, parameter locks and unsupported effects. Its flags are supplied by the test. They do not detect real variation ownership. The test derives positions from its sequence of pitches, and the release messages lack a track identifier. The model performs no write.

A real capture needs an independent pass boundary after Line and Cycles and before MIDI effects. It must preserve rests, detect losses and refuse ambiguous notes without losing a valid take. Verify safe storage, project changes, cancellation, Undo and Redo before offering a copy. J42b, J24M, port timing and listening on all three devices remain open.
