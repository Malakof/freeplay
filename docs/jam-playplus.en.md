# Which envyu features would help you jam on Play and Play+?

> Historical reference. See [C25 results](jam-campagne.en.md#c25), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c25-install.en.md).

**[After J18 · envyu, Torso T‑1 and Elektron](jam-roadmap.en.md)**

[J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.en.md)

This ranking reflects the experimental J2 branch, based on [FreePlay 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18) and [envyu f82b95f](https://github.com/envyuu/play-envyu/tree/f82b95f). **[J2](jam-j2.en.md) includes the first five entries on all three profiles** and keeps the [J1 MIDI fixes](jam-j1.en.md#midi-fixes). Beat Slicer remains exclusive to the Play+. All 13 entries come from envyu’s source code. Ideas from other instruments appear separately.

## Work plan

| Stage | Goal | How to check it |
|---|---|---|
| 1. Make MIDI reliable | J1 fixes ARP drawing and Echo behavior on Stop in emulation. | Release the last note as the screen redraws. Stop, then immediately play the same note again. Listen for late repeats, a cut-off new note or a stuck note. |
| 2. Vary a phrase | J2 includes Call & Response, In Scale and Note Length. | On a 16-step pattern, keep the call, audition several responses, then vary the note lengths in the reply. Check that Apply matches the preview and Undo restores the original pattern. |
| 3. Develop a chord | J2 adds the 1/2 rate and Converge, Diverge and Pinky modes. | Reload an older project, hold a chord, change rate and mode during playback, then release all notes. |
| 4. Perform with MIDI effects | Port CC-Motion, then Loop MIDI if Stop remains reliable under load. | Release the pad during a pattern change. Check that the CC returns to its starting value and the loop stops without disturbing a second port. |

Keep the existing FreePlay controls wherever possible at each stage. Measure space after building, test on a virtual Play+ and have Claude Opus 5.6 review the code and screenshots at xhigh effort. Latency, audio dropouts and recovery after a failed boot still need hardware tests.

## What to try first after hardware testing

1. **Call & Response** varies the second half of a phrase while keeping the first half intact. Use the Randomize amount to control how many of the selected response notes change. The last note can move one or two scale degrees. You should hear the same response before and after Apply.
2. Start with a low **In Scale** amount to vary a melody within its scale. Apply the result, then try **Note Length** on a MIDI track to change the phrasing while keeping the pitches.
3. Try **Converge, Diverge and Pinky** at the **1/2** rate with a held chord on an external synth. Before trying this live, check that Stop silences the arpeggiator on the correct port and channel.

J4 adds step permutations and out-of-scale notes. At the time of this J2 ranking, **Thin Out** still needed a way to audition skipped steps while keeping the grid and Undo in sync. [J3](jam-j3.en.md) subsequently added Thin Out with a pad preview, along with Oct PingPong and Swell. Live drum synthesis was also deferred. The [DS kit generator](jam-j1.en.md#ds-drums-without-a-firmware-change) already runs on a computer.

For a jam with both hands on the grid, **CC-Motion** and **Loop MIDI** are the most promising longer-term goals. Both depend on reliable handling of Stop and pad releases.

## Comparing the two independent rankings

The table runs from the easiest estimated port to the hardest. The work plan also considers how useful each feature is during a jam and which MIDI fixes it depends on. The last two columns give the difficulty rankings assigned independently by Fable high and a Codex subagent. A dash means the reviewer didn’t rank that feature separately. The estimates remain qualitative until we build each port.

| Order | Feature in envyu | Estimated difficulty and key test | Fable | Codex |
|---|---|---|---:|---:|
| 1 | [Arp 1/2](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L70-L78) | Low. Add a rate to the table and keep existing saved indices. | 1 | — |
| 2 | [Randomize Note Length](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L111-L120) | Low. Check the shortest and longest durations and every MIDI Note Off. | 4 | 1 |
| 3 | [In Scale](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L458-L483) | Low to medium. Respect the scales of two tracks playing together. Defer the “+” mode that can go outside the scale. | — | 2 |
| 4 | [Call & Response](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416) | Low to medium. Try an odd number of selected notes with gaps, then Undo. | 6 | 3 |
| 5 | [Arp Converge, Diverge, Pinky](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L199-L224) | Medium. The four existing modes use all combinations of the two mode bits. Check that older projects reload correctly. | 2 | 4 |
| 6 | [Echo Oct PingPong and Swell](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L70-L77) | Medium. Test alternating pitches, velocity capped at 127 and Stop before the first repeat. | 3 | — |
| 7 | [Thin Out with pad preview](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L629-L659) | Medium to high. Protect the first step of each group of four below 75% and keep at least one step. Fable assessed the version without a preview. | 5 | 6 |
| 8 | [Keep Selection](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c#L18-L49) | Medium to high. Restore the Pattern selection when leaving Perform in either bank. Access to Play+ input events still needs checking. | 11 | 5 |
| 9 | [Momentary Echo in Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L239-L261) | Medium to high. Hold and release a Delay pad. Test two tracks sharing a channel. | — | 7 |
| 10 | [Swap Steps and Scatter Steps](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L579-L628) | High. Move each step with its conditions, CCs and locks. The source firmware’s memory layout differs from the Play+ layout. | 8 | 8 |
| 11 | [CC-Motion](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L434-L474) | High. Hold a Reverb pad to vary a CC. Restore its original value on release, even when the outputs are saturated. | 9 | 9 |
| 12 | [Strum and per-step arpeggios](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L194-L231) | Very high. Track several simultaneous notes and their releases across a pattern change. | 7 and 11 | 10 |
| 13 | [Loop MIDI in Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L263-L305) | Very high. Replay fragments of the last four steps. Switch from a long loop to a short one and back, then stop and check for hanging notes. | 10 | 11 |

For musical value, Fable favors Loop MIDI, CC-Motion and the new arpeggiator modes. Codex recommends Call & Response, Thin Out and then CC-Motion. The original plan starts with variations you can hear and undo right away, using the existing MIDI message queue.

## Ideas from other instruments

The envyu ports come first. These three ideas are worth estimating when work touches the relevant module. None was included in B1.

| Idea and inspiration | Proposed FreePlay controls | Effort and limits |
|---|---|---|
| **PLACE → Shuffle**, inspired by [Mutate on Circuit Rhythm](https://userguides.novationmusic.com/hc/en-gb/articles/25494352385810-Using-Circuit-Rhythm-s-patterns) | Keep the drum hits in place and shuffle the Beat slices between them. Show a stable, numbered preview. Back cancels and one Undo reverses the confirmed change. | Try this first. Reuse [placement on existing steps](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/slicer.c#L307-L349). Check that rests, accents and slice boundaries stay intact. |
| **ARP Latch**, inspired by the [Novation SL MkIII](https://userguides.novationmusic.com/hc/en-gb/articles/25626813121298-Using-the-SL-MkIII-s-Arpeggiators-Arp) | Play a chord, release the pads to turn the knobs, then press again to replace the chord. | Fix Stop first. [The arpeggiator also receives sequencer notes](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/midifx.c#L223-L279). Defer this if there’s no way to distinguish live pad input. |
| **LFO TRG**, inspired by [Digitakt, § 11.7.7](https://www.elektron.se/media/2026/10/Digitakt-User-Manual_ENG_OS1.54_260930.pdf#page=49) | Restart the filter movement on each hit on a sample track. | [The LFO phase is shared](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/mod.c#L211-L226). Defer this if a snare hit also moves the bass filter. |

For modulation, try [envyu’s unipolar mode](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c#L319-L325) first. With positive depth, the filter can open from its starting value without dipping below it. Check that existing projects keep their bipolar modulation.

## What FreePlay already does

- [Hold a step and turn a knob](https://github.com/sloppyjoo/freeplay#parameter-locks-and-lock-trigs) to lock a value on that step. On a MIDI track, click the encoder while holding the step to send just the locked CCs without retriggering the note.
- [Three chance/action pairs per trig](https://github.com/sloppyjoo/freeplay#three-chance-pairs-per-trig), Fill and Randomize already provide variations. FreePlay includes Melodic Walk, Humanize, Accent and Octave Jump.
- On the [Repeat page](https://github.com/sloppyjoo/freeplay#arp-and-echo), hold Shift and press the upper left key for ARP or the lower left key for ECHO. Both effects follow the channel. FreePlay’s four LFOs work on sample tracks.
- [CC presets](https://github.com/sloppyjoo/freeplay#midi-knob-pages-and-cc-presets) cover several synths, including Elektron instruments. Each channel has eight slots.

## Limits and issues to check

On Play+, [J2 leaves 10,260 bytes free](jam-j2.en.md#tests-and-capacity) in the extension block, compared with 10,476 in J1 and 1,808 in B1. See also the [DS engine measurements](jam-j1.en.md#available-space). It’s still unclear whether all the ports will fit together. Each change needs measuring, including display assets and saved data. The Play+ uses different firmware addresses from the original Play.

- [FreePlay #5](https://github.com/sloppyjoo/freeplay/issues/5) describes a division by zero in the ARP display when a test simulates releasing the last note during drawing. A freeze on hardware remains unconfirmed.
- [FreePlay #7](https://github.com/sloppyjoo/freeplay/issues/7) documents four more notes starting after Stop on the virtual MIDI Jack. J1 includes and tests the MIDI fixes alongside the slicer. Hardware validation is still pending.
- [FreePlay #9](https://github.com/sloppyjoo/freeplay/issues/9) and [FreePlay #10](https://github.com/sloppyjoo/freeplay/issues/10) cover octave jumps that altered rests and incorrect note durations on the Home screen. J2 includes both fixes.
- [envyu #6](https://github.com/envyuu/play-envyu/issues/6) and [envyu #7](https://github.com/envyuu/play-envyu/issues/7) document CC restoration under load and a note already queued to play when Stop arrives.

Before a jam, test the MIDI Jack, USB and internal synths separately, then use the same channel number on two active ports. Release a pad during a pattern change and try restarting immediately after Stop. Check that the controllers return to their original values. The emulator cannot measure hardware latency.
