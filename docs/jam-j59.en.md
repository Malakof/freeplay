# J59 and J74 · Play five notes across a 16-step loop

[Line controls](jam-j17.en.md) · [J59 design notes](slices/j59.en.md)

Use **Rise 5** to play a five-hit shape over a longer loop. **Hits** counts attacks separately on each MIDI track. A rest leaves that track at the same position. Both tracks share the shape.

## Hear the two tracks drift apart

1. Set the project to **Chromatic**. Use two 16-step MIDI tracks on separate Jack channels. Enter note 60 at velocity 80 with short gates. Leave Repeat, Chance skips, Cycles, Pulse Tools, ARP and MIDI effects off.
2. Fill MIDI 1. On MIDI 2 use steps **1, 3, 5, 7, 9, 11, 13 and 15**. Make its notes twice as long as those on MIDI 1 while keeping the rests audible.
3. In **Menu → Jam**, set **Line → All MIDI**, **Advance → Hits**, **Groove → Skip 5** and **Phrase → Rise 5**. Press Play.

Listen for pitches **60, 61, 62, 59, 60** with velocities **102, 80, 64, 94, 72**. The fifth note and the next first note have the same pitch. Listen for the stronger attack. On MIDI 2 the five pitches fall on steps 1, 3, 5, 7 and 9.

| First step | MIDI 1 pitch / velocity | MIDI 2 pitch / velocity |
| --- | --- | --- |
| First pass | 60 / 102 | 60 / 102 |
| Second pass | 61 / 80 | 59 / 94 |
| Sixth pass | 60 / 102 | 60 / 102 |

Both tracks return to their starting positions after five passes, or 80 and 40 attacks. For comparison, stop and set **Advance → Grid**. An empty step still takes a position in the shape. Both rows start over at column 1 on every pass. Moving between Grid and Hits resets the position on the next attack.

## Change and return

<p><a href="../screens/jam/j59-rise.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@6c288104a8ad7cea3cbdc87a0a328e0581684645/screens/jam/j59-rise.png" width="50%" align="top" alt="Rise 5 on two MIDI tracks" title="Before playback, Line targets All MIDI. Each track counts its own attacks. Rise 5 and Skip 5 return together every five attacks, even when the tracks have different rests."></a><a href="../screens/jam/j59-arch.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@6c288104a8ad7cea3cbdc87a0a328e0581684645/screens/jam/j59-arch.png" width="50%" align="top" alt="Switch to Arch 7 while playing" title="Phrase now uses seven pitches over the same five accents. The highlighted Stop button shows that the transport is running. The two patterns realign after 35 attacks on each track."></a></p>

- With **Hits** active, click **Phrase**, turn two detents towards **Arch 7** and click again. Turn two detents back to **Rise 5** to recover the first shape. Playback continues at each track's current position. A slower turn can pass through **Fall 3**. The emulator sends both detents together.
- Stop away from the beginning of a shape and restart. Try both settings. **Arch 7** starts with pitches 60, 61, 62, 63, 62, 61 and 59. With **Skip 5**, pitch and velocity both return to the start on attack 36 of each track.
- Set **Phrase → Off** to keep just the accents. Set **Line → Off** to hear the written pitches and velocities. Opening a project turns Line off. The shape names can still be visible. Save As keeps the live session. Back up older projects before opening them. The reader can rewrite an older FreePlay settings file in the current 2,376-byte format.

On an instrument, record the board, firmware, tempo and routing. Listen to the tracks separately, then together. Check the physical note endings, the two attacks at pitch 60 and how the encoder feels during playback. Can you hear attack 36 and find the starting idea again after changing Phrase? The eight new shapes are available for this comparison in emulation.

## Déjà Vu

In **Menu → Jam**, pick a MIDI track under **Line**, choose **Advance → Hits** and turn **Phrase** past Arch 7. **Deja 5 A–D** cycle through five offsets and **Deja 7 A–D** through seven. Each starts on the written note. A and B mirror one another, as do C and D. The offsets are scale degrees. A note that cannot move the full distance stays at its original pitch.

Try **Deja 5 B** on repeated chromatic C notes at 60. Listen for 60, 58, 60, 59, 61. Switch to **Deja 7 C** while playing and back again. Switching these shapes keeps your place, rests wait in Hits and Stop restarts both rows. **Hits Mirror** reverses the direction during Fill. With **Grid**, the column chooses the offset. The pitch LED appears only when Groove has no accent there.

These are fixed session shapes. They leave the steps untouched and create no Undo entry. Set **Phrase → Off** to remove the contour independently of Groove. For a virtual panel check run `vdev_j59_cycle.py` with `--deja` on a fresh boot for each profile.

## What the tests check

- The [C13 transport test](../cfw/tests/vdev_j59_cycle.py) uses the Jam menu and the virtual Jack MIDI driver. The test prepares the steps directly in memory. The two gate lengths are 24 and 48 ticks, with 240 ticks per quarter note. It checks Rise 5 → Arch 7 → Rise 5, the MIDI 1 counter wrap at attack 211, silent steps, note endings, both restarts and the Grid comparison. A two-detent encoder event changes the setting before the closing click. The test compares all 1,024 step records and 2,376 bytes of project settings after each run.
- In the 213-step live passage at 400 BPM, Play+, Play RT and Play K66 each produced 320 matched pairs of Jack events. MIDI 1 played 213 attacks. The new shape was active on attacks 85 and 202. The first different pitches came one attack later, at 86 and 203. MIDI 2 played 107 attacks and rested on 106 steps. Its pitches changed immediately on attacks 43 and 102. The gates lasted 5 audio blocks on channel 1 and 10 or 11 on channel 2. These are measurements from the virtual driver. The last note had time to finish before each Stop. The test does not cover tied notes, irregular rests or cutting a held note short.
- The [ARM table test](../cfw/tests/test_j59_phrase.py) supplies the attack decisions. It checks 48 combinations of Phrase and Groove at all 210 positions, then the Grid and Hits indicators. On C13, the 211-visit comparison switches before visits 44 and 88. MIDI 1 plays 211 attacks and MIDI 2 plays 106.
- The [project test](../cfw/tests/test_j59_load.py) arms Line before each Open while stopped. It varies Sustain to confirm that the file was read. It checks 11 settings formats and an absent settings file with the linked reader and synthetic files in memory. It also checks the exact Save As bytes. This covers FreePlay settings. Opening full sets on a physical card remains a separate check.

## Play the XY path

Select **Menu → Jam → Phrase → XY 4x4** with **Line → All MIDI** and **Advance → Hits**. Try sixteen identical notes and listen to one row of this table per four attacks. The numbers are scale degrees from each written note.

| Y / X | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| 1 | 0 | +1 | −1 | +2 |
| 2 | +1 | +2 | 0 | +3 |
| 3 | −1 | 0 | −2 | +1 |
| 4 | −2 | −1 | −3 | 0 |

The fixed path reads left to right, then moves down one row. Both coordinates change together on a row boundary and select one offset. MIDI tracks have independent positions. Rests wait in Hits. Grid follows columns. Hits Mirror reverses the pitch movement during Fill. Off leaves other Line settings available. The path never writes the steps.

The independent counter lets Groove keep its place when the 16-note contour repeats. The XY path uses two positions to pick **one pitch** from a 4 × 4 sequence. The 35-hit Arch 7 and Skip 5 combination changes pitch and velocity independently. A 16-position pattern indexed directly by the current Hits counter would lose its place when the counter wraps after attack 210. From position 2 it would go back to 1 instead of moving on to 3. The [clock test](../cfw/tests/test_j74_clock.py) runs 226 visits, including rests and two-voice attacks, across this boundary.
