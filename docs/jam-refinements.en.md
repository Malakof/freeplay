# After J18 · Three refinements for live playing

> Historical reference. See [C24 results](jam-campagne.en.md#c24), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c24-install.en.md).

> These results and proposals refer to J18. See [J19 MIDI fixes, measurements and tests](jam-j19.en.md).

[J18 guide](jam-j18.en.md) · [Roadmap](jam-roadmap.en.md) · [Tests](jam-tests.en.md)

**Proposals for Play+ and both Play boards. None ships in J18.** Following an independent review by Fable and a source check, **On Fill** is the first pick. Prepare a transition while the original beat plays, then bring it in with a touch.

## 1. Play Pulses only while holding Fill

Choose **Jam → Pulse Tools → On Fill**. Put one kick on step 1 of a 16-step track, select the whole track and turn **Shift + Track Length** four clicks clockwise. The pads show five planned hits. You still hear the original kick.

With no step held, hold **Shift**, touch **Chance** without turning it, then release Shift. Keep touching Chance to hear steps **1, 5, 8, 11, 14**. Lift your finger to return to the original pattern on the next step without restarting the track. Turn **Shift + Move anticlockwise** to discard the plan.

In [`cfw_pulse_source`](../cfw/src/jam.c), [J16 Fill](jam-j16.en.md) selects the original step or the precomputed distribution. Pins and Rotate still work. **On** keeps continuous preview. A **No Fill** condition copied from the original hit can silence the roll. Check note releases when lifting your finger during a long note, then with echo and Strum.

## 2. Make the bass answer in mirror image

On a [MIDI line](jam-j17.en.md), choose **Advance → Hits Mirror**, **Groove → Push 3** and **Phrase → Rise 5**. Enter five notes at MIDI pitch 60 and velocity 80 in C major. Compare two starts after Stop, holding Chance as above for the second take.

| | MIDI pitches | Velocities |
|---|---|---|
| Released | 60, 62, 64, 59, 60 | 104, 68, 80, 104, 68 |
| Fill held | 60, 59, 57, 62, 60 | 56, 92, 80, 56, 92 |

Mid-phrase, the offsets reverse from the next attack without resetting the counter. `cfw_jam_trigger` reads Fill once per step and `cfw_line_param` reverses accents and scale offsets. **Grid** and **Hits** stay unchanged. As in Hits, the pads show no phase. Test a chord, a rest, Stop and a matching release for the actual pitch played. With On Fill also enabled, one gesture drives both effects and J16 conditions.

## 3. Confirm once per touch of Repeat

Once **Shift + Move** has armed an empty variation, turn **Shift + Repeat** clockwise. The first click saves. Further clicks are ignored until you lift your finger from Repeat. In J18, [a second click can reopen preview](jam-j18.en.md). A spare bit in `pulse.touched` tracks the contact. Test two quick clicks, a fresh touch, **Shift + Back** and the integrity of the original.

## Measured footprint

The three prototypes were built separately and together outside the repository from [J18 d112a3b](https://github.com/Malakof/freeplay/commit/d112a3b91a256642e048c37dd7d39f4eb8893437) with Apple Clang 17, `-Oz` and `CFW_RELEASE=1`. Figures are bytes after linking. [J18 f1f97d3](https://github.com/Malakof/freeplay/commit/f1f97d3d6e17164773a110a05784b58ec4a06272) has the same starting margins.

| Flash | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| On Fill | +22 | +20 | +16 |
| Hits Mirror | +62 | +64 | +68 |
| Repeat | +74 | +60 | +64 |
| **All three together** | **+154** | **+144** | **+148** |
| Free before changes across the five font regions used by Jam | 151,352 | 132,114 | 85,142 |
| Free in the appended block, unchanged | 7,756 | 6,200 | 9,588 |

The additions fit in the space freed by font compression. The five regions are separate. [`struct jam`](../cfw/src/jam.h) stays at 4,072 of 4,120 bytes. No extra project fields, screens, timers or MIDI controller messages. Pulses can increase note traffic.

ARM function tests with simulated state covered the 1 → 5 → 1 switch, both mirror directions across 210 positions and the Repeat touch guard on all three profiles. Nine additional virtual grid runs for the prototypes were stopped before completion and are excluded from these results. Latency, audio load, Jack and USB throughput and physical gestures still need hardware tests.

## Two more ideas with estimated costs

- **Pulse Tools → Follow** on all three profiles. With C, E, G on steps 1, 5, 9 and six hits, play **C, C, E, G, G, G** on steps 1, 4, 7, 9, 12, 15. In `distribute`, remember the last unpinned playable original step before redistributing. Until the first one, use the usual source. Test pins, copied conditions and No Note steps. Allow roughly 30–100 bytes of flash for the option and branch in the existing loop, with no persistent state.
- **[Beat](beat-slicer.md) on Play+**. In preview, each **Sample Start** click would jump to the next distinct cut list. The encoder would retain all 16 levels and Shift + encoder would still zoom. With four internal peaks at 30,000, 29,000, 12,000 and 2,500, [`beat_pick`](../cfw/src/beat.c) gives 3, 4 and 5 slices at levels 1, 7 and 13. Check up to 15 levels per gesture, at most 31 peaks each, without rereading the audio. Allow 60–160 flash bytes for the loop and bounds. Test silence, both directions, Cancel and the 500 ms guard before Apply.
