# J10 · MIDI Loop and reverse

[Français](jam-j10.fr.md) · [envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

On a MIDI track, place four different notes on consecutive sixteenth notes. Select the track and enter **Perform**. During playback hold the upper left **Loop** pad just after the fourth note. The Play repeats the most recent beat. While holding that pad press another pad in the group to shorten or reverse the fragment. Release the latest pad to resume the sequencer. The pattern stays intact.

Grid columns 15 and 16 play forwards and backwards. The eight lengths run from top to bottom.

| Row | Length in beats | Ticks at 96 per beat |
|---|---|---|
| 1 | 1 | 96 |
| 2 | 3/4 | 72 |
| 3 | 1/2 | 48 |
| 4 | 1/4 | 24 |
| 5 | 1/8 | 12 |
| 6 | 1/12 | 8 |
| 7 | 1/16 | 6 |
| 8 | 1/32 | 3 |

The first pad freezes up to 32 recent note starts from the last beat. All unmuted MIDI tracks share that space, including unselected tracks. Muting a track stops its looped notes and excludes new attacks from recording. Dense phrases can push the earliest attacks out of the buffer. Even a short cut includes the latest selected attack. Changing lengths keeps the phase of the same capture. Reverse mirrors attack positions. A note with no recorded end uses half the loop length. Tracks with no events in the fragment continue normally.

Start with single notes. The engine records sequencer attacks, excluding live keyboard input, controllers and generated arpeggios. Dense chords spread across multiple audio blocks. On Jack, keep 1/64 and 1/128 cuts to single-note lines until physical throughput has been measured. Only one scene pad takes effect at a time. After Stop or leaving a loop, let the Play perform the phrase again before recapturing it.

| Loop 1/4 | Reverse 1/4 |
|---|---|
| [![Loop 1/4](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-loop.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-loop.png) | [![Reverse 1/4](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-reverse.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-reverse.png) |

## Tests

Run `cfw/tests/vdev_loop.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)

Separate design and test notes in French · [J39](slices/j39.fr.md) · [J41](slices/j41.fr.md) · [J69](slices/j69.fr.md)
