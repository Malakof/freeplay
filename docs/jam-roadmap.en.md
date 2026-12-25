# After J10 · What would make the Play+ better for live performance?

[Français](jam-roadmap.fr.md) · [J5–J10 tests](jam-tests.en.md) · [Original ranking](jam-playplus.en.md) · [Fork guide](../README.md)

**Start with randomness you can replay.** Take a 16-step bassline, vary the gate lengths of just five attacks and hear the same variation on every pass. Freeze a take you like, then reroll only the lengths. This T‑1 idea offers a lot of musical control with few extra controls on the Play+.

Numbers after J10 are proposals. The fork adapts all thirteen entries in the original envyu shortlist. Other features and settings remain open. The reference is [envyu f82b95f](https://github.com/envyuu/play-envyu/tree/f82b95f) for the Play K66. This comparison uses published guides and code. Hardware remains untested. Difficulty estimates cover engineering work and risk across three profiles, with no schedule implied.

## What is already available

| Base | Features to reuse |
|---|---|
| Play+ | [Euclidean and random Fill][fill], [Repeat including Fade and Raise][repeat], [Chance, Group With Last and loop rules][chance], [track variations][variations], [MIDI Perform, finger drumming and USB access][poly]. |
| FreePlay | [Lock trigs, three Chance/Action pairs, per-track scales, Harmonize, four-LFO matrix, arp, echo, waveform, USB recording and tap tempo](../README.md#upstream-freeplay-guide). |
| Fork | [Play+ transient detection](beat-slicer.md), [Call & Response](jam-j1.en.md), [scale and length](jam-j2.en.md), [Thin Out](jam-j3.en.md), [step placement](jam-j4.en.md), [accents, timing and melodic walks](jam-j5.en.md), [selection](jam-j6.en.md), [echoes](jam-j7.en.md), [CC Motion](jam-j8.en.md), [per-step arp and Strum](jam-j9.en.md), [reversible MIDI loop](jam-j10.en.md). |

The comparison uses the [Play+ OS 1.3.0 a manual][manual13] and [official 1.3 release notes][poly]. A proposed addition has no direct equivalent identified in these references or in the branch. Proposed gestures still need checking against the actual grid.

## Suggested order

| Proposal | Outcome | Difficulty |
|---|---|---|
| J11 | Complete envyu Perform options. Restore stock pads on demand and make selection retention optional. | Low to medium |
| J12 | Looping Random for MIDI length, then velocity. Freeze, reroll, commit and undo. | Medium |
| J13 | Hands-free ARP Latch. Limit the first version to the grid keyboard if source attribution is reliable. | Medium |
| J14 | Cycles. Four parameter variations over one track, without duplicating steps. | Medium to high |
| J15 | Voicing. Transform a chord before block playback or Strum. | Medium to high |
| J16 | Neighbour track conditions and momentary Fill in Chance. Two ways to make drum parts interact. | High |
| J17 | Groove and Phrase with independent lengths. Grid preview first, then continuous playback. | Medium for preview, very high for continuous playback |
| J18 | Live Pulses and Rotate with protected steps. Commit to an empty variation after confirmation. | High |

Fable high ranks **Latch, Random, Cycles, Voicing** as the first MIDI candidates after hardware validation. I put envyu options first to make it easy to restore familiar controls, then Random before Latch to prioritise generation. If keyboard and sequencer input cannot be separated, move directly to Cycles. Live drum synthesis follows these priorities.

## Ideas from the Torso T‑1

Sizes and gestures below are proposed FreePlay choices. Links describe the original principles.

| Idea | How to play it on Play+ | Added value and decisive test |
|---|---|---|
| [Random and Rate][random] · J12 | Choose **Loop Random** under Randomize, a target and a length of 1–16 values. Turn to set depth. Reroll the selected target independently. | A fixed seed per target repeats the same curve. Check ten identical passes. At 0% the original must return exactly. Save prints the preview, Undo removes it. Start without adding MIDI traffic. |
| [Cycles][cycles] · J14 | Give a bass track four successive states. Play the base, shorten notes, restore the base, then open an external filter or shift up a degree. | Store only offsets over the original steps. Start with length and velocity, then try CC. An edit must propagate to all four states. Test a 15-step track against a 16-step track, Stop and pattern change. |
| [Voicing and Style][voicing] · J15 | Move the lowest resolved chord tone up an octave, or the highest down. Alternate inversions before Strum. [Harmony][harmony] could then move one voice within the scale. | Harmonize already creates chords. Here their register changes. Check notes 0 and 127, duplicate pitches, note releases and the internal synth. |
| [Groove][groove] and [Phrase][phrase] · J17 | Set three accents and five scale-degree offsets over 16 steps. Advance the two counters on attacks that actually play. | Beat Accent and Scale Walk already add variation. Independent contour lengths let them drift. With an attack on every step, the contours realign every 15 attacks and match the grid again after 240 steps. Check rests and J10 capture. |
| [Pulses and Rotate][pulses] · J18 | Keep the first kick and a forced rest. Move from 3 to 7 hits over 16 steps and rotate free hits during playback. | Recalculate reversibly while playing. [Manual steps][manual] inspire the protected positions. Clamp density to free positions and preserve locks on protected steps. |
| [Temp][temp] · Medium | Hold a page key to shorten notes and increase velocity proportionally on several tracks. Release to return, or commit to a free variation. | Extend preview across parameters. Restore track differences and the latest intentional edits on page change, Stop or track removal. |
| [Time and Pace][pace] + [Repeats and Ramp][ramp] · High | Play six progressively closer, softer rebounds from one trigger. Optionally cut the tail at the next step. | Fade, Raise and Swell already cover dynamics. Independent spacing curves add the new control. Test peak throughput, every note release and Stop. |
| [MIDI FX track][fx] · Very high | Play a chord on an external keyboard, gate it to the pulses and send it to a chosen output channel. | Start with distinct input and output and no return path. Check doubled USB/Jack paths and clock loss. Defer until port capacity is measured. |

## Remaining envyu gaps

| Difficulty | Port or adaptation | Use and constraint |
|---|---|---|
| Low | [Keep Selection][settings] and J6 lights | Add a switch. When off, let Polyend handle selection. Distinguish engines by colour even when muted. |
| Low | [Unipolar LFO][lfo] | Open the filter upwards from its base setting, or downwards with negative depth. Keep older projects bipolar. |
| Low to medium | [Classic / Creative FX Mode][envfx] · J11 | Give Delay, Reverb and Loop back to the original mode on demand. End held scene notes and restore CCs before switching. Keep J10 behaviour as the fork default. |
| Low to medium | [Color Mode and CPU Meter][settings] | Two accessible palettes and a load indicator. Preserve brightness differences for selection, mute and playback. Measure the meter’s own overhead. |
| Medium | [Fixed][fixed] | Select one snare sample for all existing and future trigs while keeping timing and velocity. Add preview, Undo and an explicit rule for steps with a sample lock. |
| Medium | [Eight LFOs and Multi LFO][env] | Add a second bank to the fork’s four LFOs. Assign by track or reuse the last selected LFO. Test migration of the first four and load with all eight active. |
| Medium | [Menus, engines and preferences][env] | Engine and USB shortcuts, per-project settings and safe reading of legacy files. Keep FreePlay’s visual pages. Test Back and switching projects during playback. |
| Medium to high | [Beat Slicer on Play](beat-slicer.md) | Extend Play+ transient detection to RT and K66. Measure analysis time, temporary storage and cancellation during long sample playback. Manual slicing remains available. |
| High | [Filters][filter] | Evaluate Notch, Ladder, MS‑20 and Vowel separately. Low-pass, high-pass, band-pass and 12/24 dB slopes already exist. Compare levels, resonance and eight-track load. |
| High | [USB and Norns][env] | Compare pre/post-fader and effect return routing by profile. Norns controller mode also requires [play-norns](https://github.com/envyuu/play-norns). Check that leaving it restores the pads. Reuse existing Play+ USB storage. |
| Very high | [Live DS drums][ds] | The [desktop kit generator](jam-j1.en.md#ds-drums-without-a-firmware-change) already exists. Start on the unit with Kick and Snare, then Kick 2, Snare 2, Hat, Clap, Cowbell and Tom. Add editing, mutation and project recall. Measure load before adding modulation. |
| Very high | [Granular][granular] | One track, a short sample and a fixed grain limit. Control density, position, jitter and direction before drawing the view. Stress with streaming and MIDI together. |

Startup, integrity checks and transfers specific to envyu require separate board-level evaluation. Its USB fixes do not establish corresponding FreePlay defects. Capacity limits differ too. Increasing J10 loop memory or stacking effects should wait for throughput measurements.

## Other instruments

| Inspiration | Musical adaptation | Difficulty and test |
|---|---|---|
| [Circuit Rhythm, Mutate][mutate] | **PLACE → Shuffle** would redistribute only slice numbers among active steps. Vary a break while keeping snare timing and accents. | Low to medium. Stable preview and one Undo, cuts unchanged. |
| [SL MkIII, Latch][latch] · J13 | Hold a chord, release it to use both hands and replace it with the next chord. | Medium. Perform already latches effects. Only hold keyboard notes here. Stop and project changes must release Jack and USB even when channel numbers match. |
| [Digitakt II, NEI and FILL][nei] · J16 | A percussion part answers only when the previous track’s last condition passed, or failed. Hold Fill to allow end-of-bar rolls. | High. Define ordering for simultaneous triggers and reset on Stop. Distinguish these from same-track Group With Last and the Fill button that writes a pattern. |
| [Digitakt, LFO TRG][trg] | Restart a filter envelope with each kick. | Medium to high. Reserve an LFO for the track or isolate phase. A hit must leave other tracks’ modulation alone. |
| [Octatrack, scenes][octa] | Two A/B states for four chosen CCs. Move between them with the encoder and return on release. Try opening the filter while reducing reverb. | High. Deduplicate destinations by port and channel, limit traffic and guarantee both endpoints. |
| [Live, Follow Actions][follow] | After four passes, use two weights to choose between repeating or switching to another variation. | High. Give a manual selection priority and never jump to an empty slot. |

## Before installing or expanding

- **Hardware measurements.** On a project copy, prioritise Stop and restart, power cycling, SD recall, simultaneous Jack and USB, active CCs and pattern changes. The K66 test bench stalled because accelerated calls omitted UART interrupts. With interrupts, all 831 expected bytes went through in emulation. Cable saturation remains unmeasured.
- **Space.** The [report](jam-tests.en.md) distinguishes RAM from the appended code block. This block has 8,892 bytes left on Play+, 7,320 on RT and 9,808 on K66. Check each region’s limit and the actual change per build. Keep shared features where possible and reduce voices or grain count on the constrained board before making a feature Play+ exclusive.
- **Each stage.** Check gestures against current controls, review design and code, test all three profiles and update both guides. For every generator, check repeatability, undo, legacy projects and note releases. None of the post-J10 proposals are in the tested firmware.

[manual13]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf
[poly]: https://polyend.com/downloads/play-plus-downloads/
[fill]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=152
[repeat]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=72
[chance]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=173
[variations]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=169
[random]: https://docs.torsoelectronics.com/t1/parameter-reference/setup/random-rate/
[cycles]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/cycles/
[voicing]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/voicing-style/
[harmony]: https://docs.torsoelectronics.com/t1/parameter-reference/tonal/pitch-harmony/
[groove]: https://docs.torsoelectronics.com/t1/parameter-reference/groove/accent-groove/
[phrase]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/range-phrase/
[pulses]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/pulses-rotate/
[manual]: https://docs.torsoelectronics.com/t1/core-concepts/per-step-editing/
[temp]: https://docs.torsoelectronics.com/t1/miscellaneous/temporary-control/
[pace]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/time-pace/
[ramp]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/repeats-ramp/
[fx]: https://docs.torsoelectronics.com/t1/tracks-patterns-banks/tracks/
[settings]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/usbmenu.c
[lfo]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c
[envfx]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c
[fixed]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fixed.c
[env]: https://github.com/envyuu/play-envyu/blob/f82b95f/CHANGELOG.md
[filter]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/filter.c
[ds]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/ds.c
[granular]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/granular.c
[mutate]: https://userguides.novationmusic.com/hc/en-gb/articles/25494352385810-Using-Circuit-Rhythm-s-patterns
[latch]: https://userguides.novationmusic.com/hc/en-gb/articles/25626813121298-Using-the-SL-MkIII-s-Arpeggiators-Arp
[nei]: https://elektron.se/wp-content/uploads/2025/03/Digitakt-2-User-Manual_ENG_OS1.10_250320.pdf#page=48
[trg]: https://www.elektron.se/media/2026/10/Digitakt-User-Manual_ENG_OS1.54_260930.pdf#page=49
[octa]: https://www.elektron.se/wp-content/uploads/2024/09/Octatrack-User-Manual_ENG-OS1.40A_220204.pdf#page=54
[follow]: https://www.ableton.com/en/live-manual/12/launching-clips/
