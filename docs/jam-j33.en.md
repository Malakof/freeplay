# J33 · Compare Beat slice layouts on Play+

[Guide](../README.md) · [Beat in J19](beat-slicer.md) · [Progress](jam-campagne.en.md)

**The original J33 prototype was for Play+ 1.3.0 only.** For the later mono trial on the original Play, see [J35b](jam-j35b.en.md). In **BEAT PREVIEW**, turn **Sample Start** one click to jump straight to a different set of cuts. The encoder still selects any of the 16 sensitivity levels. In the J19 beta and J24M kit, both controls move through the levels one by one.

[![Beat preview · three slices · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1e4b25edffa951674750f068219e079993997bc1/screens/jam/beat-distinct.png)](../screens/jam/beat-distinct.png)

## Isolate the hi-hat in a drum break

1. Put a short loop on the first active step of a sample track. Play the track once to enable pad audition. With [J31](jam-j31.en.md), you can also audition before Play if the sample is fully in RAM.
2. Open **Sample Start / End**, hold **Shift** and press the upper left key. In **ENGINE**, select **Slice** with the encoder. Release **Shift**, press **Back** and, once in **SLICES**, press the upper left key again.
3. Wait for the scan to finish in **BEAT PREVIEW**. Sensitivity starts at 8. Turn the encoder left to level 1 to keep only the strongest attacks.
4. Turn **Sample Start** right one click at a time until the hi-hat gets its own slice. Tap the lit pads to compare slices. Turn left to return to the previous layout. **Shift + encoder** zooms in on the waveform.

In the [four-peak example](jam-refinements.en.md), levels 1–6 give three slices, 7–12 give four and 13–16 give five. From 1, two clicks right take you to 7, then 13. One click left takes you to 12, which gives the same four slices as 7. The result depends on the attacks in your loop.

**Sample Start** wraps from 16 to 1 and from 1 to 16. It reuses the detected peaks and skips levels that give identical cuts. If all levels give the same result, the knob stays put. The encoder stops at 1 and 16. A preview with no internal cut counts as a distinct result. If the pads go dark, try a different setting.

## Discard or keep the cuts

- **CANCEL** (lower left key) or **Back** discards the preview and leaves the cuts and steps intact.
- **APPLY** (upper left key) appears only for usable results, at least 500 ms after opening the preview. It replaces manual cuts and opens **CUT**. Keep a project copy. The standalone J33 prototype lacks [J32 cut undo](jam-j32.en.md).
- To write steps, open **PLACE** with **Shift + lower left key**, choose the placement and click. **Back** closes the preview without writing. After writing, **Undo** reverses the placement.

## Limits and tests

Beat offers up to 32 slices for a sample with less than 256 KiB of PCM fully in memory. If the sample is too long, leave the preview and use manual slicing for up to 64 slices.

The virtual Play+ passed **26 of 26 stereo checks** covering both directions of **Sample Start**, pad audition, cancellation, **APPLY**, **PLACE**, silence and an oversized sample. The [progress log](jam-campagne.en.md) also records **18 passing mono checks** on the isolated J33 prototype. Physical controls and musical results still need testing on hardware.

## Later C17 emulator checks

The same 13 linked scenarios passed again on [C18](jam-campagne.en.md#c18).

The [direct ARM test](../cfw/tests/test_j33_thresholds.py) checked all 16 starting levels on Play+ and both original Play profiles with resident mono samples, plus a stereo case on Play+. With the four peaks above, turning **Sample Start** right from level 16 reached 1. Turning left twice brought it back to 16, then 12. The input handlers used the detected peaks without reading the sample again. Waveform drawing and pad audition were outside this test.

With a usable proposal, a press at 499 ms stayed blocked even when held through 500 ms. A fresh press at 500 ms applied the cuts and left the steps unchanged. In this build, **Shift + Back** restored the original cut list. Silence kept **APPLY** unavailable.

Separate design and test notes · [J34](slices/j34.en.md)
