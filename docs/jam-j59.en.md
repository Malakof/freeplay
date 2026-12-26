# J59 and J74 · Compare the existing Phrase shapes

[Line controls](jam-j17.en.md) · [J59 design notes](slices/j59.en.md)

Use **Arch 7**, **Rise 5** and **Skip 5** for this listening test. The proposed Déjà Vu presets and two-axis sequence are still under study.

## Try two independent parts

1. Set the project to Chromatic. Give MIDI 1 and MIDI 2 separate outputs. On both rows use MIDI note 60, velocity 80, short gates, no Repeat and no Chance skips. Leave Cycles, Pulse Tools, ARP and MIDI effects off.
2. Fill all 16 steps of MIDI 1. On MIDI 2 use steps 1, 3, 5, 7, 9, 11, 13 and 15. Start with both outputs audible.
3. In **Menu → Jam**, set **Line → All MIDI**, **Advance → Hits**, **Groove → Skip 5**, **Phrase → Arch 7**. Start playback. On MIDI 1 the first seven pitches are 60, 61, 62, 63, 62, 61 and 59. The first five velocities are 102, 80, 64, 94 and 72. Both return to the start on attack 36. MIDI 2 needs twice as many steps for each cycle.
4. Keep playing. Click **Phrase**, turn two detents towards **Rise 5**, then click again. Later return to **Arch 7** with two detents in the other direction. Listen for a clean change without restarting either accent pattern. Note whether the change takes effect at the turn or at the click. Turning one detent at a time can pass through **Fall 3**.
5. Set **Phrase → Off** to keep just the accents. Set **Line → Off** to hear the written notes and velocities. Stop, restore the settings and restart to compare the opening. The Line settings last for the session.

For a hardware check, record the board, firmware, tempo and output routing. Mark any missed turn, stuck note or unexpected restart. Try each part alone, then together. Can you recognise attack 36 and find the starting idea again after changing Phrase? Record that answer before choosing any new five- or seven-hit preset.

## What was measured

The [C05 ARM test](../cfw/tests/test_j59_phrase.py) runs on the Play+, Play RT and Play K66 images. Its fixture changes Phrase before grid visits 44 and 88. It marks one attack for each occupied step and checks 211 attacks on MIDI 1 and 106 on MIDI 2. At visits 209, 210 and 211, MIDI 1 returns pitches 61, 59 and 60, with velocities 94, 72 and 102. Both rows keep their own positions. All 16 combinations of existing Phrase and Groove settings pass at all 210 positions. The step and project setting bytes in the fixture remain intact.

The test supplies the attack decisions and reads the linked pitch and velocity functions. This fixture does not run the C05 transport. The [earlier emulated B01 transport test](../cfw/tests/vdev_line_periods.py) covers Jack events and note endings for a fixed Arch 7 and Skip 5 combination. The live encoder change, listening test and physical note endings still need checking on an instrument.

## Why the two-axis idea needs a separate clock check

J74 would use two positions to pick **one pitch** from a 4 × 4 sequence. Today's 35-hit combination changes pitch and velocity independently. A 16-position pattern indexed directly by the current Hits counter would lose its place when the counter wraps after attack 210. From position 2 it would go back to 1 instead of moving on to 3. Check phase continuity and a single pitch lookup before considering that design.
