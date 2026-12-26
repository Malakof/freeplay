# J21 · Hits Mirror

[Français](jam-j21.fr.md) · [Guide](../README.md) · [Groove and Phrase](jam-j17.en.md) · [On Fill](jam-j20.en.md) · [Progress in French](jam-campagne.fr.md)

**In development for Play+, Play RT and Play K66.** During Fill, Hits Mirror turns a rise into a fall and an accent into a softer hit. Each note keeps its own starting pitch as the reference. Rhythm and step order stay the same with Pulses off and no Fill conditions.

[![Hits Mirror · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/screens/jam/hits-mirror.png)](../screens/jam/hits-mirror.png)

## Make the bass answer

1. On **MIDI 1**, enter five notes at pitch 60 and velocity 80 in C major. Leave **Cycles** and **Pulse Tools** set to **Off**. On Play+, you can also target an internal synth.
2. In **Menu → Jam**, choose **Line → MIDI 1**, **Advance → Hits Mirror**, **Groove → Push 3** and **Phrase → Rise 5**.
3. Listen to five attacks, then stop. On the grid, with no step held, hold **Shift** and touch **Chance** without turning it. Release Shift, keep touching Chance and restart playback.

| Start after Stop | Expected MIDI pitches | Expected velocities |
|---|---|---|
| Chance untouched | 60, 62, 64, 59, 60 | 104, 68, 80, 104, 68 |
| Touch Chance for all five attacks | 60, 59, 57, 62, 60 | 56, 92, 80, 56, 92 |

Now start Fill between the second and third attacks. Listen for **60, 62, 57, 62, 60**. The third attack moves down two scale degrees, keeping its place in the contour. Release Chance to restore the usual direction on the next attack.

**A01 (J43a).** When adjusting **Advance**, you may see `Hit 3` before the third attack. Switching from **Hits** to **Hits Mirror** keeps that position. Outside Fill, both modes sound the same. The [Line message](jam-j17.en.md) shows the position at the time of the edit. The contour reverses only while Fill is active.

## What advances

- A step producing at least one MIDI attack counts once, even for a chord. Rests and rejected steps do not count. Phase carries across passes. Stop resets it.
- The mirror reverses **Phrase** offsets in scale degrees and **Groove** offsets in velocity. Velocity stays between 1 and 127. The original pitch is retained if the calculated pitch falls outside the range. Results near either limit can be asymmetric.
- With [On Fill](jam-j20.en.md), the same gesture changes the rhythm and the contour. Extra attacks count towards the phase. [J16](jam-j16.en.md) conditions still apply.

Choose **Advance → Hits** to remove the mirror. Choose **Line → Off** to remove both contours. These session settings leave steps untouched. No Undo is needed.

## Check to reproduce

Run [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py) with `--mirror` to combine Hits Mirror and On Fill. The test uses a chromatic scale where each degree is a semitone. Check that a long note releases at the pitch that actually played even after lifting your finger from Chance. Repeat on hardware with a rest, a chord and a mid-phrase Fill change.
