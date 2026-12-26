# J63 and J75 · Keep five hits, change their positions

[Stack and Fill Stack](jam-j62.en.md) · [Avoid](jam-j61.en.md)

Use **Stack** and temporary pins to move one hit and put it back. These five J75 examples use the existing controls. The seeded generator and the J63 blend remain computer experiments.

## Move the hit on step 10 to step 11

1. Stop playback. Use a spare 16-step Sample row with **only step 1 written**. Select **Menu → Jam → Pulse Tools → Stack** and leave **Pulse Avoid** off. Return to the grid and select the whole row with its rightmost pad.
2. Keep **Shift** held from here through step 5. Leave the step pads free. Turn **Track Length** four clicks right for five hits. Turn **Filter** one click right for rotation 1. The preview now plays on **2, 4, 6, 10, 14**.
3. Use **Sample Attack** to move the white cursor to step **3**. Turn **Repeat** one click right. This pins the written rest and leaves all five hits in place.
4. Move the cursor to **10**. Turn **Repeat** one click right. Pinning the written rest here moves the preview hit to **11**. Turn Repeat left to bring it back to **10**. Try this again without moving the cursor.
5. To return to the starting preview, free step **10** first, then step **3**. Return the cursor to step 1. To discard the entire preview, turn **Move** left under Shift. Release Shift before playing the original row.

Pins protect the written step underneath the preview. Changing the number of free positions makes Stack redistribute the hits. These recipes depend on the exact starting row, rotation and release order. **Keep rotation at 1.** With 16 free positions, rotation 15 wraps to 0 at the first pin, and rotation 14 wraps to 0 at the second pin. With 16 hits, pinning a written rest reduces the count to 15. Removing the pins keeps these changes.

## Other one-hit moves

Start each trial with the same single written hit, five preview hits and rotation 1. For the protected rows, set **Pulse Avoid → Sample 2** before starting. Use Sample 2 with steps **5** and **9** written, the same length and the same speed. On Sample 1, pin the first hit and the last rest before increasing the count. Use **Shift + Sample Attack** to position the cursor and **Shift + Repeat** to pin a step by turning right or free it by turning left. The preparation pin leaves all five preview hits in place.

| Length | Protection | Preview hits | Preparation pin | Pin to move one hit |
| --- | --- | --- | --- | --- |
| 15 | None | 2, 3, 5, 9, 13 | None | 9 moves to 10 |
| 16 | None | 2, 4, 6, 10, 14 | 3 | 10 moves to 11 |
| 15 | Pins and Avoid | 1, 3, 6, 10, 13 | None | 10 moves to 11 |
| 16 | Pins and Avoid | 1, 3, 7, 11, 14 | 4 | 11 moves to 12 |
| 16 | Pins and Avoid | 1, 3, 7, 11, 14 | 4 | 14 moves to 13 |

In the last column, pin the starting step. Free it before releasing any preparation pin. Each row is a separate trial. Avoid keeps the draft preview-only.

The [ARM test](../cfw/tests/test_j75_pins.py) ran on C13, C14 and C17 on all three emulated profiles. It calls the linked knob handler with Shift active and checks the playback source for all 64 positions on synthetic Sample rows. Each example ran twice. The original preview map, hit count, rotation, cursor and pins returned exactly. The source rows and project settings stayed unchanged. The test also checks discard and the rotation limit.

The [stopped panel test](../cfw/tests/vdev_j75_pins.py) uses the C14 menu, whole-row selection and Shift controls on the three emulated profiles. It checks both unprotected moves, the exact return, the selected row, the source of each preview hit and discard. The fixture supplies the written hit and track lengths. Protected moves and the rotation limit were checked separately with the ARM test. Check the physical gestures, timing and sound on an instrument.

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

Compare the examples by ear. Try moving a different hit or changing the starting row. Check the effect of changes to the source, pattern, rotation and pins while a draft is open. Reset must restore the exact starting pattern. These trials do not cover simultaneous changes with Vary Run, live source invalidation, hardware controls, memory requirements or real-time processing.
