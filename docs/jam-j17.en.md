# J17 · Two cycles on one MIDI line

[Français](jam-j17.fr.md) · [Conditions](jam-j16.en.md)

In **Menu → Jam**, choose **Line → MIDI 1**, **Advance → Hits**, **Groove → Push 3** and **Phrase → Rise 5**. Enter a line with rests. Velocity follows three accents while pitch follows five degrees of the track scale. The combination repeats every 15 attacks. Try a Play+ bass or external MIDI hardware.

| Setting | Effect |
|---|---|
| Line | Off disables both contours. MIDI 1 to 8 targets a single track. All MIDI shares the settings with independent positions. |
| Advance → Grid | The source step sets the phase, including rests. Lit steps show boosts in pink, cuts in purple and pitch changes alone in green. |
| Advance → Hits | A step sending at least one Note On to MIDI processing counts once, even for a chord. Rests and rejected steps do not count. Stop resets the phase. |
| Groove | Off, Push 3, Skip 5 or Sway 7. Adjusts velocity within 1 to 127. |
| Phrase | Off, Rise 5, Fall 3 or Arch 7. Moves the note by scale degrees. An out-of-range shift leaves the note unchanged. |

These preset contours run alongside Cycles during playback. Stored steps stay intact. Set Line to Off to hear the original line. Session settings are not saved with the project.

**A01 (J43a).** When you change one of these four settings, `Hit 3` means the next attack will use position three. `Grid` means the source step sets the position. `Restart` signals a pending reset after changing the target or switching between Grid and Hits. With Groove and Phrase both off, the message reads `No effect`. With Line off, it reads `Line Off`. [Read the track and output](jam-j43.en.md)

Play+ MIDI rows include the internal synths. Unselected synth steps may retain their engine colours. Grid starts over on each track pass. Hits continues across passes. A starting velocity of 80 leaves room for accents. Each degree in a chromatic scale is a semitone.

## Virtual Play+ screens

| Groove and Phrase |
|---|
| [![Groove and Phrase](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png) |

Separate design and test notes in French · [J72](slices/j72.fr.md) · [J59](slices/j59.fr.md) · [J66](slices/j66.fr.md) · [J77](slices/j77.fr.md)
