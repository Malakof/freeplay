# How much fits in Loop?

**J40 study.** Hold a [Loop or Reverse pad](jam-j10.en.md) to replay up to the last beat. The current limit is 32 attacks shared by the tracks. This study adds no recording mode or extra gesture.

## What survives a busy beat

The [comparison](../cfw/tests/test_j40_window.py) sends 32 to 64 attacks to each of the three C05 images. It reads the notes, gates, ages and positions stored for playback. It checks each outgoing note and its release by channel and pitch. The other two columns below are calculations on the same input.

| At 120 BPM | C05, 32 slots | Model, 42 slots | Model, last half beat with 32 slots |
| --- | ---: | ---: | ---: |
| 32 attacks spaced 220 samples apart | 32 | 32 | 32 |
| 43 attacks spaced 220 samples apart | 32 | 42 | 32 |
| 64 attacks spaced 470 samples apart, 46 inside the beat | 32 | 42 | 23 |

Packing 42 entries of 12 bytes into the current 512 bytes would leave eight spare bytes. This could preserve ten more attacks within one beat. A four-bar passage with four rows playing 16 attacks per bar already needs 256 entries.

## Why this remains a study

- Capture capacity and playback rate are separate limits. At 120 BPM the shortest Loop cut (1/128) retained 32 distinct notes on one output, but only 12 reached the send routine over repeated passes. This happened on all three C05 profiles. Try a longer cut or fewer notes.
- When switching from [Echo to Loop](jam-j41.en.md), let Echo end first if both parts use the same channel and pitch.
- The compact format reuses the bytes for pending durations during playback. In this model a hold of about 6.3 minutes can set the byte for a playing note. Reading that byte too early could send a false release. Every Stop, reset and capture path needs to check which format is live.
- If an attack drops out while a second note on the same channel and pitch is held, the first release can shorten the second note. An injected early release on C05 shortens playback from 3,968 to 512 samples on all three profiles. Checking for unmatched output messages alone misses it.
- A candidate still needs a timing budget from J24M. Compare identical dense passages on Play+, Play RT and Play K66, check actual note lengths on every used port, and watch for missing releases, late attacks and audio gaps. Include Stop and quick pad changes during a held chord.

There is no new screen, project field or firmware switch in this experiment.
