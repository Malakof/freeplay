# J22 · Pulses Follow and Repeat confirmation

[Français](jam-j22.fr.md) · [Guide](../README.md) · [On Fill](jam-j20.en.md) · [Hits Mirror](jam-j21.en.md) · [Progress in French](jam-campagne.fr.md)

**In development for Play+, Play RT and Play K66.** To add hits to a bass line while keeping its melodic shape, choose **Menu → Jam → Pulse Tools → Follow**.

[![Pulses Follow · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@7edda2dfa1323d4a7f65aa49e83dd03f80b7b2fa/screens/jam/follow.png)](../screens/jam/follow.png)

[![Fill Follow · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56b942db834fce034d3815600cfa919c51fdcd33/screens/jam/fill-follow.png)](../screens/jam/fill-follow.png)

## Three notes, six hits

Enter **C, E, G** on steps **1, 5, 9** of a 16-step MIDI track. Try velocities of 80, 75 and 94. Leave Line and Cycles off. Select the whole track with its rightmost pad. With no step held, hold **Shift** and turn **Track Length** three clicks right.

| Prepared step | 1 | 4 | 7 | 9 | 12 | 15 |
|---|---|---|---|---|---|---|
| Expected note | C | C | E | G | G | G |
| Expected velocity | 80 | 80 | 75 | 94 | 94 | 94 |
| Source step | 1 | 1 | 5 | 9 | 9 | 9 |

The E at step 5 supplies step 7 even though step 5 no longer plays in this distribution. Follow reads the original steps in grid order. The random outcome of the last pass has no bearing on the source.

## Choose a mode

| Pulse Tools | When you hear the preview | Source of new hits |
|---|---|---|
| Off | Preview cancelled, usual shortcuts restored | None |
| On | Continuously | First playable step |
| On Fill | During Fill | First playable step |
| Follow | Continuously | Most recent unpinned playable step |
| Fill Follow | During Fill | Most recent unpinned playable step |

In **Fill Follow**, hold **Shift**, touch **Chance** without turning it or holding a step, then release Shift. Release Chance to restore the original rhythm. Switching between a regular mode and a Follow mode recalculates the current preview immediately, with no extra knob turn.

- A hit kept on its original step retains its settings. New hits inherit their source settings, including conditions. **No Fill** can silence a copy.
- In Follow, a pinned note stays in place and never supplies a new hit. Pinned rests, lock-only steps and MIDI No Note steps stay in place. New hits before the first unpinned playable step use that first step. If none is available, only pinned positions remain.
- **Shift + Filter** rotates the free hits. Move the cursor with **Shift + Sample Attack**, then turn **Shift + Repeat** right to pin a position or left to unpin it. **Shift + Move left** cancels the preview or discards a pending copy.

## Keep a copy

1. Stop playback and turn **Shift + Move right**. **Pick empty var** prompts you to choose a destination. Preview ends.
2. On the same row, open variations with the third side pad. Choose an empty variation of the same length, close the view and reselect the whole track if needed. A single active step anywhere in the 64 slots, even beyond the playing length, prevents the copy.
3. Turn **Shift + Move right** to arm that destination, then **Shift + Repeat right** to confirm. After **Pulses saved**, further turns during the same touch are ignored. Release Repeat before Shift and touch the knob again for a new gesture.
4. Use **Shift + Back** to undo and check that the variation is empty. On the virtual RT, the notes remained after the first Undo when we touched Repeat again and cancelled a new preview. Check before repeating Undo. The original track remains available. Save the project to keep the copy on the card.

This guard applies to Pulses confirmation. In the J19 beta, turn Repeat [just one click](jam-j18.en.md#keeping-a-variation).

## Check to reproduce

Run [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py) with `--follow`. Compare the six hits, then pin E and rotate one click. Also check Fill Follow when the first unpinned note is on step 5. Then run [vdev_pulses.py](../cfw/tests/vdev_pulses.py) with `--repeat` after the image path to check turns in both directions, a new touch and Undo. Repeat on hardware to check physical touch detection.
