# J52a · Move a bass line by scale degree

[Guide](../README.md) · [Prototype status](jam-roadmap.en.md#beta-progress) · [Cycles](jam-j14.en.md) · [Vary](jam-b02.en.md) · [Hits Mirror](jam-j21.en.md)

*These screenshots show the isolated emulator trial. [C02](jam-c02.en.md) combines all three prototypes.*

**Tested in emulation on Play+ 1.3.0 and Play 1.6.0 (RT and K66).** Give a MIDI track a different pitch on each of four passes. The steps stay intact. These options require a build with J52a. The original B2R trial and J19 beta lack them.

## Try a two-step loop

1. Stop playback. On MIDI 1, set a two-step loop in C major. Put a short C (MIDI note 60) on step 1 and leave step 2 empty. Leave Line off.
2. Open **Menu → Jam → Cycles** and select **MIDI 1**. Click the encoder to edit each row, turn to choose a style and click again to confirm.
3. Leave **Cycle 1** and **Cycle 3** on **Base**. Set **Cycle 2** to **Up 1** and **Cycle 4** to **Down 1**. Press **Back** to leave the menu and start playback.
4. Listen for **C, D, C, B, C** (60, 62, 60, 59, 60). Try **Up 2** for E or **Down 2** for A on the next pass you want to change.

<p><a href="../screens/jam/j52-degrees.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@fe7e7d1f6fdc411e5427772cdf24cacf4d4e8408/screens/jam/j52-degrees.png" width="50%" align="top" alt="Cycles · a higher second pass and lower fourth pass" title="In the Jam menu the first and third passes keep the original pitch. In C major, Up 1 moves C to D on the second pass. Down 1 moves C to B on the fourth. The notes in the grid stay unchanged."></a></p>

Each pass has one style. To replace a degree with an accent, choose **Loud** on that row. **Base** restores the original style for one pass. **Cycles → Off** disables all four for future attacks. A note already sounding can continue. Stop and restart to begin at Cycle 1.

## What counts as a pass?

Each visit to step 1 advances that track once, even on a rest. **All MIDI** shares the four styles across tracks. Each track keeps its own count, so loops of 15 and 16 steps drift apart. A play mode that revisits step 1 can change styles several times in one bar. Use forward playback for a predictable four-pass loop.

Repeat and direct key presses leave the count alone. Each repeat reads the current pass. A retrigger that crosses into a new pass could change pitch. The tests cover groups that finish within one pass. A live key keeps its input pitch for Cycles, including during Live Rec. Once the recorded step plays from the grid, Cycles can shift it. Turn Cycles off to compare the recording with your performance.

## How the pitch is chosen

- **Vary** supplies the proposed pitch first. Saving a valid Vary draw writes only those proposed pitches. Cycles and Line are playback settings for the session.
- **Cycles** needs a step with its own note. It leaves automation-only steps and inherited pitches alone. It counts the next one or two notes in the track scale, starting strictly above or below the incoming pitch. In a chromatic scale each degree is a semitone. If the full move would go beyond MIDI notes 12–127, the input pitch stays in place.
- **Line** applies its Phrase to that result. In C major, starting from 61, **Up 1** reaches 62. A Phrase step of −2 then reaches 59. **Hits Mirror** reverses the Line movement only.
- **Scale Filter** acts afterwards. In C major, a stored C sharp (61) can sound as D (62) on both **Base** and **Up 1**. Try **Up 2** to reach E (64).

## Check sustained notes and chords

At a unison, a new attack can cut short a held note on the same MIDI channel. Try a shorter gate or a separate channel for the keyboard. For a chord, Cycles moves the root and preserves the intervals. A C major chord shifted up one degree becomes D major, including F sharp even with the C major filter on. Use single notes to keep every pitch in the scale.

On each C18 profile, the [Jack test](../cfw/tests/vdev_j52_passes.py) tracked 70 step visits on each of eight MIDI tracks. The 15- and 16-step loops matched the same notes written explicitly with Cycles off. Mashup and Repeater changed pass on each visit to step 1. In this example Repeater started on step 5 and played the unmodified pitch four times before the first change. All 186 attacks had matching releases, including 94 notes shortened by same-key retriggers.

The test drove audio callbacks directly at a simulated 400 BPM. On K66 the test also ran the foreground loop for 5 ms every 100 callbacks. A run without that service stopped making progress. The test does not measure real-time performance.

Step ARP can send overlapping attacks and additional releases. Check this combination with your receiver before relying on it. The virtual tests observe the Jack driver. Physical MIDI timing, audio headroom and listening checks remain open.
