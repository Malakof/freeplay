# J7 · Momentary MIDI echo

[Français](jam-j7.fr.md) · [envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

In the MIDI bank, select a track with its rightmost pad. Press **Perform**, start playback and hold a **Delay** pad. The pair occupies columns 11 and 12 counting from the left. A short message names the effect.

| Row from the top | Left | Right |
|---|---|---|
| 1 | 1/16 | Octave up |
| 2 | 1/8 | Octave down |
| 3 | 3/16 | Fifth up |
| 4 | 1/4 | Oct PingPong |
| 5 | 1/8 triplet | Semitone up |
| 6 | 1/16 triplet | Semitone down |
| 7 | 1/32 | Swell |
| 8 | 3/8 | Fourth up |

New sequencer notes feed the repeats. The most recent pad takes over. Release it, change selection or stop playback to cancel its repeats. After a pattern change or Stop, release and press again. Permanent ARP takes priority over scene echo. Permanent echo on **Repeat** keeps its settings and can play alongside it. At twelve simultaneous echo voices additional notes stay dry. Two tracks on one channel trigger echo independently, though a receiving synth may merge overlapping notes of identical pitch.

| Echo 1/16 |
|---|
| [![Echo 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-echo.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-echo.png) |

## Tests

Run `cfw/tests/vdev_scene_echo.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)

Separate design and test notes in French · [J41](slices/j41.fr.md)
