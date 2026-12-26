# J62 · Add one hit at a time

[Guide](../README.md) · [Beta progress](jam-roadmap.en.md#beta-progress) · [Pulse controls](jam-j20.en.md) · [Design and checks](slices/j62.en.md)

**Experimental.** These screenshots come from the C62 Play+ emulator. The public J19 build has no Stack mode.

## From four hits to five and back

1. Put one short sound on step **1** of a 16-step row. Choose **Menu → Jam → Pulse Tools → Stack**. Return to the grid. Select the whole track with its rightmost pad.
2. With no step held, hold **Shift** and turn **Track Length** three clicks right. You should hear a steady pulse on **1, 5, 9, 13**.
3. Turn one more click. Step **3** joins the other four. Turn back one click to remove just that hit. The steps stay put as long as you keep the same length, rotation and pins.

<p><a href="../screens/jam/j62-stack-mode.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@587b5941dd9e5dc08ce2f6c43f2b38a3baabbacc/screens/jam/j62-stack-mode.png" width="50%" align="top" alt="Jam menu with Stack selected" title="Choose Stack in Pulse Tools before selecting a track. Increasing the count adds one free hit at a time. Earlier hits stay on their steps while the rotation and pins stay fixed."></a><a href="../screens/jam/j62-stack-five.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@587b5941dd9e5dc08ce2f6c43f2b38a3baabbacc/screens/jam/j62-stack-five.png" width="50%" align="top" alt="Five hits on a MIDI track" title="One note on step 1 becomes hits on 1, 5, 9 and 13, then 1, 3, 5, 9 and 13. Turn Track Length back one click under Shift to remove only step 3. The original note stays in the pattern."></a></p>

## Bring in the extra hits for one bar

Choose **Fill Stack** before preparing the same pattern. The pads show the draft while the original row plays. Hold **Shift**, touch **Chance** without turning it, then release Shift. Let go of Chance to return to the original row. Auto Fill alone cannot bring this draft in.

<p><a href="../screens/jam/j62-fill-stack.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@587b5941dd9e5dc08ce2f6c43f2b38a3baabbacc/screens/jam/j62-fill-stack.png" width="50%" align="top" alt="Manual Fill Stack in the Jam menu" title="Prepare the denser version on the pads. Hold Shift and touch Chance to play it. Release Chance to return to the original row. Auto Fill alone cannot activate this preview."></a></p>

## Keep the downbeat or leave the draft

Hold **Shift** and use **Sample Attack** to position the cursor. Turn **Repeat** right to pin the original hit or rest at that position, left to release it. **Filter** rotates the free steps. Changing the pins changes the available positions. With uneven lengths, some hits can be close together.

Choose the mode before pinning. Turning through **Follow** with every source note pinned can reduce the count. Check it again before copying.

**Shift + Move left** discards the draft. To keep it, stop and [copy to an empty variation](jam-j22.en.md#keep-a-copy). Use Undo from the home screen after a copy. Work on a duplicate project.
