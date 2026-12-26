# J63 and J75 · Keep five hits, change their positions

[Stack and Fill Stack](jam-j62.en.md) · [Avoid](jam-j61.en.md)

Use **Stack** to grow a rhythm one hit at a time. Use **Rotate** to shift it. Pin a written hit or rest to keep that step in place. These are the current controls. J63 and J75 are separate experiments on a computer. Neither adds a menu item.

## Try three versions by hand

Use the same short sound at the same velocity for every hit. On a spare 16-step row, play each of these five-hit patterns in turn.

| Version | Steps to turn on |
| --- | --- |
| Stack, five hits and rotation 1 | 2, 4, 6, 10, 14 |
| J75 trial, one hit moved | 2, 4, 6, 11, 14 |
| J63 trial, halfway between four sets of weights | 1, 7, 9, 11, 16 |

Try a second comparison. Keep step 1 on, leave step 16 empty and reserve steps 5 and 9 for another track. The starting pattern is **1, 3, 7, 11, 14**. Move just the last hit to **13**. Return it to **14**. Would you want several variations of this move during playback, or does editing a step already meet the need?

## What the experiments measure

The [mask test](../cfw/tests/test_j63_j75_masks.py) checks C05 on emulated Play+, Play RT and Play K66. It calls the ARM distributor for both Pulses and Stack at every available density and rotation on 15 and 16 steps. It repeats the sweep with a pinned first hit, a pinned final rest and a prepared Avoid mask on steps 5 and 9. Each profile gives identical maps for 1,024 unrestricted and 576 protected settings. The test checks the source steps and project settings after each change.

- **J75** starts from a frozen Stack pattern with five hits. Each seed moves one unprotected hit to one free rest, starting again from the frozen pattern each time. The test tries 128 seeds and repeats them in reverse order. Clearing the seed restores the original mask, hit count and rotation in the computer model.
- **J63** starts with four original lists of strengths. At 15 steps it drops the last entry of each list. It blends strengths before ranking. At the centre, all four contribute equally. Earlier positions win ties. Raising the density adds positions in order. Separate rows can choose different counts in this model. C05 previews one row at a time.

| Length | Protection | Different ARM masks | Different J75 masks | J75 masks outside that ARM set | J63 centre masks outside that ARM set, all densities |
| --- | --- | ---: | ---: | ---: | ---: |
| 15 | None | 253 | 49 | 49 | 12 |
| 15 | Pins and Avoid | 167 | 28 | 26 | 7 |
| 16 | None | 284 | 52 | 49 | 13 |
| 16 | Pins and Avoid | 132 | 32 | 32 | 9 |

The comparison keeps the source and protections fixed. Changing pins, moving a hit by hand or using Follow gives other possibilities. No musical preference follows from the number of patterns.

## Before adding a control

Compare the examples by ear and try to reach the same result with the current controls. Check the effect of changes to the source, pattern, rotation and pins while a draft is open. Reset must restore the exact starting pattern. These trials do not cover simultaneous changes with Vary Run, live source invalidation, hardware controls, memory requirements or real-time processing.
