# J64 · Does keeping familiar note changes help?

[Try Vary Links in C08](jam-j64-links.en.md) · [Try Vary](jam-b02.en.md) · [Compare two Vary draws](jam-j79.en.md)

**Vary** chooses a pitch independently for each affected hit. A pitch used twice in the source gets two chances to be picked. J64 asks a different question. Should the next pitch always follow a change already in the phrase? The comparison below describes the initial study. C08 adds a session option in the Jam menu. It works with the existing Vary type.

## A four-note test

Set one track to MIDI notes **48, 48, 55, 60**, repeated four times over 16 evenly spaced hits. Use a single sound, constant velocity and a chromatic scale. Turn off chords, Chance skips, Repeat, Cycles and Line. Select the track, open **Randomize**, choose **Vary** and turn the amount to **100%**. A move from 55 straight to 48 is possible even though it never occurs in the original loop. Turn the amount down to zero to compare with the source.

The [comparison test](../cfw/tests/test_j64_edges.py) runs the existing C05 ARM plan builder and a separate experiment on the computer. The experiment keeps the first and last pitches. For every other hit, it allows only changes that occurred **inside** the written line. The final return to the start stays as written. Among all complete lines of that length, it draws one uniformly. The original remains a possible result.

## Results at full amount

For each bank and profile the test used the same 1,024 seeds. The Play+, Play RT and Play K66 images produced identical plans within each bank. Each draw contributes 16 pitch changes including the return to step 1. A change counts as new if that ordered pair of pitches never appeared anywhere in the original loop.

| Method | New changes out of 16,384 | Different lines seen | Longest run of one pitch within a line |
| --- | ---: | ---: | ---: |
| Vary on Sample | 7,110 | 1,024 | 15 |
| Vary on MIDI | 7,031 | 1,024 | 12 |
| Experiment on the computer | 0 | 88 of 88 possible | 14 |

Familiar changes can still produce a long run of the same pitch. With a 15-note rising line of distinct pitches the experiment can only return the original. With the four-note test repeated to 64 hits, the longest observed run in the experiment reached 25 hits. A single-pitch row is a plan-builder boundary test. The normal Vary page asks for two pitches.

## Decide by ear

The test prints example pitches for seed 31337. Enter the two rows below by hand on separate variations in a scratch pattern. Use one sound, the same tempo and rhythm, and the same output. Switch the order on a second pass without naming the method to the listener.

| Source | MIDI pitches in step order |
| --- | --- |
| Vary on MIDI | 55 48 48 48 · 48 60 60 55 · 60 60 60 60 · 48 48 48 48 |
| Computer experiment | 48 55 60 48 · 55 60 48 55 · 60 48 55 60 · 48 48 55 60 |

Mark which take keeps the identity of the line, which repeats too much and which you would use in a second section. Include a melody with no repeated pitches and a phrase that returns to the same pitch several times. No listening verdict has been recorded.

The experiment only covers full rows of selected, sounding steps at full amount. Rests, gaps in the selection, lock-only steps, partial amounts, live edits and playback effects still need rules and tests. Counting all possible endings on a computer gives no device memory or timing guarantee.
