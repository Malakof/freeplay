# FreePlay Jam · Roadmap after J19

[Français](jam-roadmap.fr.md) · [Fork guide](../README.md) · [Hardware checklist](TESTING.md) · [Prototypes](jam-refinements.en.md) · [envyu comparison](jam-j18-envyu.en.md)

**Live performance on Play+ and MIDI come first.** The J19 beta addresses late note releases after Stop and reduces work in selected audio and MIDI routines. J20–J24 are in development. See the [progress log in French](jam-campagne.fr.md) for individual test status. Prototypes cover J25–J27 and J31–J33. Hardware validation is still pending.

## Suggested order

Start with reversible performance gestures in J20–J25. Follow with sound changes and modulation in J26–J30. Address sampler limitations before adding a granular engine. Measure audio peaks and MIDI throughput in parallel starting with J19.

| Stage | Feature and use | Estimated difficulty | Decisive test |
|---|---|---|---|
| [J20](jam-j20.en.md) | **Pulses On Fill**. Prepare five hits over 16 steps while the original kick plays. Hold Shift and touch Chance to hear the variation. | Low | On release, resume the original rhythm on the next step without restarting. Check No Fill conditions, long notes, Echo and Strum. |
| [J21](jam-j21.en.md) | **Hits Mirror**. While Fill is held, invert the bass line’s pitch offsets and accents. | Low | Keep phase through a rest and a chord. Release the pitch that actually played. Check with J20 active too. |
| [J22](jam-j22.en.md) | **Repeat and Pulses Follow**. Confirm a copy once per touch. Follow and Fill Follow let new hits inherit the most recent unpinned playable step. | Low to medium | Two fast turns produce one copy. A fresh touch rearms Repeat. Check pinned rests, locks and Undo. |
| [J23](jam-j23.en.md) | **Unipolar LFO** inspired by [envyu][lfo]. Open a filter from its base setting or close it with negative depth. | Low | Check both directions with Drift and a sine wave. An older project keeps its bipolar modulation. |
| [J24](jam-j24.en.md) | **Jam LED palettes** inspired by [envyu][settings]. Distinguish pinned hits and rests, previews and Perform flashes. Selection and engine colours remain open. | Low to medium | Test red/green and blue/yellow variants on physical LEDs, including Groove and Pulses indicators. |
| [J25](jam-j25.en.md) | **Slice Shuffle** inspired by [Circuit Rhythm][mutate]. Redistribute slice numbers across active steps in PLACE. | Low to medium | Compare proposals with REROLL. Check that rests, accents and cuts stay intact. Undo in one gesture, then redo the same draw. |
| [J26](jam-j26.en.md) | **[Fixed Sample][fixed]**. Replace the snare on existing and future steps of one track. | Medium | Preview changes, flag sample overrides and preserve velocity and microtiming. Check Undo and reload. |
| [J27](jam-j27.en.md) | **[LFO TRG][trg]** inspired by Digitakt. Restart filter movement on every kick. | Medium to high | Isolate track phase so a kick leaves a bass line sharing the same LFO untouched. Retain Off and Play modes. |
| J28 | **[Temporary Control][temp]** inspired by Torso T‑1. Shorten notes and raise velocity across several tracks while holding a control. | Medium | Restore track differences and intentional edits on release, Stop or a page or pattern change. Saving while held keeps the base. Only an explicit copy to a free variation retains the effect. |
| J29 | **LFO to MIDI CC**. Continuously modulate an external synth’s filter. Start with one CC on one output. | Medium to high | Cap messages per second, remove duplicates, prioritise Note Off and restore the last known value. Check Jack and USB on the same channel number. |
| J30 | **LFO to Play+ synth macros**. Route one global source to a first internal destination. | High | Check step locks, manual value restoration, patch changes and audio load. Check both original Play profiles for regressions. |

**Historical prototypes.** On Fill, Hits Mirror and the Repeat touch guard were [built together on J18](jam-refinements.en.md). They added 154 bytes on Play+, 144 on RT and 148 on K66. Those figures exclude Follow. For the new [live grid scenarios](../cfw/tests/vdev_fill_live.py), use the matching image and a fresh virtual card per board and suite.

## FreePlay limitations to address

### Modulation and MIDI

- **Four global LFOs.** The [FreePlay matrix](../README.md#lfos-and-matrix) targets samples. Drift, quick mapping with MAP and restart on Play already exist. Sustain and Release also target samples. [Play+ synth patches](jam-j11.en.md) have engine-specific modulation. J23, J27, J29 and J30 extend different parts of this setup.
- **Eight CC slots per channel.** Try additional banks. Switching banks should preserve the controller numbers of existing CC locks and avoid unintended messages. [CC Motion](jam-j8.en.md) already targets up to four channels per port. The device knows the values it sent, not the physical positions of the external synth’s controls.
- **[MIDI Loop](jam-j10.en.md).** Audible tracks share the last 32 sequencer attacks from the most recent beat. Keyboard notes, CCs and generated arpeggios stay outside the capture. Try capturing selected tracks, then a longer history. Measure RAM and throughput before stacking mutually exclusive Perform effects.
- **After Stop.** The [J19 beta](https://github.com/Malakof/freeplay/blob/696d8cd23979957e7d3e17d7a6e7082b322306eb/cfw/src/midifx.c) protects a sounding echo or transposed arp note from a late release after an interrupted arpeggio. It keeps up to four groups of eight notes for about eight seconds. A new attack at the same pitch on the same destination cancels protection. Test same-pitch retriggers, Echo alone, very long gates and the zero release velocity used for deferred events separately.

### Sampler and slicing

| Order | Current limitation | Next improvement and check |
|---|---|---|
| 1 | In J19 a slice pad needs the track to play first. Moving a cut and using APPLY lack Undo. | [J31](jam-j31.en.md) enables audition before Play only for samples fully in RAM. Repeat the test after reloading. [J32](jam-j32.en.md) uses **Shift + Back** to restore the last cut edit and affected step boundaries. Check APPLY on Play+ too. Shuffle only changes assignments. |
| 2 | Several of Beat’s 16 sensitivity settings can yield identical cuts. | [J33 on Play+](jam-j33.en.md) lets **Sample Start** jump to the next distinct result in either direction. All 26 stereo checks passed on a virtual Play+. Check wraparound from 16 to 1, zoom and the delay before APPLY on hardware. |
| 3 | [Beat on Play+](beat-slicer.md) accepts up to 32 slices and less than 256 KiB of resident PCM, about 1.49 seconds of stereo at 44.1 kHz. Manual slicing allows 64 slices. | Analyse in blocks with bounded memory and immediate cancellation. Try a two-second stereo loop, then longer files during playback. Evaluate RT and K66 ports afterwards. |
| 4 | Long stereo samples pitched above roughly note 105 can drop out on Play+. | Measure SD reads and underruns with effects and MIDI active. Compare cards before adjusting buffering. |
| 5 | [Long samples](../README.md#known-limits) lack adjustable loop points. | Add Loop Start and Loop End, then consider a short crossfade. Listen for clicks and check project recall. |

## Remaining envyu gaps

The fork adapts all thirteen entries on the [original shortlist](jam-playplus.en.md). [envyu 0.3.0-beta][env] targets the Rev A K66 Play. Its firmware file is incompatible with Play+. The following proposals complement J23, J24 and J26, prioritising Play+ use.

| Feature | Live use and first step | Estimated difficulty |
|---|---|---|
| Tabbed menus and project preferences | Reach engines and USB quickly. Recall Jam options explicitly with safe defaults for legacy projects. Test Back and switching songs during playback. | Medium |
| Eight LFOs and Multi LFO | Give more tracks independent rates. Try a second bank, assignment by track and reuse of the last selected source. Check the original four settings and load with all eight sources running. | Medium to high |
| **[Granular][granular]** | First sound engine to try after the sampler work. Turn a vocal into a pad on one track with a short sample and capped grain count. Test density, position, jitter and direction during streaming and MIDI playback. | Very high |
| [Filters][filter] | Start with Notch, then evaluate Ladder, MS‑20 and Vowel separately. Compare level, resonance and peaks on eight tracks against the existing 12/24 dB filters. | High |
| USB routing | Compare pre/post-fader sends, effect returns and Windows modes. Reuse Play+ USB audio and storage. Assess startup, integrity and transfer separately per board. | High |
| Norns Mode | Use the grid and knobs with a monome norns running [play-norns](https://github.com/envyuu/play-norns). On exit, release the notes and give the sequencer control of the pads. | High, external hardware |
| [Live DS drums][ds] | Lower priority on Play+ given PERC and the [desktop kit generator](jam-j1.en.md#ds-drums-without-a-firmware-change). Compare Kick and Snare against PERC before Kick 2, Snare 2, Hat, Clap, Cowbell and Tom, mutation, Undo and project recall. | Very high |

## Other instruments

| Inspiration | Idea to explore after the first stages | What to check |
|---|---|---|
| [Torso T‑1, Time and Pace][pace] and [Repeats and Ramp][ramp] | Speed up or slow down six repeats independently of velocity. | Preserve every note release and cut the tail on the next step or Stop. |
| [Torso T‑1, Harmony][harmony] and [Cycles][cycles] | Move one chord voice within the scale after inversion. Then try a scale degree or CC per cycle. | Avoid duplicate or out-of-range pitches. Test 15- and 16-step tracks together. |
| [Torso T‑1, MIDI FX track][fx] | Turn an incoming chord into pulses sent to a chosen output. | Separate input from output, avoid feedback loops and handle loss of clock. |
| [Digitakt, per-step modulation][trg] | After J27, lock LFO depth or retrigger to one step. | Restore the track setting on the next step without disturbing another track. |
| [Octatrack, scenes][octa] | Morph between two sets of four CC values with the encoder. Open a filter as reverb decreases. | Reach both endpoints, limit bandwidth and restore values on release. |
| [Ableton Live, Follow Actions][follow] | After four passes, use adjustable weights to repeat or switch variations. | Give manual selections priority and exclude empty slots. |

## Before installing or expanding

**Measure on Play+.** [J19 Audio CPU](jam-j19.en.md#cpu) can give invalid readings on both M7 boards. The [meter in development](jam-audio-cpu.en.md) distinguishes average and peak load, overruns and rejected echo repeats. Before signing off J27, J29 and J30 on hardware, measure the longest block processing time and count overruns. Before J29, also measure cable throughput and Note Off latency under load. Repeat these checks before rolling out eight LFOs, new filters or Granular. Emulator instruction counts cannot establish hardware CPU headroom. On a project copy, check restarts, SD recall, Stop and restart, pattern changes, CCs, Jack and USB together. The K66 probe with UART interrupts transmitted 831 bytes in emulation. Cable throughput remains unmeasured.

| Profile | Appended block free on [J18](jam-size.en.md) | Appended block free on the J19 beta |
|---|---:|---:|
| Play+ | 7,756 bytes | 6,836 bytes |
| Play RT | 6,200 bytes | 5,864 bytes |
| Play K66 | 9,588 bytes | 10,476 bytes |

J19 figures come from the build reports for SHA-256 prefixes `63a9a0e1d683` and `ca34784b56cf` (Play+ and Play). The first file targets Play+. The second contains both RT and K66 images for the original Play. Free space in the font regions is fragmented and separate from the appended block. Measure RAM and stack usage on each board as well. Favour a shared engine with profile-specific voice or grain limits before considering a Play+ exclusive.

**For each stage.** Have Fable high review the gesture, design and code. Run all three profiles, including extended MIDI tests, interrupts, panel controls and legacy project loading. Check repeatability, undo and note releases. Update both guides and report virtual tests separately from hardware observations.

## What is already available

| Base | Features to reuse |
|---|---|
| Play+ | [Euclidean and random Fill][fill], [Repeat including Fade and Raise][repeat], [Chance, Group With Last and loop rules][chance], [track variations][variations], [MIDI Perform, finger drumming and USB access][poly]. |
| FreePlay | [Lock trigs, three Chance/Action pairs, per-track scales, Harmonize, four-LFO matrix, arp, echo, waveform, USB recording and tap tempo](../README.md#upstream-freeplay-guide). |
| Fork | [Play+ transient detection](beat-slicer.md), [Call & Response](jam-j1.en.md), [scale and length](jam-j2.en.md), [Thin Out](jam-j3.en.md), [step placement](jam-j4.en.md), [accents, timing and melodic walks](jam-j5.en.md), [selection](jam-j6.en.md), [echoes](jam-j7.en.md), [CC Motion](jam-j8.en.md), [per-step arp and Strum](jam-j9.en.md), [reversible MIDI loop](jam-j10.en.md). |

See the [Play+ OS 1.3.0 a manual][manual13] and [official 1.3 release notes][poly].

### Stages tested in emulation

| Stage | Feature | Status or difficulty |
|---|---|---|
| [J11](jam-j11.en.md) | Jam menu, stock effects, selection retention and audio load | Emulator tested |
| [J12](jam-j12.en.md) | Looping MIDI gate and velocity with pattern selection and undo | Emulator tested |
| [J13](jam-j13.en.md) | Isometric keyboard ARP Latch | Emulator tested |
| [J14](jam-j14.en.md) | Four gate and velocity cycles per MIDI track | Emulator tested |
| [J15](jam-j15.en.md) | Per-step inversions, played together or strummed | Emulator tested |
| [J16](jam-j16.en.md) | Neighbour conditions and momentary Fill | Emulator tested |
| [J17](jam-j17.en.md) | Groove and Phrase on the grid or by attack | Emulator tested |
| [J18](jam-j18.en.md) | Live Pulses and Rotate, pinned hits and rests, confirmation on an empty variation | Emulator tested |
| [J19](jam-j19.en.md) | MIDI Stop, audio workload and available space | Beta 1 tested in emulation |

Torso T‑1 adaptations already include [Random and Rate][random] in J12, [Cycles][cycles] for gate and velocity in J14, [Voicing][voicing] in J15, [Groove][groove] and [Phrase][phrase] in J17, and [Pulses and Rotate][pulses] with [pinned steps][manual] in J18. Contours of three and five attacks realign every 15 attacks and match a full 16-step grid after 240 steps. J13 draws on [SL MkIII Latch][latch] and J16 on [Digitakt II NEI and FILL conditions][nei].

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
