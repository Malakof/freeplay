# J65 · Keep a slice in place during Shuffle

[Guide](../README.md) · [Prototype status](jam-roadmap.en.md#beta-progress) · [Slice Shuffle](jam-j25.en.md) · [Pad audition](jam-j31.en.md) · [Vary](jam-b02.en.md)

*These screenshots show the isolated emulator trial. [C02](jam-c02.en.md) combines all three prototypes.*

**Emulator prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** Pin the snare to keep every hit that uses its original slice. Shuffle can then move the other slices around it. Pins last for one preview and add no project settings.

## Keep the snare, move the other hits

1. On a copy of a pattern, put a short mono drum loop on steps **1, 3, 5, 9, 13 and 15** of a sample track. Follow [Slice Shuffle](jam-j25.en.md#move-a-snare-without-shifting-the-rhythm) to open **SLICES**. Choose **four** equal slices. Use **Shift + bottom-left key**, then **On my trigs** and click the encoder. The six hits now play slices **1, 2, 3, 4, 1, 2**. This setup is a separate edit.
2. Open **PLACE** again with **Shift + bottom-left key**. Release both keys. Turn the encoder to **Shuffle**. Tap a hit to hear the proposal. The sequencer keeps playing the saved assignments until you click.
3. Hold the **bottom-left key** by itself. When **Original** appears, tap the pad for step **3**. Both occurrences of slice 2 dim, on steps 3 and 15. Release the pad and the key. **TRIGS** counts all six eligible hits and **Pins** counts one distinct slice. Tapping either occurrence while holding the key again frees both. Each change draws a new proposal.
4. Release all pads, held steps and the bottom-left key. Press **REROLL** at the upper left to try another draw. Each slice keeps its original number of hits. The timing, pitch and accents stay on their steps.
5. Press **Back** to discard the preview or click the encoder to apply one Shuffle edit. Return home with **Back** before using **Shift + Back** to undo or **Shift + Perform** to redo. Inside the Slicer, **Shift + Back** still controls [cut history](jam-j32.en.md).

## Read the preview

These Play+ captures use a five-hit example. The original slice numbers are **1, 2, 3, 4, 2**. Pinning slice 2 protects the second and fifth hits together.

<p><a href="../screens/jam/b1s-original.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b1s-original.png" width="50%" align="top" alt="Original · five hits with slice 2 repeated" title="Hold the bottom-left key to see the original assignments. The second and fifth hits both use slice 2."></a><a href="../screens/jam/j65-pins.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@fe7e7d1f6fdc411e5427772cdf24cacf4d4e8408/screens/jam/j65-pins.png" width="50%" align="top" alt="Shuffle · five hits and one pin" title="Release the key to see the proposed order. One pin keeps both occurrences of slice 2 on their original steps."></a></p>

**Need two free** means the unpinned hits contain fewer than two different slices. In this example, pins on slices 2, 3 and 4 leave only slice 1 free. The display returns to the originals. Neither a click nor **REROLL** changes the pattern. Hold the bottom-left key and tap a dim pad to free a slice. With no pins, **Need two slices** means the source itself lacks two different eligible slices.

<p><a href="../screens/jam/b1s-blocked.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b1s-blocked.png" width="50%" align="top" alt="Need two free · three pinned slices leave only slice 1 available" title="Hold the bottom-left key and tap a dim pad to release one slice. Leave two distinct slices free to resume Shuffle."></a></p>

## If a gesture seems to do nothing

- Use one pad at a time. **Release pads** also covers the bottom-left key. Wait for a pool operation to finish. If **Shift + upper-left key** opened **ENGINE**, release Shift, tap the bottom-left key to leave ENGINE, then hold it again.
- White pads are excluded. Shuffle uses the sample from the first hit and requires exact slice boundaries within the playing length. On long tracks, use the pads when the step numbers are too small to read. A [pad audition](jam-j31.en.md) can be silent on a streamed sample or busy voice. Check **Pins** before tapping again.
- Leaving Shuffle clears the pins. If **Source changed** or **Sample missing** appears, check the sample, cuts and pattern before reopening **PLACE**.

The [ARM checks](../cfw/tests/test_j65_pins.py) compare unpinned draws with an earlier build. Two panel tests cover [Vary before Shuffle](../cfw/tests/vdev_j65_pins.py) and [Shuffle before Vary](../cfw/tests/vdev_j65_return.py). Simulated audio callbacks can miss blocks during stopped edits. Pad contrast, audio continuity and timing still need hardware and listening tests.
