# J62 · Add one hit at a time

[Guide](../README.md) · [Beta progress](jam-roadmap.en.md#beta-progress) · [Pulse controls](jam-j20.en.md) · [Design and checks](slices/j62.en.md)

**Tested on all three emulated profiles.** These screenshots come from the earlier C62 Play+ trial. J19 has no Stack mode. [How to report a problem](TESTING.md#send-a-test-report).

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

If you turn through **Follow** with every source pinned, only the pinned notes play there. Keep turning to Stack and the extra hits return. Moving the cursor or editing the draft while still in Follow can lower the count. Check it before copying.

**Shift + Move left** discards the draft. To keep it, stop and [copy to an empty variation](jam-j22.en.md#keep-a-copy). Use Undo from the home screen after a copy. Work on a duplicate project.

## Switching during playback

Moving from **Fill Follow** to **Stack** used to let one trigger use the new Fill rule with the previous rhythm. Both decisions now change together. Switching back preserves the rotation, pinned hits and rests. The source row and saved settings stay unchanged.

The [switch test](../cfw/tests/test_j61_publication.py) uses the linked menu callback and checks the states visible to audio before, during and after each round trip between the six active modes. With two seed hits, C18 mixed decisions on six transitions. All three profiles passed the same exercise with the fix, including [Pulse Avoid](jam-j61.en.md#live-mode-changes). The [Fill test](../cfw/tests/test_j62_fill.py) checks 96 gate decisions on each profile.

## C03 measurements

[Source f1f2ccf](https://github.com/Malakof/freeplay/tree/f1f2ccf2a400b37481ba242f226bb09e52a6982c) · [C02 reference](jam-c02.en.md) · [Local emulator kit](jam-c03-install.en.md)

The first combined build lost the requested count when passing through Follow with all source notes pinned. The second keeps it during a mode change. Follow still plays only the pinned positions until another source is available.

- The [menu and density test](../cfw/tests/test_j62_stack.py) invokes the ARM callback with a synthetic sample row. It checks both directions, a held confirmation, pending copies, pinned notes and rests. Each of Play+, Play RT and Play K66 passed 33,288 maps spanning lengths 1 through 64, two rotations and both new modes.
- The [Fill test](../cfw/tests/test_j62_fill.py) checks the source and trigger independently. All 96 trigger decisions per profile matched the expected result for Fill and No Fill with the six active Pulse Tools modes. Manual and automatic Fill were each exercised on and off.
- The release builds passed 7, 7 and 9 end-to-end checks respectively. All 149 recompiled objects matched. The code uses 184, 172 and 173 more bytes in the font regions than C02. The K66 third font region is full. The appended region still has 472, 508 and 7,368 bytes free.
- The foreground distribution function uses a 152-byte stack frame, up from 136. Trigger frames stay at 56, 64 and 64 bytes. These are individual compiler frames. Interrupt stack peaks remain unmeasured.
- No new saved settings or session bytes are allocated. The modulation block remains 9,892 bytes, including 4,116 bytes for Jam. Old projects keep their existing settings. Pulse Tools starts off.

The [panel and copy exercise](../cfw/tests/vdev_pulses.py) with `--stack --repeat` and the [manual Fill exercise](../cfw/tests/vdev_fill_live.py) with `--stack` passed on all three C03 emulators. The copy exercise read the source and destination separately and checked a single Undo after Back.

**On the device**, check dense MIDI patterns, audio load, musical balance and recovery after rapid menu changes.
