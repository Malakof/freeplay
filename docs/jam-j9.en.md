# J9 · Strum and per-step arpeggios

[Français](jam-j9.fr.md) · [envyu · arp.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c)

In the MIDI grid, enter three chords. Set their length to a quarter note or more. Leave the first alone. Hold the second step, press **Shift** and turn **Chord**. Touch the knob without turning it to read the current mode. A short message shows the name. Pick **Strum**, then try **Up 1/16** on the third. Release Shift, then the step. Use the same gesture and turn fully left for **ARP Off**.

| Position | Articulation |
|---|---|
| 1 to 12 | Up, Down, UpDown, Random at 1/16, then 1/32 and 1/8 |
| 13 and 14 | Up or Down in sixteenth-note triplets |
| 15 and 16 | Up or UpDown over two octaves |
| 17 to 19 | Converge, Diverge, Pinky |
| 20 | Strum, one thirty-second of a beat between notes |
| 21 to 28 | Up, Down, UpDown, Random at 1/4, then 1/2 |

The step takes priority over permanent MIDI effects for that chord. Strum sustains the notes together after their staggered starts. Arpeggios follow the step gate with a safety limit of 32 beats. A new trigger on that track interrupts the previous chord. A single input note adds an octave to the arpeggio. A very short step can end before the last Strum note. Avoid overlapping identical pitches on one port and channel.

This branch marks the articulation in MIDI parameter 11. Untagged steps keep their original behaviour. Nonzero foreign locks are preserved. Work on a project copy. Hardware SD reload and round trips through another firmware still need testing.

**Starting with J10**, project loading accepts this tag in the MIDI bank. In J9 alone, reopening a project clears the articulation. Sample End retains its original range. The `vdev_jam_project.py` test saves Strum, changes the value in memory and recovers Strum and the major chord when reopening the project from a virtual SD card.

| Up 1/16 | Strum |
|---|---|
| [![Up 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-arp.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-arp.png) | [![Strum](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-strum.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-strum.png) |

## Tests

Run `cfw/tests/vdev_chord.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)
