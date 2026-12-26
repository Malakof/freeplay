# J8 · CC Motion on Reverb pads

[envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

After a sequencer step on your external MIDI track plays a note in this pattern, open **Perform** and hold a **Reverb** pad. Use columns 13 and 14. Check your synth’s CC assignments first. Watch the volume when using Tremolo.

| Row | Left, CC74 | Right |
|---|---|---|
| 1 | Triangle 1/16 | Modulation CC1, 1/4 |
| 2 | Triangle 1/8 | Two-bar CC1 swell |
| 3 | Triangle 1/4 | Ping-pong pan CC10 |
| 4 | Triangle 1/2 | Auto pan CC10 |
| 5 | Sweep up | Resonance CC71 |
| 6 | Sweep down | Square filter CC74 |
| 7 | Sample and hold 1/16 | Tremolo CC7 |
| 8 | Sample and hold 1/8 | Stepped resonance CC71 |

Release the pad, change the selected rows, load a different pattern or [press Play to stop](jam-j29-stop.en.md) to restore the last outgoing value for each destination. FreePlay cannot read the external synth’s settings. When no prior value is known, the fallbacks are 127 for CC74, 0 for CC1, 64 for CC10, 0 for CC71 and 100 for CC7. Send an initial value from the Play before the gesture to guarantee the desired return.

Motion targets up to four channels per Jack or USB port. If two tracks have played on the same port and channel, select both. This gesture excludes internal synths. The latest scene pad takes over.

**No MIDI route** ends the previous effect. Release the pad, let a sequencer step on that row play through the intended output, then press again. Live keyboard notes and delayed repeats cannot establish a route. A sweep that has already started can follow a new destination on the same selected row. See [changing tracks during a sweep](jam-j29.en.md#changing-tracks-during-a-sweep).

| Cutoff 1/16 |
|---|
| [![Cutoff 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-motion.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-motion.png) |

## Tests

Run `cfw/tests/vdev_motion.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)

Separate design and test notes · [J29](slices/j29.en.md)
