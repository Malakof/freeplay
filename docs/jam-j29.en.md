# Motion on Jack and USB

**J29 routing study.** The current [Motion pads](jam-j8.en.md) send controller changes while held. Continuous modulation remains under study.

## Try a filter sweep

1. Select the MIDI row. Play a note through the intended output and send a known CC74 value to set the starting point.
2. In Creative Perform, hold column 13, row 2. Listen for the filter sweep. Release and check that the filter returns to your latest setting.
3. If you see **No MIDI route**, release the pad before fixing the routing. A route can appear during the hold and start moving the filter. An unselected row using the same port and channel can also block the sweep.

Jack and USB can use the same channel number. A muted row can retain its previous destination. Release Motion before changing the routing or muting a track. When the machine has seen no earlier CC74 value it sends 127 on release. The instrument's actual position may be different. During a Sample and Hold interval, a separate CC74 change can remain in effect until Motion generates a different value.

## What was measured

The [linked check](../cfw/tests/test_j29_motion.py) injects sequencer notes and controllers in both port discovery orders at 120 BPM. It runs without hardware and records calls in place of the stock output handlers. During a hold of 89 audio blocks each handler saw 18 moves, separated by at least 640 samples. The test checks different consecutive values, both dry note endings, one restoration per port on release or All Notes Off sent on either port, and the original saved settings on Play+, Play RT and Play K66. The two Play targets share one C05 image. The test records the calls before the real queues. It injects Note On and Off at one timestamp. Physical release timing, transport Stop and handler refusal remain untested.

A real cable can add delay. J24M must compare note endings with and without a sweep under simultaneous Jack and USB load, including reconnection and a change of destination. Continuous operation also needs an explicit target, a known starting value, a message budget, release priority and a reliable stop. This study adds no control or project field.
