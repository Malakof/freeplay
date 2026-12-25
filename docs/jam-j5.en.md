# J5 · Beat Accent, Loose Timing and Scale Walk

[Français](jam-j5.fr.md) · [envyu · nis.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c)

On a sixteen-step track, enter eight notes and tap the rightmost pad to select the track. Open **Randomize → Type** and turn past **Scatter Steps**. These three variants join the existing modes in both sample and MIDI banks.

| Type | Try this during playback |
|---|---|
| Beat Accent | Raise the amount from 25 to 100%. Steps 1, 5, 9 and 13 stand out. Other hits get softer, with up to a one-in-four chance of an extra accent. |
| Loose Timing | At 50%, about half the notes move early or late by 1–4 Micromove units. Values stay within −11 to +11. Volume stays the same. |
| Scale Walk | Choose a scale per track. The first note anchors a line that holds or moves one or two degrees at a time, within seven semitones either side. At the boundary an outward move holds the note. Amount sets the probability of replacing each subsequent note. |

Rests, MIDI No Note and controller-only steps are protected. Turn back to 0% to discard the preview or press **Save** to apply. To undo, press **Back**, then **Shift + Back**.

| Beat Accent | Loose Timing | Scale Walk |
|---|---|---|
| [![Beat Accent](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/beat-accent.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/beat-accent.png) | [![Loose Timing](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/loose-timing.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/loose-timing.png) | [![Scale Walk](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/scale-walk.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/scale-walk.png) |

## Tests

Run `cfw/tests/vdev_grooves.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)
