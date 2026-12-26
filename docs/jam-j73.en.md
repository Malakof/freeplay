# Answer the last key

With the transport stopped, open **Menu → Jam → Key Reply → On**. Use an external MIDI track with its own channel. Leave ARP, Echo, ARP Latch and Live Rec off. From the small keyboard press View again to open the isometric keyboard. Hold two keys, lift the first, then lift the second.

After a quarter of a second of silence, the last released note returns at velocity 76 for about an eighth of a second. A new press cancels a waiting reply or ends a sounding reply first. Stop, a project change and leaving the keyboard also cancel it. Switch Key Reply off to play without an answer. Opening a project starts with this option off.

The first attack and final release must reach the same external output within 24 ms of each pad event. The reply bypasses the sequencer and MIDI effects. It cannot start a second reply. A busy panel can shorten or skip an answer. The keyboard supplies the human input. Playing a separate MIDI controller into Play still depends on J53.

[Virtual keyboard exercise](../cfw/tests/vdev_j73_reply.py) · [Roadmap](jam-roadmap.en.md)

## The existing command

The [virtual panel check](../cfw/tests/vdev_response.py) uses the C05 images on Play+, Play RT and Play K66. It checks sparse selection, preview, different random seeds, Apply and Undo. The response uses selected steps and can shift the ending by a scale degree or two. A separate Jack check observes the preview during sequencer playback.

## An offline experiment

The [host model](../cfw/tests/test_j73_phrase.py) starts disabled. A declared performer sends two overlapping notes, sometimes on the same pitch. Only the last release starts an eight-tick wait. One reply repeats the last released pitch for three ticks. The model stores no phrase. Comparing it with seeded Call & Response on the same input is still open. The test processes an incoming attack before a reply due on the same tick, and an interruption ends a sounding reply before forwarding that attack. Generated input cannot restart the wait.

After a disabled check and a reverse-order release check, the 108 labelled cases cover 72 distinct scenarios on one channel using simulated ticks. Stop and disconnect share one cancellation method. The input labels are supplied by the test. The model issues release requests in memory, with no route to a disconnected instrument. These timings are test parameters. These cases measure the model only.
