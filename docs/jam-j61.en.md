# J61a · Leave room for another track

[Jam guide](../README.md) · [Pulses](jam-j18.en.md) · [Stack](jam-j62.en.md) · [Design note](slices/j61.en.md)

**Tested on all three emulated profiles.** Preview only. The public J19 build has no Pulse Avoid. Pulse Avoid reserves the steps written on one track and fits a Pulses rhythm into the gaps on another. It can work across the Sample and MIDI banks. The choice is temporary and starts at **Off**. Opening a project or starting a new one resets it to Off. Save As keeps the live session. Neither operation stores the choice in the project.

<p><a href="../screens/jam/j61-avoid-menu.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3515a7039ab3b237ae1c2b601659cbfa4528d879/screens/jam/j61-avoid-menu.png" width="50%" align="top" alt="Jam · Pulse Avoid set to Sample 1" title="Choose Sample 1 as the row to leave clear. Pulse Tools is on. The source supplies the written positions, while the selected target row supplies the sound."></a><a href="../screens/jam/j61-avoid.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3515a7039ab3b237ae1c2b601659cbfa4528d879/screens/jam/j61-avoid.png" width="50%" align="top" alt="MIDI 1 · Four pulses around Sample 1" title="With kicks on steps 1, 5, 9 and 13, the MIDI 1 preview plays on 2, 6, 10 and 14. Turn Shift + Move anticlockwise to hear the written line again."></a></p>

## Try a kick and a bass note

1. Set **Sample 1** and **MIDI 1** to 16 steps at the same speed. Use forward playback and start both together. Place a kick on Sample 1 at steps **1, 5, 9 and 13**. Place one short bass note on MIDI 1 at step **1**.
2. Open **Menu → Jam**. Set **Pulse Tools** to **On** and **Pulse Avoid** to **Sample 1**. Click the encoder to edit each row, turn to choose a value, then click to confirm.
3. Press **Back** to return to the grid. In the MIDI bank, select the entire MIDI 1 row with its rightmost pad, column 20. Release the pad.
4. Hold **Shift** and turn **Track Length** three clicks clockwise. Look for **M1 Pulses 4 Avoid S1**. The four bass hits now fall on **2, 6, 10 and 14**. The written bass note still sits at step 1. Try starting or stopping playback.
5. Turn **Shift + Filter** to rotate through the available positions. To hear the original line again, turn **Shift + Move anticlockwise**. Set **Pulse Avoid** back to **Off** before preparing an ordinary Pulses pattern.

The first row named in the message is the target. The last row supplies the positions to leave clear. **S** means Sample and **M** means MIDI. You can also choose a MIDI source and a Sample target. Avoid requires Pulse Tools to be active.

## Protect a hit or a rest

<p><a href="../screens/jam/j61-avoid-conflict.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3515a7039ab3b237ae1c2b601659cbfa4528d879/screens/jam/j61-avoid-conflict.png" width="50%" align="top" alt="Pinned conflict · The preview stays in place" title="The proposed pin overlaps a reserved hit on Sample 1. Despite the green tick, the pin was refused. The preview keeps its previous rhythm."></a><a href="../screens/jam/j61-avoid-preview.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3515a7039ab3b237ae1c2b601659cbfa4528d879/screens/jam/j61-avoid-preview.png" width="50%" align="top" alt="MIDI 1 · Preview only · Sample 1" title="Shift + Move clockwise cannot copy an Avoid preview. The green tick accompanies a message that no copy was armed. Cancel and switch Avoid off to prepare an ordinary variation."></a></p>

**Shift + Sample Attack** moves the cursor. **Shift + Repeat** clockwise pins the original step. Turn it anticlockwise to release the pin. A pinned rest stays silent. A pinned hit must have room on the target. If its position is occupied on the source, **Pinned conflict** refuses the pin and leaves the existing preview in place. A conflicting step protected automatically can prevent a new preview from starting. Read the message carefully. Even a refusal uses the standard green tick on the Play+ emulator.

Before a density or rotation change, moving the cursor and pinning steps alone keep the original rhythm. Turn **Shift + Track Length** to distribute. The count includes pinned hits and stops at the available capacity. Stack ranks the available positions, Follow takes its sounds from the target and Fill modes still require a manual Fill. Avoid reads only written positions. It does not follow Chance results or another preview.

## Changes and exit

- Use two different rows. The source must have at least one written position and leave room for the target. Match lengths and speeds. The snapshot uses step numbers. Different directions, play modes or start times can still make notes coincide in time.
- Pressing a step or opening variations on either row ends an active preview. The normal pad action still takes place. To keep the underlying pattern untouched, cancel before pressing a step.
- A pattern buffer change, Live Rec or changing Pulse Avoid ends the preview. If an indirect edit changes the reserved positions, the current snapshot can remain audible until the next Pulse adjustment, manual Fill press or menu validation. A Pulse turn can report **Source changed**. A Fill press or menu validation may end the preview without a separate warning. Start a new preview to use the changed source.
- **Shift + Move clockwise** while previewing Avoid shows **M1 Preview only / S1** in this example. No copy is armed. Cancel, switch Avoid off and prepare an ordinary Pulses preview to use [the existing variation copy](jam-j18.en.md#keeping-a-variation). A copy already prepared without Avoid remains an ordinary pending copy.

The [front-panel test](../cfw/tests/vdev_j61_avoid.py) passed on all three C05 emulators with playback stopped. It checked the menu, row selection, four-hit preview, pin conflict, refusal to copy and cancellation. The Play+ run reproduced all four screenshots from the earlier J61a trial byte for byte.

## Live mode changes

Set **Pulse Avoid** to the kick track, select the bass track and turn **Shift + Track Length** to preview a new rhythm. Rotate it, pin a rest and switch from **Stack** to **Fill Follow**. The reserved kick positions and the pinned rest stay clear. Hold a manual Fill to hear the Fill version. Returning to Stack restores the earlier distribution. This also works when the bass track comes before the kick track.

The [row tests](../cfw/tests/test_j61_avoid.py) ran that change in both directions with 15 and 16 steps. The [menu test](../cfw/tests/test_j61_publication.py) checked both audio decisions while switching modes. Starting a preview by moving the cursor alone still shows the written steps. Use a density or rotation turn to redistribute them.

## C05 measurements

[Source revision](https://github.com/Malakof/freeplay/commit/eef7eaac76c1f0bb6fdbc4261c5cd2dbdae1eb97) · [Development kit identification](jam-c05-install.en.md) · [Test feedback](TESTING.md#send-a-test-report)

- The [Stack regression test](../cfw/tests/test_j62_stack.py) checked 33,288 maps per profile, including pinned positions, menu transitions and the return to a previous density.
- The [map test](../cfw/tests/test_j61_avoid.py) checks 1,584 maps per profile, the six modes, protected rests and hits, and refusal to copy. Gate and Avoid use separate session fields. The 16 new bytes leave 32 reserved inside Jam.
- The [project test](../cfw/tests/test_j61_load.py) opens projects with and without Jam settings, starts a new project and checks Save As. The saved block stays at 2,376 bytes. All three profiles reset Avoid to Off on Open and New.
- A refused pin or copy preserved the active preview in the tested cases. A failed start can change scratch fields for the track and length while leaving the preview inactive. No step was written.
- The following 64-step MIDI exercise varies density in six modes. Each cell reports the highest observed instruction count for one turn in an established preview. The measurements exclude screen redraw and interrupts.

| Target | C04 | C05 Off | C05 Avoid | Extra code vs C04 | Free append space |
|---|---:|---:|---:|---:|---:|
| Play+ | 14,943 | 15,365 | 29,576 | 1,108 B | 216 B |
| Play RT | 15,803 | 16,157 | 31,520 | 1,116 B | 500 B |
| Play K66 | 15,673 | 16,025 | 31,117 | 1,120 B | 7,056 B |

The largest stack displacement observed within the handler grew by eight bytes, to 280 on Play+ and 284 on either Play target. These measurements do not establish timing or peak stack use on a real device. Test indirect changes during playback, rapid turns and sustained MIDI output on hardware. Listening checks remain open.
