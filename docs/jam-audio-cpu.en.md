# Audio CPU · Reading block load and lost echoes

[Français](jam-audio-cpu.fr.md) · [Guide](../README.md) · [J19 limits](jam-j19.en.md#cpu) · [Progress in French](jam-campagne.fr.md)

**Instrumentation in development for Play+, Play RT and Play K66.** The J19 beta only offers Off / On. Its average can be wrong on Play+ and RT. On K66 a low average can hide a late block. The views below describe the new meter.

[![Audio CPU without audio callbacks · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1e4b25edffa951674750f068219e079993997bc1/screens/jam/cpu-idle.png)](../screens/jam/cpu-idle.png)

## Read the top bar

Open **Menu → Jam → Audio CPU**, choose a view and return to the grid. The reading replaces the pattern number. Each block of 128 frames at 44.1 kHz has about **2.90 ms** available. The display updates roughly once a second.

| Option | Label | Reading |
|---|---|---|
| Off | Pattern number | Measurement disabled. Enable any view to start fresh. |
| Average | CPU | Mean percentage of the available time used over the latest measurement window. |
| Peak | PK | Percentage used by the longest block since enabling the meter. |
| Overruns | Late | Count of measured blocks that exceeded their deadline since enabling the meter. |
| Echo Loss | Echo | Count of rejected MIDI channel echo repeats since enabling the meter. |

Switch between active views to keep the same peak and counts. Stop leaves them intact. **Two dashes** mean timing is missing or invalid. Wait for the next measurement window. A **+** sign indicates a reading above 999% or 9,999 events.

**Illustrative example.** A 45% average and a 105% peak can occur together. The slowest block exceeded its budget. Check **Overruns** to see how often that happened. The displayed percentage is rounded. The counter compares duration directly against the deadline.

## Tell a missing repeat from a late block

Each repeat needs two slots in the MIDI effects queue, one for the attack and one for the release. When the engine cannot reserve the pair, **Echo Loss** increases by one. Chords with many repeats can cause this even with **Overruns** at zero. Reduce the repeat count and play the same passage again.

The counter covers the internal channel echo queue only. It excludes Perform pad effects, other MIDI losses and Jack or USB transport delays. Capture the messages on each physical output to check note releases.

## Compare two runs

1. On a project copy, record the build, model, tempo and active tracks. Select **Off**, then **Average**. Play the same pattern for a minute and note the average, peak and both counts.
2. Repeat after enabling just one feature, such as USB meters, synths or streaming. Reset with **Off** before each run. Record any clicks, delays and restarts after Stop. End the test if audio drops out or a note sticks.
3. On Play+ and RT, the meter uses the cycle counter between audio processing hooks through the end of USB mixing. On K66 it uses the engine’s elapsed time in microseconds. Those intervals cover only part of the interrupt. For hardware timing, also measure the entire interrupt and the longest gap between blocks.

An injected duration in the emulator can check the calculation and display. Unicorn instruction counts cannot measure physical load. Available RAM and stack headroom need separate measurements.
