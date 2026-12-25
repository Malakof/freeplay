# J6 · Perform track selection and mute lights

[Français](jam-j6.fr.md) · [envyu · pf.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c)

In the step grid, select one or more tracks using the rightmost pads. Press **Perform**. Whole tracks in the visible bank stay selected. Add another track and press **Perform** again to return to the grid with the new group. A track edit can now affect all 64 steps on each selected track. Individual step selections belong to the grid.

Watch the first column to the right of the sixteen steps. A brief green flash for samples or pink flash for MIDI marks an active step. It shows sequencer activity even when the track is muted or a Chance condition fails. Mute and solo keep their usual controls.

Two tracks can send on the same channel. FreePlay identifies the source track as the sequencer fires each note for performance effects. Live keyboard notes do not inherit the last track’s identity. MIDI controllers still affect the whole channel.

## Tests

Run `cfw/tests/vdev_jam.py` with the profile’s PPF and virtual SD on Play+ 1.3.0 and Play 1.6.0 RT and K66. These checks cover emulated firmware. Controls, latency and musical results still need testing on hardware.

[Test results and limits](jam-tests.en.md)
