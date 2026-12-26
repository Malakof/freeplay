# A private route for incoming notes

**J53 study.** The [existing Echo pads](jam-j7.en.md) respond to the sequencer. There is no new MIDI input gesture.

## Current behaviour

The [emulator probe](../cfw/tests/test_j53_route.py) enters the Jack and USB **output** hooks without a sequencer source. In each discovery order, both with and without an Echo hold, the recorder at the outgoing handlers sees the injected Note On, controller change and Note Off once on each port. The row destinations remain unchanged and no Echo voice remains active. A sequencer-marked control produces one repeat before release on each output tested separately. All three profiles use the two original C05 images.

Source zero can also mean a keyboard note or a delayed send. These results cannot identify an external performer or measure a physical MIDI input.

## Offline routing experiment

A separate model starts disabled. It accepts a single declared source and channel, shifts pitch by an octave on another channel, and keeps two places for pending note endings. The test checks 115 pitch pairs. At capacity, retriggering first ends the matching note. Clock loss blocks new attacks and still allows releases. A simulated disconnect requests all outstanding endings and clears state. Reconnecting does not replay them.

The model assumes trustworthy source labels. An Echo release can collide with a live note on the same pitch and route. CC123 cancels all scene gestures. The model cannot deliver messages over a disconnected cable. J42b and J24M must establish ownership, reliable physical input detection, queue priority, protection against feedback, and note endings under load, clock loss and reconnection. There is no firmware or project change.
