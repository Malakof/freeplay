# J15 · Per-step inversions

[Français](jam-j15.fr.md) · [Step arpeggios](jam-j9.en.md)

Choose a chord on a MIDI step. Hold that pad alone, hold **Shift** and turn **Chord**. Four new choices follow **Random 1/2**. Touch the knob without turning to read the setting. Select **ARP Off** to play the original chord.

| Setting | With C, E, G (60, 64, 67) |
| --- | --- |
| Invert Up | Raise the lowest note an octave. E, G, C (64, 67, 72) together. |
| Invert Down | Lower the highest note an octave. G, C, E (55, 60, 64) together. |
| Inv Up Strum | The upward inversion played from low to high. |
| Inv Down Strum | The downward inversion played from low to high. |

Strum spaces the attacks by one thirty-second of a beat. The direction describes which voice moves. Both strums play upwards. Allow enough gate time for the last voices to sound.

The setting is saved with the step. The engine keeps the original pitches for a single note, a move outside 0–127 or a collision with another pitch in the chord. Up to eight voices on MIDI or a Play+ internal synth. Use a dedicated channel to avoid another part cutting off a shared pitch. Back up the project before any hardware test.

To protect a shifted pitch shared with earlier steps, the engine can delay up to three releases at that pitch on the same channel. On a synth that stacks voices this can extend an earlier note. Channel echo and arpeggiator repeats or further overlaps can still cut the voice short.

This protection covers only the shifted pitch. Unchanged voices can still be cut short in overlapping chords. On a shared channel, a keyboard note at the shifted pitch can last until the end of the chord, up to 32 beats. The undo label is **Step ARP**.
