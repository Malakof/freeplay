# FreePlay Jam · Auto Fill

[Guide](../README.md) · [Screenshots](screenshots.md) · [Roadmap](jam-roadmap.en.md) · [Progress](jam-campagne.en.md#j57a)

**Tested in emulation** on Play+ 1.3.0 and Play 1.6.0 (RT and K66). The screenshots below come from B01. The [J19 beta](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) predates Auto Fill. Hardware and listening checks are pending.

## A turnaround every fourth pass

Start with a copy of a project. Use 16-step tracks playing forwards at **1/1** speed on their first variation. Leave **Pulse Tools** and **Live Rec** off.

1. Place a kick on step 1 of **Sample 1**. On **Sample 2**, place snare hits on steps 13 and 16. Leave their probability at 100%.
2. Hold step 13, press **Shift** and turn **Chance** to **No Fill**. Release everything. Repeat on step 16 and choose **Fill held**.
3. With playback stopped, open **Menu → Jam → Auto Fill**. Choose **Sample 1**. Use **Back** to return to the grid and start playback from step 1.
4. Listen for eight passes. The snare should play on step 13 for three passes, then on step 16 on the fourth. The sequence repeats, with another turnaround on pass eight. The kick stays in place.

**Sample 1** sets the length of a pass for all tracks. Choose any reference from **Sample 1** to **Sample 8** or **MIDI 1** to **MIDI 8**. Each track counts its own grid steps, including rests. **Repeat** hits and notes played on the keyboard leave the count unchanged. With a 16-step reference, Fill covers steps 49 to 64 from the start, even on a 15-step track. On that track it starts on step 4 of its fourth local pass. Microtiming still applies.

<p>
<a href="../screens/jam/b01-reference.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-reference.png" width="49%" align="top" alt="Auto Fill · Sample 1 sets the pass length" title="Auto Fill · Sample 1 sets the pass length"></a><a href="../screens/jam/b01-fourth.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-fourth.png" width="49%" align="top" alt="Auto Fill · fourth pass of MIDI 8" title="Auto Fill · fourth pass of MIDI 8"></a>
</p>

## Take over by hand

On the grid, with no step held, hold **Shift** and touch **Chance** without turning it. You can release Shift. [Manual Fill](jam-j16.en.md) adds to the scheduled passes without shifting them. Lift your finger from Chance to end the manual Fill. If **Fill off** appears during the fourth pass in B01, Auto Fill still runs to the end of that pass. [B02](jam-b02.en.md) shows **Fill released** when you release the manual control.

- **Fill held** lets a step through during Fill and **No Fill** outside it. Chance still applies afterwards. With no Fill conditions or active mirror, the fourth pass can sound the same as the others.
- To make a MIDI bass answer, set **Line → MIDI 1**, **Advance → Hits Mirror**, **Groove → Push 3** and **Phrase → Rise 5** in **Jam**. During Fill, [Hits Mirror](jam-j21.en.md) reverses velocity and pitch offsets while keeping its place in the phrase.
- During an [On Fill](jam-j20.en.md), [Fill Follow](jam-j22.en.md) or [Fill Stack](jam-j62.en.md) preview, **only the previewed track** uses manual Fill alone for its rhythm, conditions and mirror. Other tracks keep Auto Fill. Plain **Follow** plays the preview continuously.

## Restart or switch off

| Message | What to do |
|---|---|
| **Fill on turn 4** | You chose a reference while stopped. Jam checks the tracks when playback starts. |
| **Stop to arm** | You changed the reference during playback. Stop, wait for the display to show playback has stopped, then restart from step 1. |
| **Manual Fill only** | The count was interrupted. Check the settings below, then stop and restart. |
| **Auto Fill Off** | Automatic passes are off. You can still trigger Fill by hand. |

Check **all 16 tracks, including empty ones**. Each must start on step 1, play forwards at **1/1**, stay on its first variation with no change queued and keep its length of 1 to 64 steps. Turn off **Reverse**, **Live Rec** and effects that change playback order or speed, including **Perform → Rearrange**. A pattern change can suspend Auto Fill without a message. MIDI **All Notes Off** (CC123) can also interrupt the count.

## Quick restarts

Press **Stop**, then **Play**. The first pass starts without a Fill, even if you stopped during the previous Fill. On the fourth pass the automatic accent returns. Jam checks for a stop when you press Play, even if the screen has had no time to refresh. Repeated notes still count as one step.

The [transport test](../cfw/tests/vdev_j57_order.py) checked a 1 ms stop, a stop during the automatic pass and a normal restart. With **Live Rec** active, the same press keeps Fill manual. A MIDI All Notes Off message can interrupt an active count. It cannot start one by itself.

To exit, release Chance and choose **Auto Fill → Off**. This session setting leaves steps untouched and returns to **Off** when you open a project, including [factory sets and older projects](jam-j44.en.md). Conditions you added to steps remain in place. Set them to **Gate Off** to hear both hits on every pass. **Shift + Back** undoes the last step edit.

<p>
<a href="../screens/jam/b01-stop-to-arm.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-stop-to-arm.png" width="49%" align="top" alt="Auto Fill · change the reference while playing" title="Auto Fill · change the reference while playing"></a><a href="../screens/jam/b01-disabled.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-disabled.png" width="49%" align="top" alt="Auto Fill · return to manual Fill" title="Auto Fill · return to manual Fill"></a>
</p>

If in doubt, leave the transport stopped before restarting. With an external clock, check all four passes on a copy. If Jam misses both the stop and the MIDI All Notes Off message, the count can continue from its old position.

[Historical B01 emulator kit](jam-b01-install.en.md) · [Send a test report](TESTING.md#send-a-test-report)
