# J32 · Undo the last cut edit

[Français](jam-j32.fr.md) · [Guide](../README.md) · [Beat on Play+](beat-slicer.md) · [Progress in French](jam-campagne.fr.md)

**Prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** In **CUT** or **SLICES**, release any held steps and press **Shift + Back**. **Cuts restored** confirms that the previous cuts are back. Do this before another edit, leaving the page or confirming **PLACE**. The J19 beta and J24M kit lack this gesture.

[![Cuts restored · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@22c4d5dfdac9bebaaec4c46a1c79478d047985a8/screens/jam/slicer-undo.png)](../screens/jam/slicer-undo.png)

## Recover the tail of a snare hit

1. On a 16-step sample track, put the same drum break on steps 1, 5, 9 and 13. Play the track once to enable pad audition. With [J31](jam-j31.en.md), you can also audition before Play if the sample is fully in RAM.
2. Open **Sample Start / End**, hold **Shift** and press the upper left key. In **ENGINE**, select **Slice** with the encoder. Release **Shift** and press **Back**.
3. In **SLICES**, set eight equal slices. Open **PLACE** with **Shift + lower left key**, choose **On my trigs** and click the encoder. The four hits now play slices 1 to 4.
4. Tap the pad for slice 3, then the lower left key for **CUT**. Turn the encoder left. The end of slice 2 on step 5 and the start of slice 3 on step 9 both move earlier.
5. If the snare on step 5 ends too soon, press **Shift + Back**. Both steps recover their original boundaries. Steps 1 and 13 stay untouched.

## What can I undo?

| Gesture | Effect before undo |
|---|---|
| **CUT**, then turn the encoder | Moves the start of the selected slice, or the end of slice 1 when selected. Steps matching the exact boundaries of either adjoining slice follow the cut. |
| **CUT**, then click | Splits the slice near its midpoint. Its trigs play the first part. |
| **CUT**, then **Shift + click** | Removes the cut. Trigs from both slices play the merged slice. |
| **SLICES**, then turn or **Shift + click** | Replaces the cuts with equal divisions. **Shift + click** resets the count to 16. Steps stay untouched. |
| **BEAT PREVIEW → APPLY** on Play+ | Replaces the cuts, leaves steps alone and opens **CUT**. Applying identical cuts keeps the previous undo available. |

**Only one gesture is stored.** Turns on the same cut or the slice count form one gesture as long as successive changes are no more than 1.5 seconds apart. Undo also restores the selected slice, mode, cursor, scroll position and zoom. On affected steps, it restores only **Sample Start / End** values and their locks.

In **Beat** or **PLACE** preview, press **Back** to close the preview first. Once back in **CUT** or **SLICES**, press **Shift + Back** to undo the cut. Writing with **PLACE** clears this local history. To undo a placement or [Shuffle](jam-j25.en.md), leave the view with **Back**, then press **Shift + Back** from home. Switching tracks or leaving the page clears the local history too. If the project, pattern or checked steps have changed, restore may be refused. Keep a project copy.

## Tests

In emulation, J32-r3 passed 34 groups of ARM checks in `test_j32_cuts.py` (12 on Play+, 11 on RT and 11 on K66). See the [progress log in French](jam-campagne.fr.md) for virtual panel tests. [J33 Beat result navigation](jam-j33.en.md) was developed in a separate prototype. Physical controls and musical results still need testing on hardware.
