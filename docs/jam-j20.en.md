# J20 · Pulses On Fill

[Français](jam-j20.fr.md) · [Guide](../README.md) · [Pulses and Rotate](jam-j18.en.md) · [Hits Mirror](jam-j21.en.md) · [Progress in French](jam-campagne.fr.md)

**In development for Play+, Play RT and Play K66.** The [public J19 beta](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) offers continuous preview. J20 lets you prepare a transition on the pads while the original pattern plays.

[![Pulse Tools · On Fill](https://cdn.jsdelivr.net/gh/Malakof/freeplay@6be059dd70125194819326aba3c9ab7d1c2b8cff/screens/jam/on-fill.png)](../screens/jam/on-fill.png)

## One kick, five hits

1. On a 16-step track, enter a kick on step 1. Choose **Menu → Jam → Pulse Tools → On Fill**. Return to the grid, select the whole track with its rightmost pad and start playback.
2. With no step held, hold **Shift** and turn **Track Length** four clicks right. The pads show hits on **1, 5, 8, 11, 14**. You still hear just the kick on step 1.
3. Hold **Shift**, then touch **Chance** without turning it. You can release Shift. The track plays the prepared rhythm as long as you touch Chance. This uses [momentary Fill](jam-j16.en.md). Leave the physical Fill button alone.
4. Release **Chance** halfway through the bar. The original pattern resumes on the next step without restarting. Long notes and echoes already triggered can finish after you lift your finger. Touch Chance again with Shift to repeat the transition.

## Adjust or cancel

Hold **Shift** and turn **Filter** to rotate the free hits, **Sample Attack** to move the white cursor or **Repeat** right to pin the original position and left to unpin it. Turquoise marks free hits. Pink marks pinned hits, dark pink pinned rests. The white cursor takes precedence.

**Shift + Move left** discards the preview without writing anything. No Undo is needed. For continuous preview, choose **Pulse Tools → On**. To keep the rhythm, [stop and copy it to an empty variation](jam-j22.en.md#keep-a-copy).

- New hits inherit the first playable step and its conditions. **No Fill / hits** shows the planned hit count when the first step’s condition blocks its copies during Fill. Cancel the preview and check that step before editing its condition. Pads show planned positions even when a condition silences them.
- Cancel before editing the row. Touching a step can edit the original. Opening variations on that row during preview, changing patterns, entering Live Rec or disabling Pulse Tools ends the preview.
- Changes to track length, occupied steps or automatic protection cancel the preview on the next Chance press or before copying.
- The gesture also controls **Fill held / No Fill** conditions and **Hits Mirror** if selected. To isolate the rhythm, set **Line → Off** and start without conditions.

## Check to reproduce

Run [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py) without options to compare the grid and Jack output before, during and after Fill. Check that step 12 follows step 11 on release, then check the long note ending, Echo tail, rotated Strum with two pinned positions and No Fill. On hardware, also check Chance touch detection and pad visibility.
