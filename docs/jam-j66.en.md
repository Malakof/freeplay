# Two tracks sharing a melody

Try two independent MIDI tracks with their own Jack channels. Set MIDI 1
to 15 steps and MIDI 2 to 16. The starts coincide every 240 steps. Use
a rest on the last step of MIDI 1 and a note on every step of MIDI 2.
Keep Line and Phrase off while checking the original notes.

## What to check

Put 60, 62, 64, 65 at the start of MIDI 1. Write 48 on MIDI 2.
The second track currently plays its written notes. A future link
would have to read the pitch actually sent on the first track.

| First four attacks in C major | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: |
| MIDI 1 | 60 | 62 | 64 | 65 |
| MIDI 2 today | 48 | 48 | 48 | 48 |
| Same pitch class, near 48 | 48 | 50 | 52 | 53 |
| Contrary motion from the first note | 48 | 47 | 45 | 43 |

The last two rows are offline examples. They keep the most recent pitch
across a rest and start again from the written note after Stop. Neither
mode is available in this build.

## Timing test

`cfw/tests/vdev_j66_order.py` runs the transport on a fresh virtual boot.
Distinct velocities identify step positions. It records grid calls and
the virtual Jack driver in audio block order, pairs the note ends, and
compares step data and saved settings before and after playback.
The test records the first joint start and the next one after 240 steps.
It also reverses each simultaneous pair offline to check the order test.

On all three emulated profiles the two channels attacked together 224 times
during the first 240 steps. The driver received MIDI 1 first each time.
Reversing the captured pairs offline gave zero cases with MIDI 1 first.
The other 16 steps contained only MIDI 2. Counting the next joint
start too, all 466 notes ended. No physical instrument was heard.

Separate Jack channels are only the first case. Test mutes, Stop and
restart, route and project changes, arpeggios, chords, loops, shared
outputs and a receiving instrument before using any pitch link on stage.
