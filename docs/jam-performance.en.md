# J18 · Audio workload and optimization priorities

> Historical reference. See [C23 results](jam-campagne.en.md#c23), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c23-install.en.md).

> **J19 · Do not rely on Audio CPU on Play+ or Play RT.** In emulation the engine counter adds block start timestamps. The header may show `CPU --` or a misleading percentage. On K66 the average hides peaks. [J19](jam-j19.en.md#cpu)

> These results and proposals refer to J18. See [J19 MIDI fixes, measurements and tests](jam-j19.en.md).

[Functional tests](jam-tests.en.md) · [Preparing the Play+](jam-j18-install.en.md)

**Keep the tested J18 build for the first trial.** These measurements help prioritize further work. They establish neither on-device timing nor updater reliability. This study did not use physical hardware.

## What you can do with the current build

- **Return to the grid after checking USB Audio → Outputs.** On Play+, the meters scan 28 channels of 128 frames each, adding 3,584 values per block. Leaving this page turns off that calculation while USB mixing continues.
- **Start with one track and add effects one at a time.** Three notes sent on one channel in the same block with eight Echo repeats each require 48 events. The queue holds 32 because each repeat needs an attack and a release. In our test all three original attacks got through, but only the first two notes repeated. Missing echoes can result from queue capacity.
- **Watch Menu → Jam → Audio CPU** with the same pattern while adding USB, synths, filters, reverb and long streamed samples. [This meter](jam-j11.en.md) averages about one second. A block of 128 frames at 44.1 kHz lasts about 2.90 ms. Even a low average can hide a missed deadline. Listen for glitches, then test Stop and restart on the same note. End the trial at the first dropout or stuck note.

## Isolated measurements on ARM code

The J18-labelled builds have SHA-256 prefixes `7fab5b706531` for Play+ 1.3.0 and `372a67ed393f` for the universal Play 1.6.0 file. Each Play column runs that board’s own code. The earlier [J18 builds](jam-tests.en.md) had different version strings.

The [probe](../cfw/tests/vdev_jam_cost.py) counts Unicorn 2.1.4 `UC_HOOK_CODE` instruction callbacks per invocation. It runs the compiled functions on a booted virtual device with controlled inputs. The counts give no cycle, time or CPU percentage estimate. Each row represents a separate call. Adding them would misrepresent a complete audio block.

| Call | Play+ | RT | K66 |
|---|---:|---:|---:|
| MIDI tick, before any notes | 227 | 246 | 235 |
| MIDI tick, after a note, empty queue | 484 | 506 | 495 |
| Plain attack | 421 | 445 | 401 |
| Release with empty history | 950 | 978 | 934 |
| Echo, first attack | 1,982 | 2,054 | 2,010 |
| Echo, second attack | 3,005 | 3,077 | 3,033 |
| Echo, third attack, queue full | 3,086 | 3,150 | 3,106 |
| MIDI tick, 32 future events | 580 | 602 | 591 |
| MIDI tick, two repeats due | 638 | 662 | 651 |
| CC123 with two active repeats | 564 | 572 | 561 |
| First MIDI tick after CC123 | 1,119 | 1,181 | 1,170 |
| Sample reader, no LFO update due | 113 | 116 | 105 |
| Same reader, LFO update due, no mappings | 4,845 | 5,026 | 5,017 |
| USB mix, output meters off | 2,984 | 2,987 | 2,987 |
| Same mix, output meters on | 33,872 | 27,257 | 5,197 |

The test calls `cfw_mfx_msg` and `cfw_mfx_tick` directly at 120 BPM. A recorder replaces the Jack driver. Synthetic calls start with interrupts enabled. The masked counts use the CPSR I bit, which represents PRIMASK in the [virtual device](../cfw/vdev/vplay.py). The probe skips 42 idle blocks by advancing the clock before the first repeats. It checks both echo releases at CC123.

The LFO cases invoke the same sample reader with no modulation mapped. The probe also checks all 16 combinations of four LFO mappings on the last target of the last sample track. The USB test feeds fixed values with silent host input and checks stereo output and meter levels. These tests omit USB transport, driver costs, cache contention and interrupt races.

## Development priorities

Two independent working copies tested loop unrolling. The compiler groups iterations to reduce branching. **Neither change ships in J18.** The Play+ results below are callbacks per invocation. With A, the empty-queue tick after the first note also drops from 506 to 386 on RT and from 495 to 375 on K66. Variant B was tested on Play+ only.

| Trial | J18 | Variant | Function size |
|---|---:|---:|---:|
| A · [MIDI FX](../cfw/src/midifx.c), empty queue after the first note | 484 | 364 | +128 bytes |
| A · Same call, 32 future events | 580 | 460 | same function |
| B · [LFO](../cfw/src/mod.c), update without mappings | 4,845 | 2,765 | +4 bytes for `any_amt` |
| B · [USB](../cfw/src/usbaudio.c), meters on | 33,872 | 26,707 | +80 bytes |
| B · Same mix, meters off | 2,984 | 2,986 | same function |

1. **Start with LFOs when samples are playing.** Whenever an update is due, `lfo_write` checks 10 targets on 8 tracks, up to 4 mappings per pair. Variant B adds `#pragma clang loop unroll(full)` before the loop in `any_amt`. Keep phases running while unmapped and restore the base value after the last mapping is removed.
2. **Target the meters if Outputs must stay open.** B also adds `#pragma clang loop unroll_count(4)` before the 128-frame loop reading `USB_STEM` in `cfw_usb_mix`. Keep processing USB input at zero through gain. Effect sends, recording and silence detection can depend on it. This variant adds two callbacks with the page closed.
3. **Reduce routine MIDI work before changing the queue.** A applies only `#pragma clang loop unroll_count(4)` to the 32-event scan in `cfw_mfx_tick`. The scan retains its order. All 12 [MIDI interrupt tests](../cfw/tests/midi_interrupt.py) pass on this Play+ variant. The appended block has 136 fewer bytes free with A and 80 fewer with B. The impact of changed code placement needs hardware measurements.
4. **Handle bursts separately.** With a full queue, `later` may inspect up to 8 × 32 slots per note. Before shortening that path, test slots being freed concurrently and fragmented queues. Here a plain release crosses three protected sections. Play+ counts are 296 for history, 173 for chords and 59 for deferred releases. An out-of-sync free-slot cache could leave notes stuck.

Cross-review with Claude Fable at high effort prompted a check of the Play+ machine code. Clang already moves `fld(c, ECHO_COUNT)` outside the loop in `play`. This build writes `ch` last for each event. That does not guarantee atomic publication of an attack and its release across two execution contexts.

## Constraints to keep

- [Pulses](../cfw/src/jam.c) prepares up to 64 positions when you turn the knob. The sequencer looks up the result. Keep the table update protected and preserve Cycle changes on a silent first step.
- If the display lags, profile the [isometric keyboard](../cfw/src/iso.c) separately. Its 128 pads use just 37 possible scale offsets, from 0 to 15 + 7 × 3. A temporary table could avoid repeated searches during a refresh. It would need rebuilding when the track, scale, root or base note changes. This idea is unmeasured.
- [Loop](../cfw/src/jam_loop.c) allows two attacks per external MIDI output and four on the synth path per block. That local budget does not cover other effects or note releases. Preserve pair ordering and releases at Stop. Keep driver calls outside masked sections.
- Play+ and RT use a Cortex-M7. Their USB paths differ, with 28 and 22 channels respectively. K66 uses a Cortex-M4, stereo USB and a fixed MIDI FX memory region. The appended blocks have 7,756, 6,200 and 9,588 bytes left respectively. RAM, stack and the fixed filter and reverb slots have separate limits.
- On Play+, the development-only `audio_render` measurement starts after `fw_usb_push` and ends before `cfw_usb_mix` in [hooks.c](../cfw/src/hooks.c). To qualify a change, also measure the entire interrupt and the longest interval between blocks. Use the same project, tempo and connections. Compare attacks, releases, audio output and behavior during card reads.

## Reproduce

From the repository root, install the [dependencies](DEVELOPING.md), then run this script with both official firmware files available locally. It keeps both images and their matching link maps in a temporary directory and runs each profile on a separate virtual card. These measurements used the firmware sources at `f1f97d3`, Apple Clang 17.0.0 and `-Oz`. A different compiler version may change the results.

```sh
(
set -e
unset VPLAY_DIR VPLAY_DROP_APPENDED CFW_MEASURE CFW_TEST
export CC=clang CFW_RELEASE=1
work=$(mktemp -d)
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$work/plus"
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out "$work/play"
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image="$work/play/PolyendPlay_FreePlay.ppf"
    if [ "$profile" = playplus-1.3.0 ]; then
        image="$work/plus/PlayPlus_FreePlay.ppf"
    fi
    VPLAY_PROFILE="$profile" python3 cfw/tests/vdev_jam_cost.py "$image"
done
)
```
