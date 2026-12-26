# Switching from Echo to Loop

**J41 study on C05.** Creative Perform runs one MIDI effect at a time. Select a MIDI row, hold the top pad in column 11 for Echo, then hold the top pad in column 15 for Loop. The second pad takes over. Releasing it ends the effect even while the first pad is still down. Releasing the older pad first leaves the new effect running.

Release Echo and allow it to end before pressing Loop. In the linked test, leaving a complete audio block between the two actions puts the old release first. A different channel also keeps the two outgoing messages separate.

## What the linked check found

- With Echo still sounding, a Loop note can start on the same channel and pitch before the earlier Echo ends. Both messages land in one audio block. An instrument may cut off the Loop note. Counting equal attacks and releases misses this order.
- A Loop replaces the selected row when it has material. Its original step then skips the neighbour decision. The next row's NEI condition can still see the preceding decision from before Loop.
- Feeding thirteen attacks to Echo together starts twelve repeats at the first repeat time. Stop ends all twelve in the test. The thirteenth attack has no repeat before Stop.

The [probe](../cfw/tests/test_j41_handoff.py) uses the linked pad, sequencer decision and audio routines, synthetic notes and a recorder at the outgoing message function. The sample clock is controlled at 120 BPM. Both directions are checked for pad ownership. Only the Echo to Loop transition has a message order check. It preserves saved settings across the checks on Play+, Play RT and Play K66. These three targets share two images.

Simultaneous Echo and Loop remain unavailable. They still need a clear release order, neighbour behaviour, shared channel protection, the J42b and J24M checks, space for independent state and an interrupt stack measurement. On real instruments, measure Jack and USB timing together, check the last audible note and test Stop under load.
