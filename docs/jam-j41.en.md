# Switching from Echo to Loop

Select a MIDI row and open Creative Perform. Hold the top pad in column 11 for Echo, then hold the top pad in column 15 for Loop. **Loop takes over.** The last pad you press wins. Release it to end the effect. The earlier pad stays inactive until you press it again. Releasing the earlier pad first leaves the new effect running.

If Echo and Loop play the same pitch on the same channel, the old Echo now sends its note end before Loop starts the new note. You can switch directly. A busy output can still delay the attack. For more separation, lift Echo before pressing Loop.

## What changes during playback

- J41a keeps one MIDI effect active at a time. Switching pads ends the sounding Echo notes and cancels pending repeats. The limit stays at twelve Echo voices. A thirteenth simultaneous trigger can miss its repeat.
- Loop keeps its [capture and playback limits](jam-j39.en.md). Switching back to Echo ends the Loop notes. Future sequencer attacks can then start Echo repeats.
- When Loop replaces a selected row, the original step skips the neighbour decision. The next row's NEI condition can still see the decision from before Loop.

The [linked check](../cfw/tests/test_j41_handoff.py) uses a controlled 120 BPM clock and records calls to the Jack and USB drivers on Play+, Play RT and Play K66. It checks both pad orders, both release orders, Stop, All Notes Off and shared pitches. The older implementation called the drivers with the new attack first. The revised order covers Echo releases during this switch. Other notes on the same channel and pitch can still cut each other short.

Simultaneous Echo and Loop remain unavailable. Controller queues, receiver behaviour, final note lengths, Jack timing under USB load and Stop under load need instrument tests. The full J41 proposal also needs a neighbour rule, shared channel protection, J42b and J24M checks and an interrupt stack measurement.
