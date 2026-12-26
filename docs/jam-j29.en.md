# Motion on Jack and USB

The [Motion pads](jam-j8.en.md) send controller changes while held. **No MIDI route** means the pad cannot start a sweep. Fix the routing, then press again. Continuous modulation remains under study.

<p><a href="../screens/jam/j29-no-route.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@ceab0f64338d4b7358cd98b3142a944b94cd3b89/screens/jam/j29-no-route.png" width="50%" align="top" alt="Motion cannot find a destination" title="The selected MIDI row has yet to send a note from the sequencer. Let go of the pad and wait for a step to play through the output you want. Press again to start the sweep."></a></p>

## Try a filter sweep

1. Select the MIDI row. Let a sequencer step on that row play through the intended output and send a known CC74 value to set the starting point. Live keyboard notes and delayed repeats cannot establish the route.
2. In Creative Perform, hold column 13, row 2. Listen for the filter sweep. Release and check that the filter returns to your latest setting.
3. If you see **No MIDI route**, release the pad. After changing the routing, wait for a sequencer step on the selected row to send an external MIDI note. If another row uses the same port and channel, select both. Press the pad again.

A refusal ends an earlier Echo, Loop or Motion gesture. It stays silent if the route becomes available while you keep holding the pad. A new press checks the routes again.

## Changing tracks during a sweep

- **Select different rows.** The current movement ends and restores each destination's latest known base. Press a pad again to start on the new selection.
- **Keep the same selection and change its routing.** An accepted gesture can follow a new destination. The old one receives a restore. When several rows are selected, one usable route is enough to start. Other destinations can join during the hold. Release first to avoid moving them.
- **Switch patterns.** When Play starts the new pattern, it clears the remembered routes. Pressing Motion before a sequencer step has established a route gives a refusal for that hold. Release and press again after the step plays.
- **Mute a row.** A muted row can retain its previous destination. Release Motion first if the controller must stop moving.

Jack and USB can use the same channel number. When the machine has seen no earlier CC74 value it sends 127 on release. The instrument's actual position may be different. During a Sample and Hold interval, a separate CC74 change can remain in effect until Motion generates a different value.

## Stopping the sweep

[Press Play to stop](jam-j29-stop.en.md) and release the pad before pressing it again. In the virtual player both outputs returned to their last values on the next audio block. Individual note endings followed. Sending All Notes Off by itself left the transport running.

## What was measured

The [linked check](../cfw/tests/test_j29_motion.py) injects sequencer notes and controllers in both port discovery orders on Play+, Play RT and Play K66. It records calls to the Jack and USB drivers. At 120 BPM each driver saw 18 changes over 89 blocks and one restoration on release or All Notes Off. The check covers routing changes at the moment of a press, partial selections, track changes, both release orders and the original saved settings. The sixteen pad cases use an accelerated clock.

The project format stays the same. [Build and test details](jam-campagne.en.md#c17). Physical release timing, transport Stop, device queues and disconnection need instrument tests. The [hardware checks](jam-roadmap.en.md#before-installing-or-expanding) must compare note endings with and without a sweep under simultaneous Jack and USB load before any continuous mode.
