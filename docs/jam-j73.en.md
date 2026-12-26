# Waiting for a performer to finish

**J73 study.** Call & Response is a Randomize type for notes already on the grid. It does not listen for the end of a human phrase. This study adds no gesture for a live reply.

## The existing command

The [virtual panel check](../cfw/tests/vdev_response.py) uses the C05 images on Play+, Play RT and Play K66. It checks sparse selection, preview, different random seeds, Apply and Undo. The response uses selected steps and can shift the ending by a scale degree or two. A separate Jack check observes the preview during sequencer playback.

## An offline experiment

The [host model](../cfw/tests/test_j73_phrase.py) starts disabled. A declared performer sends two overlapping notes, sometimes on the same pitch. Only the last release starts an eight-tick wait. One reply repeats the last released pitch for three ticks. The model stores no phrase. Comparing it with seeded Call & Response on the same input is still open. The test processes an incoming attack before a reply due on the same tick, and an interruption ends a sounding reply before forwarding that attack. Generated input cannot restart the wait.

After a disabled check and a reverse-order release check, the 108 labelled cases cover 72 distinct scenarios on one channel using simulated ticks. Stop and disconnect share one cancellation method. The input labels are supplied by the test. The model issues release requests in memory, with no route to a disconnected instrument. These timings are test parameters. No live reply has run in the emulator.

A live implementation still needs J53, reliable identification of physical input, space for pending notes, isolation from outgoing messages and timing checks on real receivers. Verify the last audible release, unison, overlap, clock loss and reconnection before assigning a control.
