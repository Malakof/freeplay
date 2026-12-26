# Two tracks sharing a melody

Try two independent MIDI tracks with their own Jack channels. Set MIDI 1
to 15 steps and MIDI 2 to 16. The starts coincide every 240 steps. Use
a rest on the last step of MIDI 1 and a note on every step of MIDI 2.
Keep Line and Phrase off for the first pass. Give each step an explicit
note, output and Chord Off. Start with one short note at a time.
Set both tracks to C major.

## What to check

Put 60, 62, 64, 65 at the start of MIDI 1. Write 48 on MIDI 2.
Open **Menu → Jam**, set **Line → MIDI 2** and choose **Phrase → Same
Above**. Keep the written rhythm of MIDI 2. Hear its pitches follow the
latest MIDI 1 attack. Choose **Contra Above** for descending answers to
an ascending lead. Use **Phrase → Off** for the original pitches.

| First four attacks in C major | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: |
| MIDI 1 | 60 | 62 | 64 | 65 |
| MIDI 2 with Phrase Off | 48 | 48 | 48 | 48 |
| Same pitch class, near 48 | 48 | 50 | 52 | 53 |
| Contrary motion from the first note | 48 | 47 | 45 | 43 |

The last two rows are expected outputs. A rest holds the last lead pitch.
Stop clears the reference. On restart a response before the first lead
attack plays its own note. Editing the settings writes no notes or project data.

## Boundaries

- Choose a single MIDI 2–8 target. Its neighbour immediately above supplies the
  melody. MIDI 1 and All MIDI have no link. The tempo, steps and gates belong to
  the target. Groove and Cycles still work. Hits Mirror does not invert the link.
- Use separate external MIDI channel numbers, even between Jack and USB.
  Turn Loop off on all MIDI tracks. Keep ARP, chords and step articulation off on both linked tracks. Avoid
  device changes, overlapping notes and transposition while playing. The
  hook observes sequenced attacks sent for output. It does not confirm the
  instrument received them. A muted or silent lead may keep the last pitch.
- Same chooses the nearest pitch class within MIDI notes 12–127, preferring
  the higher note for a tritone. Contra uses the target scale to invert the
  interval from the first lead pitch. It keeps the target pitch for a lead
  outside that scale or an interval greater than an octave. The period of
  either row can differ. The attack that reaches the route hook first wins
  when both rows start in the same block.
- A rejected link leaves the target pitch alone. A missing Note, Device or Chord
  lock discards the reference. Re-entering the other response mode also
  waits for a new lead note. **Wait** is a snapshot when editing the menu. The examples assume C major
  without other pitch effects. Check the actual receiver before relying on
  either mode in performance.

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

The original order test uses Phrase Off. Run it with `--same` or
`--contra` for the two links on separate emulator boots. The linked ARM
test `test_j66_response.py` substitutes device and chord locks for its
refusal checks and does not play audio.

Separate Jack channels are only the first case. Test mutes, Stop and
restart, route and project changes, arpeggios, chords, loops, shared
outputs and a receiving instrument before using any pitch link on stage.
