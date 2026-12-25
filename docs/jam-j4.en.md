# J4 · Swap Steps, Scatter Steps and In Scale+

[Français](jam-j4.fr.md) · [Tested revision](https://github.com/Malakof/freeplay/tree/58298924104859b9a7534e4875ab1c13613d8435) · [J3, Echo and Thin Out](jam-j3.en.md)

These three [Randomize modes from envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c) work on both sample and MIDI tracks in FreePlay. The screenshots come from the virtual Play+ panel. So far, testing on Play 1.6.0 (RT and K66) and Play+ 1.3.0 has been limited to emulation.

## Try all three modes

1. On a 16-step MIDI track, enter eight notes on the odd steps from 1 to 15. Use different pitches so you can hear the swaps. Tap the rightmost select pad in that row to reselect the entire track, including the rests.
2. Touch **Randomize**. Press the lower key to the left of the screen to select **Type**, then turn the knob. After **Thin Out** you’ll find **Swap Steps**, **Scatter Steps**, **In Scale+** and **In Scale**, in that order.
3. Return to the top row and turn up the amount as the pattern plays. In **Swap Steps** and **Scatter Steps**, turquoise pads show where moved notes will land. Other steps retain their usual colours.
4. Turn the amount back to **0%** to restore the original phrase. To keep the variation, press the physical **Save** key to the right of the knobs. On this page, Save applies the variation to the pattern (**Apply**). The amount resets to zero. To undo, press **Back** to leave the page, then **Shift + Back**.

| Swap Steps | Scatter Steps | In Scale+ |
|---|---|---|
| [![Select Swap Steps on MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps.png) | [![Select Scatter Steps on MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps.png) | [![Select In Scale+ on a sample track](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/in-scale-plus.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/in-scale-plus.png) |

### Change the notes and keep the rhythm

**Swap Steps** shuffles the active steps. In this example, the notes still fall on the odd steps. At 50%, four notes trade places. At 100%, all eight move. If two sounds are identical, you may never hear the swap. You need at least two eligible active steps.

### Move the accents and rests

**Scatter Steps** fills empty steps in the selection first. At 100% in this example, all eight notes land on the even steps from 2 to 16. If there are no gaps, nothing moves. Try **Swap Steps** instead.

Even with just one gap, every note picked to move changes position. For example, A B C – can become B C – A. In the [edge case reported to envyu](https://github.com/envyuu/play-envyu/issues/10), B and C could stay in place.

The screen shows the type and amount. Watch the pads to see where the notes go. In the example at 100%, ● marks an active step and · a rest.

| Row | 1–4 | 5–8 | 9–12 | 13–16 |
|---|---|---|---|---|
| Original | ● · ● · | ● · ● · | ● · ● · | ● · ● · |
| Swap Steps | ● · ● · | ● · ● · | ● · ● · | ● · ● · |
| Scatter Steps | · ● · ● | · ● · ● | · ● · ● | · ● · ● |

| Swap Steps settings | Scatter Steps settings |
|---|---|
| [![Swap Steps preview](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps-preview.png) | [![Scatter Steps preview](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps-preview.png) |

Both modes apply the percentage to the eligible active steps on each track and round to the nearest whole step. Any amount above zero moves at least two steps for Swap or one for Scatter, provided there are enough eligible steps and gaps for that mode. Each track gets its own random draw.

Step settings travel with the note, including velocity, note length, CCs, conditions, repeats and microtiming. Lock-only trigs, MIDI **No Note** steps, steps outside the selection and steps beyond the track length stay in place. When a note fills a gap, any hidden settings in that gap move to the step left empty. A playback condition can still keep a note from sounding.

### Bring in notes from outside the scale

**In Scale+** picks a new pitch within an octave of the original note. It uses the track’s scale and root note, or the project’s if the track inherits them. The amount sets the chance of changing each note. Above 50%, a second draw can take the note outside the scale.

| Amount | Chance of changing each note | Expected share of changed notes outside the scale |
|---|---:|---:|
| 50% | 50% | 0% |
| 75% | 75% | 12.5% |
| 100% | 100% | 25% |

These are probabilities. The actual proportions can vary from pattern to pattern. If **Scale Filter** is on, the scale is chromatic or no out-of-scale note is available, you’ll get the same result as **In Scale** with the same seed. Lock-only trigs and **No Note** steps stay unchanged.

For more on the physical controls, see the [Play+ manual, Randomize](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/15093924/Polyend-Play-Manual-1v2b.pdf#page=174).

## Projects and earlier firmware

J4 adds no fields to the project file format. The preview stays in RAM. **Apply** updates the pattern and existing step settings. Keep a separate copy of the project and read the [J3 compatibility notes](jam-j3.en.md#projects-and-earlier-firmware) before switching firmware versions. Downloads from the original FreePlay project do not include J4.

## Tests on all three profiles

All 784 checks passed on the ARM builds below. This includes regression tests from earlier releases and 12 extra MIDI checks on Play+.

| Check | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Build and verification | 7/7 | 7/7 | 9/9 |
| Swap and Scatter, pads, Jack output, Apply and Undo | 29/29 | 29/29 | 29/29 |
| Live turns and Apply during playback | 6/6 | 6/6 | 6/6 |
| Memory allocation and inactive startup | 3/3 | 3/3 | 3/3 |
| Sample folder colours and preview | 13/13 | 13/13 | 13/13 |
| Guide walkthrough using the panel controls | 4/4 | 4/4 | 4/4 |
| Swap and Scatter on 16 tracks of 64 steps | 10/10 | 10/10 | 10/10 |
| In Scale+, probabilities and filters | 16/16 | 16/16 | 16/16 |
| Echo controls and Jack output | 17/17 | 17/17 | 17/17 |
| Thin Out, playback, pads, Apply and Undo | 31/31 | 31/31 | 31/31 |
| Thin Out, 1,024 active steps | 4/4 | 4/4 | 4/4 |
| Pattern change with the pads during preview | 4/4 | 4/4 | 4/4 |
| Other MIDI effects, Stop and release | 33/33 | 20/20 | 20/20 |
| Saving ARP and Echo settings across a restart | 3/3 | 3/3 | 3/3 |
| Sample Randomize | 31/31 | 31/31 | 31/31 |
| Scale, duration and arpeggio variations | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Note duration at the Jack output | 1/1 | 1/1 | 1/1 |
| Audio comparison with stock firmware | 2/2 | 2/2 | 2/2 |
| Additional MIDI checks | 12/12 | — | — |

The MIDI test compares preview notes with Jack output after Apply, then checks every byte after Undo. A separate scenario turns the knob and applies the change during playback, then checks that each Note On has a matching Note Off. The five screenshots are identical across all three profiles.

The scale test uses 512 seeds per setting. At 50%, none of the 261 changed notes fell outside the scale. The counts were 2 out of 266 at 51%, 39 out of 387 at 75% and 112 out of 512 at 100%. With effects off, the audio tests compared the overlapping samples with stock firmware, with and without parameter locks. Both comparisons matched bit for bit.

### Load and space available

The main loop calculates the moves. The sequencer looks up the source position without taking the edit lock. Before Apply, the firmware checks that each position has a unique source on its own track. It edits one track at a time using a single 38-byte scratch buffer. The two preview maps together use 1,800 more bytes of RAM than in J3.

At test project startup, the maps fit in FreePlay’s 65,536-byte arena with 52,768 bytes remaining on Play+ and 52,856 on Play RT. On Play K66, the stock allocator could still supply an additional 4,096 bytes at startup and in a separate run after three WAV loads and eight sample trigs. These measurements depend on the project. On all three profiles, the incomplete startup test goes straight to stock playback without reading the map.

| Emulated ARM instructions | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Swap · first calculation with pad refresh | 592,032 | 612,253 | 599,786 |
| Swap · last step lookup | 181 | 190 | 180 |
| Swap · Apply on 16 tracks | 437,721 | 453,409 | 449,898 |
| Swap · longest edit lock on one track | 14,322 | 14,393 | 14,389 |
| Scatter · first calculation with pad refresh | 587,388 | 607,281 | 594,966 |
| Scatter · last step lookup | 181 | 190 | 180 |
| Scatter · Apply on 16 tracks | 480,681 | 496,041 | 492,682 |
| Scatter · longest edit lock on one track | 20,300 | 20,368 | 20,364 |

| Extension block, bytes | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Capacity | 143,360 | 65,536 | 71,936 |
| Free before padding | 9,204 | 7,624 | 10,708 |

The free space figures refer only to this flash block. Instruction counts do not measure actual latency or audio headroom. Long playback with an external clock, held notes, pattern changes and SD streaming still needs testing on hardware.

### Reproduce the tests

Use the [J1 build commands](jam-j1.en.md#tests-on-emulated-firmware) on the J4 revision. These tests use a fresh temporary directory per suite and image.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
    fi
    for test in steps steps_live steps_memory steps_panel steps_dense colors scale_plus echo_styles thin thin_dense thin_pattern midifx arp_restart rnd generative response length; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

SHA-256 hashes of the local test images

- Play+ 1.3.0 · `c91cd18e747ab48f210f1ba5679d508339a1b1c4462cbde19281ff348f498ea7`
- Play 1.6.0, RT and K66 · `fa6e7ad424744c4ba864fc25dc795f763820dc09f4e074a377d9759f80133b34`
