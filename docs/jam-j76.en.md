# A single answer to an accent

**Accent Reply** is an experimental alternative to Echo Oct Up. One strong sequencer note gets one quieter answer an octave higher on channel 16 of the same Jack or USB port. There is no reply on the internal synths.

1. Reserve channel 16 for replies on your receiver. Keep every other track, controller and keyboard off that channel. Set the answering sound to listen there and the original sound to a different channel on the same port.
2. Open **Menu → Jam → Accent Reply** and choose **Ch 16**. It starts at **Off** each time you open a project.
3. In the MIDI grid, select the source row. Enter **Perform** with **Creative** effects. Hold **column 12, row 1** while a sequence plays. The first eligible attack takes the one available reply voice. Release the pad to cancel.
4. Choose **Off** to restore the usual three repeats on the [Echo Oct Up pad](jam-j7.en.md). Other Echo pads keep their normal behaviour.

The threshold is velocity **96**. An attack at 95 gets no reply. A note at 96 or above can answer if its pitch is 115 or lower. The reply starts about half a beat later, lasts a quarter beat and uses 70% of the attack velocity. Sequencer repeats can qualify. Live keys, the arpeggiator, generated replies and notes taken over by chord articulation cannot trigger a reply. Further accents are ignored while the voice is occupied.

A non-reply Note On observed on channel 16 blocks replies on that port until the project is reopened, even when Accent Reply was Off at the time. The pad label names the effect, even on a blocked port. If you interrupt a sounding reply, Stop or pad release ends it at the next audio call. A keyboard or audition note on the same pitch can still be cut short. The player cannot detect notes sent directly to your receiver by another device. Keep channel 16 free even during a rest.

The [linked test](../cfw/tests/test_j76_accent.py) exercises the real audio clock with injected messages and recorded driver calls. Receiver timing, available MIDI bandwidth and musical balance still need a hardware check.

## Earlier study

### A controlled repeat

The [probe](../cfw/tests/test_j76_reply.py) holds Echo Oct Up and injects one sequencer note at velocity 100. It confirms the ordinary count of three before reducing the remaining repeats to one in simulated memory. At 120 BPM the recorder at the outgoing message function observes pitch 72 at sample 11,136 after injecting pitch 60. Stop before that block gives no response. Stop while the reply is sounding ends it on the next audio call. The test uses three targets and two C05 images, with no connected instrument.

### An experiment outside the firmware

A second calculation uses an experimental threshold of 96 and a delay of half a beat. It accepts only an original grid attack, declines pitches above 115 and tags a reply so it cannot produce another reply. It tests 375 combinations, accepts six and sweeps Stop across one beat. The calculation supplies its own source labels. Injecting an Echo voice does not establish those labels in the firmware.

This earlier calculation did not establish release capacity or musical suitability. The option above reserves its own channel and reuses a single Echo voice.
