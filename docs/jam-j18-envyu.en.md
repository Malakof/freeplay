# What envyu could still add to the Play+

> Historical reference. See [C23 results](jam-campagne.en.md#c23), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c23-install.en.md).

[Roadmap](jam-roadmap.en.md) · [Tests](jam-tests.en.md)

For a MIDI jam I would start with **accessible colours** and **unipolar modulation**. For drum variations I would choose **Fixed**. For sound design **Granular** offers the most distinctive new possibilities. Its audio load needs measuring before expanding it.

This compares the J18 fork with [envyu 0.3.0-beta](https://github.com/envyuu/play-envyu/tree/f82b95f), its [changelog](https://github.com/envyuu/play-envyu/blob/f82b95f/CHANGELOG.md) and [Play+ 1.3.0](https://polyend.com/downloads/play-plus-downloads/). Priorities reflect live use on the Play+. Envyu targets the original Play Rev A K66. Its firmware is unsuitable for the Play+.

## Performance and sound design

| Addition | Value on Play+ | Cost and first trial |
|---|---|---|
| Accessible palettes and engine indicators | Very high on stage. Tell a protected hit, selection and mute apart independently of red/green or blue/yellow hues. FreePlay track colours and J6 lights cover only part of the grid. | Low to medium. Try two palettes and distinct brightness levels under stage lights, including J17 and J18 pads. |
| Unipolar LFO, Drift and quick assignment | High. Open a filter from its current value without dipping below it. Let a texture drift gently. | Low to medium. Preserve old projects and Shift shortcuts. Start with a polarity option. |
| Fixed | High. Swap the snare for the whole track mid-jam, including future steps, keeping velocities and J18 offsets. | Medium. Preview the change, protect intentional sample locks and provide Undo. |
| Eight LFOs and per-track assignment | Medium to high for evolving parts. Four shared sources already have individual depths per track and target. Eight would give more independent rates. | Medium to high. Measure eight tracks, migrate the first four settings and budget memory. Extending the matrix to synth macros and CCs would be a separate fork idea. |
| Granular | Very high for textures. Turn a short vocal or chord into a moving pad while a MIDI line runs. | Very high. Start with one track, a short resident sample and a grain limit. Measure under streaming, effects and MIDI load. |
| Notch, Ladder, MS‑20 and Vowel filters | Medium to high. Carve out a band of a drum break or add a formant to a loop. FreePlay already has low, high and band pass, bipolar mode and 12/24 dB slopes. | High. Start with Notch. Compare levels, resonance and peak load across eight tracks. |

## Drums, controllers and workflow

- **Live DS** has a narrower use on Play+ given PERC. It would provide a different synth on sample tracks, with mutation and project recall. The eight models are Kick, Kick 2, Snare, Snare 2, Hat, Clap, Cowbell and Tom. The [J1 kit generator](jam-j1.en.md) renders sounds on a computer. Compare Kick and Snare against PERC on the same pattern before porting the other six and library management.
- **Norns Mode** would be valuable with a monome norns running [play-norns](https://github.com/envyuu/play-norns). Play+ would act as a grid and knob controller for scripts. It adds no standalone sequencer without norns. Test note release and pad ownership on exit.
- **Tabbed menus, project preferences and shortcuts** would help as Jam grows. Prioritise explicit recall and a neutral state when switching songs. FreePlay already provides graphical knob pages.
- **USB** offers potential improvements to routing and Windows support. Check pre/post-fader channels, effects returns and separate audio devices individually. Play+ already supports USB storage and multitrack audio. The fork handles level, reverb, delay and USB sampling with signal wait and silence pause. Envyu startup fixes and firmware transfers would require a board-specific assessment.

## Existing features and practical limits

- [Generative edits](jam-j5.en.md) include melodic movement, accents and timing. Call & Response, Octave Jump, Note Length, Swap, Scatter and Thin Out are available. Ranges, banks and gestures vary by mode. [Perform effects](jam-j7.en.md) include Echo, CC Motion and Loop with voice and history limits.
- [Automatic slicing](beat-slicer.md) finds transients on Play+ with up to 32 slices. It needs less than 256 KiB of resident PCM. At 44.1 kHz a two-second stereo loop exceeds this limit. Manual slicing supports up to 64 slices. Analysing longer loops would benefit this Play+ more than moving the detector to another board.
- [Synth LFOs](jam-j11.en.md) depend on the engine. VAP and WTFM have their own modulation. [CC Motion](jam-j8.en.md) sends controller movements to external hardware. The four-LFO matrix targets samples.
- The J11 load indicator tracks average audio work. A low average cannot rule out spikes, late MIDI interrupts or SD stalls. Measure these cases on hardware before adding new engines.
