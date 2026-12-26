# A single answer to an accent

**J76 study.** The current [Echo pads](jam-j7.en.md) repeat sequencer notes on the selected MIDI rows. Echo Oct Up can create three repeats. It does not listen for an accent or offer a single answer.

## A controlled repeat

The [probe](../cfw/tests/test_j76_reply.py) holds Echo Oct Up and injects one sequencer note at velocity 100. It confirms the ordinary count of three before reducing the remaining repeats to one in simulated memory. At 120 BPM the recorder at the outgoing message function observes pitch 72 at sample 11,136 after injecting pitch 60. Stop before that block gives no response. Stop while the reply is sounding ends it on the next audio call. The test uses three targets and two C05 images, with no connected instrument.

## An experiment outside the firmware

A second calculation uses an experimental threshold of 96 and a delay of half a beat. It accepts only an original grid attack, declines pitches above 115 and tags a reply so it cannot produce another reply. It tests 375 combinations, accepts six and sweeps Stop across one beat. The calculation supplies its own source labels. Injecting an Echo voice does not establish those labels in the firmware.

No new control is assigned. J51 and J42b must establish routing, release capacity, retrigger handling and protection against recursive input. Check simultaneous dry notes on the same pitch, physical Stop, real timing and the musical result before deciding on a threshold.
