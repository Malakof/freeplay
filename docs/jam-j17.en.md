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

## J72a · Seven pitch steps and five accents

1. With playback stopped, set all 16 steps of **MIDI 1** to MIDI note **60** and velocity **80**. Choose the chromatic scale. Leave **Cycles**, **Repeat** and **Pulse Tools** off and set Chance to play every step.
2. Open **Menu → Jam**. For each row, click the encoder, turn it and click again to confirm. Choose **Line → MIDI 1**, **Advance → Hits**, **Groove → Skip 5** and **Phrase → Arch 7**. The two lengths are built into the presets.
3. Press **Back** to return to the grid and start playback. Pitch follows **60, 61, 62, 63, 62, 61, 59**. Velocity follows **102, 80, 64, 94, 72**. Count two passes of 16 steps and three more attacks. The **36th** attack returns to the start on step four of the third pass.

Add a rest. In **Hits**, a rest or a Chance rejection holds the position. A chord counts once. **Repeat** retriggers and [Pulses](jam-j18.en.md) hits count whenever they trigger a note. **Grid** follows the step positions, including rests, and restores the grid colours. [Hits Mirror](jam-j21.en.md) reverses the offsets during Fill.

To hear just the pitch contour, set **Groove → Off**. To hear just the accents, keep **Skip 5** and set **Phrase → Off**. **Line → Off** restores the original line. Press **Stop**, then **Play**, to realign the positions. No Undo is needed.

**Isometric keyboard.** In the **All MIDI** test, **MIDI 1** was selected on the grid. Six direct presses, first while stopped and then during playback, advanced the MIDI 2 counter. They reached Synth 1 on Play+ and Jack 1 on Play. The selected track alone cannot tell you which counter will advance. Pressing **Play** alone kept the position reached on the keyboard. To return to the first accent, stop and restart without touching the pads.

**Emulator check.** The [J72a test](../cfw/tests/vdev_line_periods.py) checks B01 on Play+ 1.3.0 and Play 1.6.0 (RT and K66). It first checks five attacks with **MIDI 1** as the sole target. In **All MIDI**, tracks 1, 2 and 8 play every step, every other step and every fourth step respectively. Over 211 steps they produce **211, 106 and 53 attacks**. The shortest repeating pitch and velocity sequence lasts **35 attacks**. On MIDI 1 the internal counter wraps to zero after attack 210. Attacks 1, 36 and 211 all play note 60 at velocity 102.

Stored steps and project settings in memory stay intact during playback. The test observes messages at the driver inputs. Card recall, physical output, LED visibility on stage and listening tests still need checking.

<a href="../screens/jam/j72a-hits.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/j72a-hits.png" width="50%" align="top" alt="Line · 35 hits on MIDI 1" title="In Jam, Advance is set to Hits. Skip 5 repeats the accent pattern every five hits while Arch 7 traces a seven-note phrase. The two meet again on hit 36."></a>

## Virtual Play+ screens

| Groove and Phrase |
|---|
| [![Groove and Phrase](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png) |

Separate design and test notes in French · [J72](slices/j72.fr.md) · [J59](slices/j59.fr.md) · [J66](slices/j66.fr.md) · [J77](slices/j77.fr.md)
