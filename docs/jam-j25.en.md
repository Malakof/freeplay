# J25 · Slice Shuffle

[Français](jam-j25.fr.md) · [Guide](../README.md) · [Pad audition](jam-j31.en.md) · [Progress in French](jam-campagne.fr.md)

**Prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** Shuffle exchanges slices between existing hits. Rests, accents and cut boundaries stay in place. The J19 beta and the J24M kit do not include it.

[![Shuffle · four triggers · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@22c4d5dfdac9bebaaec4c46a1c79478d047985a8/screens/jam/slicer-shuffle.png)](../screens/jam/slicer-shuffle.png)

## Move a snare without shifting the rhythm

1. In a copy of a project, put the same short drum break on steps 1, 5, 9 and 13 of a sample track. Open **Sample Start / End**, hold **Shift**, press the upper left key, select **Slice** with the encoder, release **Shift** and press **Back**.
2. In **SLICES**, set eight equal slices. If the hits have no slices yet, press **Shift + lower left key** to open **PLACE**. Choose **On my trigs** and click the encoder to assign slices 1 to 4. This placement is a separate edit.
3. Open **PLACE** again and select **Shuffle**, after **One per step**. The proposal stays fixed. Tap a hit’s pad to hear its proposed slice. With [J31](jam-j31.en.md), audition before Play requires a sample fully in RAM. The sequencer keeps playing the original until you click.
4. Press **REROLL** at the upper left for another proposal. Two different slices on two steps allow only one swap. If the track lacks two distinct assignments, **Need two slices** means clicking will write nothing.
5. **Back** discards the preview. To commit a single edit, release any held steps and click the encoder. Leave the view with **Back**, then press **Shift + Back** from home to undo. **Shift + Perform** should recall the same draw. Check the result before editing again.

## Which steps participate?

Only active steps inside the playing length with the reference sample and an exact pair of slice boundaries participate. The reference comes from the first hit on the track. White pads indicate hits that stay untouched. Each repeated slice keeps its original count. A change to the source can close the preview with **Source changed**. Open **PLACE** again.

## Tests

The ARM test `cfw/tests/test_j25_shuffle.py` compares step bytes, screen tiles, pad states and Undo calls. Front-panel **Undo** and **Redo**, listening tests and hardware timing are separate checks. See also [undoing a cut](jam-j32.en.md).

Separate design and test notes in French · [J65](slices/j65.fr.md)
