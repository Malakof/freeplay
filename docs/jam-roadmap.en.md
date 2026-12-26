# FreePlay Jam · Roadmap to the 1.0 beta

[Fork guide](../README.md) · [Hardware checklist](TESTING.md) · [Early prototypes](jam-refinements.en.md) · [envyu comparison](jam-j18-envyu.en.md)

## Beta progress

**[C25 firmware source](https://github.com/Malakof/freeplay/commit/a748d7898d50877047e2f302ca13b5e5da12af5a) · 1.0 beta in development.** [C25 Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c25-test.1) prepares a [first Play+ trial](jam-c25-install.en.md). Keep Play RT and K66 in emulation. Each new control has a defined scope. Hardware and listening checks remain open.

[All 62 items and acceptance tests](#priorities-by-lot) · [12 remaining studies](#remaining-work) · [Hardware checks](#before-installing-or-expanding) · [Send a test report](TESTING.md#send-a-test-report) · [Screenshots](screenshots.md)

| Where things stand | Count | Features | What remains |
|---|---:|---|---|
| Implemented on main | 4 | [On Fill](jam-j20.en.md), [Hits Mirror](jam-j21.en.md), [Follow and Repeat](jam-j22.en.md), [unipolar LFO](jam-j23.en.md) | Verify together on each board. |
| Tested on all three emulated profiles | 25 | [J72 · Line](jam-j17.en.md), [J28 · Gate](jam-j28.en.md), [J64 · Vary Links](jam-j64-links.en.md), [J80 · Invert](jam-j80.en.md#invert-intervals), [J25 · Slice Shuffle](jam-j25.en.md), [J31 · Pad audition](jam-j31.en.md), [J32 · Cut recovery](jam-j32.en.md), [J39 · Loop priority](jam-j39.en.md), [J43 · Jam controls](jam-j43.en.md), [J55 · HAND](jam-j55.en.md), [J65 · Slicer pins](jam-j65.en.md), [J33 · Beat thresholds](jam-j33.en.md), [J24 · LED palettes](jam-j24.en.md#what-the-emulator-checked), [J60 · Vary Run](jam-j60.en.md#c17-panel-checks), [J27 · LFO TRG](jam-j27.en.md), [J52 · Cycles by degree](jam-j52.en.md), [J61 · Pulse Avoid](jam-j61.en.md#live-mode-changes), [J62 · Stack](jam-j62.en.md#switching-during-playback), [J58 · Vary](jam-c0r.en.md), [J79 · Vary A/B](jam-j79.en.md), [J57 · Auto Fill](jam-b01.en.md#quick-restarts), [J35 · Beat on Play](jam-j35b.en.md#checking-a-preview-during-playback), [J42 · Note releases](jam-j42.en.md#keep-an-echo-ringing-after-stop), [J26 · Fixed Sample](jam-j26.en.md#projects-that-used-erode), [J44 · Project recovery](jam-j44.en.md#what-happens-at-restart) | [Scope and remaining checks](#emulator-results) for each feature. Hardware checks are open. |
| Prototypes on main | 0 | None | [Emulator results](#emulator-results) list each remaining hardware check. |
| Implemented in C23 | 19 | [Ten performance controls and nine extensions](#c23-controls) | Check the limits of each implementation below. |
| Under study | 12 | 3 P2, 5 P3, 4 P4 | See every remaining feature [below](#priorities-by-lot). |
| Existing controls | 1 | [J71 · regenerate one parameter](jam-j71.en.md) | Check the field changes on a physical panel. |
| Hardware required | 1 | J24M · performance and reliability | Measure stack, audio peaks and MIDI traffic on Play+, Play RT and Play K66. |

**Latest change.** [C25](jam-campagne.en.md#c25) fixes two [held-step Slicer gestures](beat-slicer.md#edit-held-steps) and shares [matching stream reads](jam-j36.en.md#c25-streaming). High pitches on independent streams still need card tests. [C24](#upstream-changes) brings the upstream fixes into Jam. [C23](jam-campagne.en.md#c23) adds nineteen controls. See [project recovery](jam-j44.en.md#what-happens-at-restart) before switching versions.

**Compatibility.** [C25](jam-campagne.en.md#c25) opened 27 factory projects on Play+ and the 18 shared projects on each original Play profile. Missing Jam settings use neutral defaults. A new Jam project may depend on features absent from the original firmware. Use copies for all tests.

**Known risks.** [A quick second press on Length can reset notes](jam-gestures.en.md). Check [Vary with held steps](jam-c0r.en.md#boundaries) and a note that follows [Repeat](jam-b2r.en.md). If **Project chosen** appears, [preserve both copies](jam-j44.en.md#what-happens-at-restart) before doing anything else.

## C23 controls

| Lot | Control and current scope |
|---|---|
| J59 | [Déjà Vu](jam-j59.en.md). Eight repeatable five- and seven-hit contours. No learned phrase memory. |
| J66 | [Same Above and Contra Above](jam-j66.en.md). Use a monophonic external MIDI lead and a separate channel for the answer. |
| J75 | [Mutate and Fill Mutate](jam-j63.en.md). Move one eligible hit with a 1–128 seed. Pins and protected rests stay put. |
| J56 | [Chain](jam-j56.en.md). Alternate two visited nonempty variations on one open row every one or four passes. |
| J67 | [Energy](jam-j67.en.md). Admit the first one to eight rows in both banks. Mute and Solo stay independent. |
| J74 | [XY 4×4](jam-j59.en.md). Run through sixteen pitch offsets on a fixed path with separate clocks per track. |
| J63 | [Groove XY and Fill XY](jam-j63.en.md). Blend four rhythmic weightings in nine positions on one row. |
| J70 | [Weighted Chain](jam-j70.en.md). Draw between two variations every four turns with 3 to 1 or 1 to 3 odds. |
| J78 | [Patch comparison](jam-j78.en.md). Play+ only. Switch between a synth patch and a draw. Test the result by ear. |
| J77 | [LFO4 Shape](jam-j77.en.md). Use shape, polarity and depth over eight or sixteen positions. The clock comes from the grid or hits. |
| J34 | [BeatRAM](jam-j34.en.md#two-seconds-of-stereo-on-play). Play+ only. Opt in to a whole stereo loop below 131,072 frames. A pool edit cancels the scan. |
| J30 | [LFO1 Filter Locks](jam-j78.en.md#j30--a-single-destination). Play+ VAP Synth 1 only. Modulate CC105 locks for one run and restore the base at Stop. |
| J37 | [Short loops](jam-j36.en.md#j37--resident-sample-boundaries). Repeat a resident forward region. Check the joins by ear. A tagged mask recalls eligible rows. |
| J38 | [Send CC](jam-j38.en.md). Send one of eight additional controllers over a known Jack or USB route. No additional lock bank. |
| J49 | [USB Grid](jam-j49.en.md). Dedicated receiver and channel 16. Outgoing pads and relative knobs only. Test cable loss separately. |
| J54 | [TRG Half](jam-j45.en.md#j54--half-depth-on-one-step). Halve local modulation on a selected Sample attack. Check repeats, swing and mutes. |
| J68 | [Wander Home](jam-j45.en.md#j68--wander-and-home). Bring temporary Attack or Decay movement back to its base immediately or over one to eight bars. |
| J73 | [Key Reply](jam-j73.en.md). One answer after the final isometric key release while stopped. External input still depends on J53. |
| J76 | [Accent Reply](jam-j76.en.md). One octave reply on reserved channel 16 for a strong attack. Keep the receiver separate. |

## Remaining work

These twelve studies are outside Test 1. The proposed order groups related features. Each row separates work possible in software from what needs a device. J24M is the separate hardware qualification for all three boards. Earlier builds and studies are retained below for comparison.

| Priority | Feature | Next software check | Hardware check |
|---|---|---|---|
| P2 | [J29 · Continuous CC](jam-j29.en.md) | Limit message rate, deduplicate CC74 and prioritise releases. | Measure Jack and USB queues with a physical receiver. |
| P3 | [J40 · Longer history](jam-j40.en.md) | Protect overlapping notes when an older event leaves the buffer. | Measure note lengths, memory margin and jitter during dense chords. |
| P2 | [J41 · Echo with Loop](jam-j41.en.md) | Combine effects with separate note ownership and clean Stop. | Measure output under load and listen for early releases. |
| P3 | [J51 · Echo ramp](jam-j51.en.md) | Schedule six variable intervals and reserve releases. | Measure the spacing through both ports. |
| P2 | [J69 · Capture a pass](jam-j69.en.md) | Capture rests and notes before effects, reject partial takes, test Undo. | Compare the copy with the audible performance. |
| P3 | [J45 · More LFOs](jam-j45.en.md) | Prototype a second bank and neutral defaults. | Measure worst-case block time and stack with all routes active. |
| P3 | [J47 · Filter types](jam-j45.en.md#j47--notch-experiment) | Compare frequency response and gain starting with Notch. | Check clicks, resonance and peaks on eight tracks. |
| P4 | [J46 · Grains](jam-j36.en.md#j46--one-resident-grain) | Schedule a bounded grain on one resident sample. | Measure overlap limits and listen for discontinuities. |
| P4 | [J50 · Percussion](jam-j78.en.md#j50--existing-percussion-voices) | Compare PERC voices and patch recall on Play+. | Listen to matched levels and measure mix peaks. |
| P4 | [J53 · MIDI input](jam-j53.en.md) | Track input ownership and simulate clock loss. | Check cable removal, reconnect and feedback. |
| P3 | [J36 · High pitches](jam-j36.en.md) | Compare refill strategies with simulated card delays. | Test multiple cards above note 105. |
| P4 | [J48 · USB routing](jam-j48.en.md) | Test isolated returns and startup with synthetic inputs. | Check actual host channels, Windows transfers and reconnect. |

## Upstream changes

C24 integrates selected changes from [FreePlay 1.0.3](https://github.com/sloppyjoo/freeplay/commit/aea1beaa0efe11eda69a0d83bc309a321b71e411) and [1.0.4](https://github.com/sloppyjoo/freeplay/commit/1cb61739cd108d987b425dc9b41109fca6c5c9ca). These are separate from the 62 roadmap items. The system string keeps the original 1.0.2 base and ends in C24. The upstream patch packages cannot build Jam.

| Area | C24 behaviour | Try on a copy |
|---|---|---|
| Display and keys | A frame waiting 50 ms keeps its place. Slow passes get extra display and scanner calls. | Turn a knob during a busy pattern, then stop. Report missed controls or audio gaps. |
| Samples | [Longer paths](jam-j34.en.md) can stream. Load Sample Pack excludes loose WAVs at the root. | Compare the preview count to the files loaded. Check free memory. |
| Stereo | Play+ draws both channels in waveforms and metering. | Use a short file with signal on the right only, then a streamed one. |
| Slicer | Hold a trig on a Slice track and choose a slice with the encoder or a pad in Start / End. | Release it, return Home and undo. Check latched selection, Beat and Shuffle separately. |
| MIDI | Jam already displayed 60 ticks per step, paired note releases and stopped repeats. The ARP drawing now reads its held count once. | [Release the last held note](jam-j42.en.md) with the ARP page open. Check two identical pitches on one channel. |
| Randomize | [Mirror](jam-j80.en.md) and Melodic Walk skip missing notes and controller-only steps. Octave Jump keeps exact octaves. A rounded 0% leaves the preview unchanged. | Compare the preview to Save, then Undo. |
| Tools | The linker comparison reads ELF sections. Jam already handled missing private symbols, fixed compiler slots and both watchdog maps. | See [developer checks](DEVELOPING.md#reproduce-the-c25-checks). |

## Prototype checks

The last nine prototypes passed their [listed emulator checks](#emulator-results). J26 and J44 cover project files, J35 covers Beat, J42 covers note releases, J57 covers Fill, J58 and J79 cover Vary, and J61 and J62 cover Pulse modes. The [full list](#priorities-by-lot) separates these results from features still under study.

## Emulator results

A panel test uses virtual controls. A linked test calls firmware routines directly. These results cover the behaviours listed for Play+, Play RT and Play K66. Hardware testing and the complete 1.0 build remain open.

| Feature | What passed | What to check next |
|---|---|---|
| [J72 · Line](jam-j17.en.md) | [B01](jam-campagne.en.md#j72a) played Arch 7 against Skip 5. The pair repeats after 35 attacks and the counter wraps after 210. | Listen through the full phrase. Free lengths remain outside this test. |
| [J28 · Gate](jam-j28.en.md) | C04 covered the [Perform panel](../cfw/tests/vdev_j28_gate.py). C17 checked [980 gate cases](../cfw/tests/test_j28_gate.py) per profile, Stop, page changes, releases and saving while held. | Check wake, changing patterns and a missed release on the device. A missed release can leave Gate active. |
| [J64 · Vary Links](jam-j64-links.en.md) | C08 exercised [both banks on the panel](../cfw/tests/vdev_j64_links.py). C17 verified that [maximum fidelity](../cfw/tests/test_j64_links.py) preserves the pitch pairs on eligible rows. | Listen in both banks and check interactions with other playback effects. This result excludes chords and missing notes. |
| [J80 · Invert](jam-j80.en.md#invert-intervals) | C16 covered [both banks on the panel](../cfw/tests/vdev_j80_mirror.py) and [2,808 double applications](jam-campagne.en.md#c16) across 39 scales and 12 roots. C17 repeated [sparse rows and limits](../cfw/tests/test_j80_invert.py) on three scale and root pairs. | Test chords separately. The MIDI panel check observed Jack output. The Sample check compared pitches without an audio verdict. |
| [J25 · Slice Shuffle](jam-j25.en.md) | The [C10 panel](../cfw/tests/vdev_j65_pins.py) compared all 64 steps and 2,376 settings bytes during Undo and Redo. [C17](../cfw/tests/test_j25_shuffle.py) refused an edit with a simulated held step and accepted it after release. | Check continuity separately. The stopped C10 exercise reported missed audio blocks on Play+ and Play RT. |
| [J31 · Pad audition](jam-j31.en.md) | The [panel](../cfw/tests/vdev_slicer.py) at 23f4a24 checked PLACE cancellation and Undo. At fe81192 the resident slice played through at least 12 simulated callbacks before Play. The full rerun was interrupted. [C17](../cfw/tests/slicer_audition.py) checked pad start and cancellation on a same-name reload with file opening simulated. | Reopen from a virtual card and press a fresh pad. Check physical timing and audio separately. |
| [J32 · Cut recovery](jam-j32.en.md) | C17 passed [34 linked cut groups](../cfw/tests/test_j32_cuts.py), including edited step boundaries and simulated held-step refusal. APPLY itself changes only the cuts. Its [mono preview check](../cfw/tests/test_j35_preview.py) compared settings and all 64 steps after Undo. [C10](jam-j35b.en.md) exercised APPLY and Undo on the panel. | Repeat held-step refusal and retry through the panel. |
| [J39 · Loop priority](jam-j39.en.md) | The [C16 panel](../cfw/tests/vdev_j39_priority.py) checked selection changes. C17 repeated [priority](../cfw/tests/test_j39_priority.py) and [rotation](../cfw/tests/test_j39_rotation.py) with 32 competing attacks. | Check overlapping releases on the receiver. The simulated test cannot disambiguate two releases in one block. Discarding an attack can shorten another held note on the same pitch and channel. |
| [J43 · Jam controls](jam-j43.en.md) | B2R and C02 showed the target and phase. [Back during playback](../cfw/tests/vdev_jam_context.py) closed the menu. Jack events continued and note counts balanced after Stop. | Check Back during a sustained note. The Jack log does not time the press within the note. Replay on the current menu and USB. |
| [J55 · HAND](jam-j55.en.md) | C17 checked [202 positions per profile](../cfw/tests/test_j55_hand.py), endpoints, route changes and return after a simulated voice swap. The [virtual panel](../cfw/tests/vdev_j55_hand.py) exercised a selected Sample row. | Listen to pitch and envelope changes. Verify timing on the instrument. This result excludes continuous MIDI control. |
| [J65 · Slicer pins](jam-j65.en.md) | C17 checked [50 rerolls](../cfw/tests/test_j65_pins.py), slice counts, blocked swaps and one Undo entry. The [C10 panel](../cfw/tests/vdev_j65_pins.py) checked held clicks, refusal on changed sources and Undo. | Check pad contrast and audio continuity during repeated edits on the instrument. |
| [J33 · Beat thresholds](jam-j33.en.md) | On C17, [Sample Start](../cfw/tests/test_j33_thresholds.py) passed 13 linked scenarios across the three profiles. The control wrapped from 16 to 1 without reading the sample again. Holding a press from 499 ms did not apply the cuts. A fresh press at 500 ms did, and Undo restored them. | Check the knob, display timing and transient placement on a device. Drawing and audition were outside the read count. |
| [J24 · LED palettes](jam-j24.en.md#what-the-emulator-checked) | The C02 panel cycled through the three palettes during Pulses. C18 [restored Default](../cfw/tests/test_j24_restart.py) at the display boot hook with either alternate palette in memory. LED commands distinguished locks, selection and mute. Separate C18 boot snapshots showed Default. | Run a full restart after making a selection. Compare adjacent rows and locks in daylight and stage light on each physical panel. |
| [J60 · Vary Run](jam-j60.en.md#c17-panel-checks) | The [C17 panel](../cfw/tests/vdev_j60a_wait.py) changed draws at visits 17 and 33. Leaving for Filter or CC stopped automatic changes through visit 52. Neither change applied a draw or added an Undo entry. Separate runs covered [freeze, Save and return to 0%](../cfw/tests/vdev_j60a_run.py) in both banks on every profile. | Check timing under load and listen on the device. Back and Save from Home are separate Vary issues. |
| [J27 · LFO TRG](jam-j27.en.md) | The [C18 matrix](../cfw/tests/test_j27_matrix.py) checked all 32 contributions to eight filters and neighbouring phases. With a single hit, [continuous Drift](../cfw/tests/test_j27_steady.py) crossed the former 16-bit boundary without intervention. Phase, cycle, output and filter matched on all 480,910 blocks per profile. | The long test used one LFO and one track. Measure full audio load, response and stack on each board and listen for discontinuities. |
| [J52 · Cycles by degree](jam-j52.en.md) | On C18, [the Jack check](../cfw/tests/vdev_j52_passes.py) paired every attack with a release across 70 visits per track, including early releases on same-channel unisons. The 15- and 16-step loops matched explicit pitches with Cycles disabled. Mashup and Repeater counted visits to step 1. | The K66 harness needed periodic foreground processing. Test physical timing, USB and the receiving device. A unison can still shorten a held note. |
| [J61 · Pulse Avoid](jam-j61.en.md#live-mode-changes) | The [map test](../cfw/tests/test_j61_avoid.py) checked 1,584 maps per profile plus four source and target pairs in both directions. Rotated previews on 15 and 16 steps kept a pinned rest and returned to their starting map. | Check edits during playback and listen for overlaps when tracks use different directions. |
| [J62 · Stack](jam-j62.en.md#switching-during-playback) | [Stack](../cfw/tests/test_j62_stack.py) checked 33,288 maps per profile. The [mode switch test](../cfw/tests/test_j61_publication.py) found six inconsistent transitions in C18 and none in 144 changes per profile with the fix, checking manual Fill both ways. | Listen to successive density changes. Measure the audio interrupt while turning controls. |
| [J58 · Vary](jam-c0r.en.md) | In the [panel test](../cfw/tests/vdev_j58_return.py), two unchanged writes at 1% preserved Redo. Back returned to 0% and kept the selection. Home Save showed **Session saved**. [Both banks](../cfw/tests/test_j58_save.py) refused stale previews at the press. | A held step owns Save. An artificial change after the history entry opens can still cost Redo. Check rapid edits on a panel. |
| [J79 · Vary A/B](jam-j79.en.md) | [Three switches during held notes](../cfw/tests/vdev_j79_held.py) kept releases paired and saved draw A. The [linked test](../cfw/tests/test_j58_save.py) rejected a changed source in both banks. | Compare the two lines by ear and check receiver behaviour on close unisons. |
| [J57 · Auto Fill](jam-b01.en.md#quick-restarts) | The [sequencer](../cfw/tests/vdev_j57_order.py) restarted after a 1 ms stop without a foreground update, even after an accented pass. The first accent returned on turn four. Live Rec stayed manual. [All Notes Off](../cfw/tests/vdev_j57_bounds.py) alone did not start a new count. | Check external sync, timing under load and the physical hold across a loop boundary. |
| [J35 · Beat on Play](jam-j35b.en.md#checking-a-preview-during-playback) | [Five rates and 16 sensitivity levels](../cfw/tests/test_j35_preview.py) produced matching cuts across profiles. Insert and delete invalidated a preview even when the new sample reused its name and address. The [clock test](../cfw/tests/vdev_j35_beat.py) counted no lost blocks during two bars at 120 BPM. | Measure worst case audio time during real sample loading and check the cut points by ear. |
| [J42 · Note releases](jam-j42.en.md#keep-an-echo-ringing-after-stop) | [Echo alone and interrupted ARP](../cfw/tests/test_j42_voices.py) passed with five groups of eight notes and a full queue. A ninth extra release passed through immediately. [New notes](../cfw/tests/vdev_j42_restart.py) kept their own release velocity. | Check Jack and USB timing, receiver handling of identical pitches and K66 stack headroom during Stop. |
| [J26 · Fixed Sample](jam-j26.en.md#projects-that-used-erode) | An [older project fixture](../cfw/tests/vdev_j26_erode.py) started with all eight ERODE values populated. Cancel, replace, Undo, Redo, a second Undo and Save As passed. A fresh reopen matched 64 steps on each of two tracks and all 2,376 settings bytes. | Back up an older set before trying replacement and Save As. Listen for changed sounds on other tracks. |
| [J44 · Project recovery](jam-j44.en.md#what-happens-at-restart) | [110 format pairs](../cfw/tests/test_j44_recovery.py) per profile, including old and current layouts. Missing settings start neutral. Read faults, same-name saves, slow startup and exclusive creation were checked. A divergent older working format triggers **Project chosen**. At 30 seconds or later **Cache skipped** preserves the skipped file until the next edit, Save, Open or New. | Test card errors and a slow boot on hardware. Back up the entire card before edits. A format number cannot establish the date of the edits. |

## Parallel work

The 37 items that were under study at the start of this round are grouped below. The [status table](#priorities-by-lot) follows each one as it progresses. Changes that share a control or memory region are combined and retested in sequence.

| Area | Items | Features |
|---|---:|---|
| Generation and performance | 12 | [J60](jam-j60.en.md), [J59](jam-j59.en.md), [J64](jam-j64-links.en.md), [J80](jam-j80.en.md), [J74](jam-j59.en.md), [J75](jam-j63.en.md), [J63](jam-j63.en.md), [J56](jam-j56.en.md), [J70](jam-j70.en.md), [J67](jam-j67.en.md), [J66](jam-j66.en.md), [J77](jam-j77.en.md) |
| MIDI and routing | 12 | [J39](jam-j39.en.md), [J40](jam-j40.en.md), [J41](jam-j41.en.md), [J29](jam-j29.en.md), [J51](jam-j51.en.md), [J69](jam-j69.en.md), [J76](jam-j76.en.md), [J38](jam-j38.en.md), [J49](jam-j49.en.md), [J53](jam-j53.en.md), [J73](jam-j73.en.md), [J48](jam-j48.en.md) |
| Audio and modulation | 13 | [J34](jam-j34.en.md), [J35](jam-j35b.en.md), [J36](jam-j36.en.md), [J37](jam-j36.en.md#j37--resident-sample-boundaries), [J55](jam-j55.en.md), [J68](jam-j45.en.md#j68--wander-and-home), [J45](jam-j45.en.md), [J47](jam-j45.en.md#j47--notch-experiment), [J54](jam-j45.en.md#j54--half-depth-on-one-step), [J30](jam-j78.en.md#j30--a-single-destination), [J46](jam-j36.en.md#j46--one-resident-grain), [J50](jam-j78.en.md#j50--existing-percussion-voices), [J78](jam-j78.en.md) |

**Limits in playback.** With a stable cut, [Loop](jam-j39.en.md#when-an-entire-chord-cannot-play-at-once) reached 32 of 32 pitches over 96 simulated blocks at 120 BPM. The [earlier comparison](jam-j40.en.md#why-this-remains-a-study) reached 12. Identical pitches on one channel can still have [ambiguous releases](jam-j39.en.md#retriggered-notes). Use [Invert](jam-j80.en.md#invert-intervals) to reflect a melody in its scale.

## Criteria for the 1.0 beta

**The 1.0 beta covers all 62 items after J19**, from J20 through J80 plus J24M. Priority defines the order of work. Intermediate builds are for testing. The 21 P1 and P2 specifications are part of these 62 items. J71 reuses Randomize and still requires a per-parameter check.

| Priority | Items | Under study | Prototypes | Other states |
|---|---:|---:|---:|---|
| P0 · Reliability | 14 | 0 | 0 | 4 implemented, 9 tested on all three emulated profiles, 1 needs board measurements |
| P1 · Live play | 9 | 0 | 0 | 1 in C23, 8 tested on all three emulated profiles |
| P2 · Extensions | 12 | 3 | 0 | 4 in C23, 5 tested on all three emulated profiles |
| P3 · Specific uses | 15 | 5 | 0 | 7 in C23, 3 tested on all three emulated profiles |
| P4 · Research and reuse | 12 | 4 | 0 | 7 in C23, 1 covered by existing controls |
| **Total** | **62** | **12** | **0** | **50** |

**Reading progress.** Each row states what has been tested. A feature under study can already have a working part. Only the complete exercise moves it to the tested group. Hardware and musical checks are tracked separately.

**To finish**, implement and integrate the features, test existing projects and neutral defaults on the combined build, then play the [eight live scenarios](jam-ergonomie-live.en.md#concerts). The live test is to evolve two tracks over ten minutes without reopening the menu, return to the original pattern and keep a usable idea. Identify the supported hardware and demonstrate each research feature before counting it as delivered.

Rank **1a** qualifies emulation. Rank **1b** measures boot and recovery, projects, LEDs, latency, stack, audio load, MIDI throughput and receiver behaviour on each board. A failed board cannot ship. J29, J41, J51 and J69 require those measurements. Ranks 2–10 can proceed in emulation.

**Existing sets.** Missing settings take neutral defaults. Preserve recognised values. Without saved settings, use bipolar polarity, Fixed and TRG off, automatic Fill and generators off, no offsets, links, CC output or capture. Each extension must test opening after another set, restart, first edit and saving. Compatibility runs from factory and legacy sets into FreePlay Jam. New sets made with Jam features may require this firmware. Keep originals and save experiments under another name. Preserve unknown or unreadable files. See the [compatibility protocol](jam-integration.en.md#compatibilité-des-sets).

## Next ten slices

This was the first sequence after J42a. The [live table](#priorities-by-lot) records current progress and the remaining work for each item. The next hardware checks are listed under [Emulator results](#emulator-results).

| Order | Slice | Acceptance exercise |
|---|---|---|
| 1a / 1b | J24M with J42b | Replay J20–27 and J31–33 on the candidate and measure on hardware. Check chords, five groups, Echo alone, saturation and Stop without dropped releases. |
| 2 | J43a | Group existing settings and show target, phase and output. Get back to the playing grid without losing a release. |
| 3 | J44a | Open factory and legacy sets and isolate unknown files. Separate session settings from future recall without writing any new field. |
| 4 | J57a | One Fill every fourth return to the first step, with manual priority. A first musical gain for both banks. |
| 5 | J58a → J79a | Hear Vary on one track, return to 0%, Save, Undo and Redo. C02 covers both draws and held notes on one channel. Check simultaneous routes. |
| 6 | J14 → J52a | [B2D](jam-campagne.en.md#b2d) tests four degree styles separately. Listen for shortened unisons and out-of-scale chord tones. Check Vary and non-linear play modes. |
| 7 | J60a | [Four manual rerolls](jam-gestures.en.md#compare-four-draws-by-hand) passed. [Vary Run on C06](jam-j60.en.md) switched twice in playback and froze on all three emulators. Verify button timing and missed changes on hardware. |
| 8 | J65a | Pin the kick in PLACE. [B1S](jam-campagne.en.md#b1s) covers the panel. [B2S](jam-campagne.en.md#b2s) ran Shuffle and Vary together with direct calls. Both panel orders passed in the isolated emulator trial. Repeat them after integration and measure audio under load. |
| 9 | J28a | [Shift can clear the row or reset note lengths](jam-gestures.en.md#check-the-target-before-turning-length). Check the [hold in Perform](jam-j28.en.md) and the first encoder movement after leaving the page. |
| 10 | J72a → J59a | Arch 7 with Skip 5 passed on all three emulated B01 profiles. [Try the 35-hit period on two tracks](jam-j59.en.md) on hardware before choosing two fixed Phrase presets. |

### RAM check before each slice

[C02 measurements](jam-c02.en.md) and the [C03 comparison](jam-j62.en.md#c03-measurements) cover all three profiles. Requests may overlap. Never add nested structures together. Check each region, stack, M7 arena and K66 heap at first use.

| Measured structure | Available | Requests to resolve before development |
|---|---|---|
| `jam` · C23 | 4,196 bytes | Includes the 80 new bytes since C22. Recheck heap and stack on all boards. |
| `thin_state` · 2,096 inside modulation | No extra room proven | B02 r1 gives J58a exclusive use of both plans. J79a uses eight bytes for a seed and comparison state in C02. C06 shares the two plans between Run and A/B, which cannot run together. Save ownership uses one padding byte in the page state. |
| `cfw_mod` · 9,980 including Jam and Thin | Measure per board | J55 estimates 4 bytes outside Jam. Standard menu rows also add a 96-byte object per row outside Jam. `mod_save` remains 2,376 bytes. |
| `cfw_state` · 236 of 256 | 20 raw bytes | The K66 boot guard leaves 16 usable bytes. Layout 29 invalidates older pointers on restart. The 512-byte MIDI effects area is full on K66. |
| Slicer | C02, +8 bytes | [J65a](slices/j65.en.md) uses 912 / 664 / 664 bytes on Play+ / RT / K66. RT has 9,688 bytes left in the appended block on C22. |
| Stack and scratch space | No transfer between budgets | A01 uses a 28-byte local menu buffer. Check concurrent high-water marks including interrupts. The 2,432-byte Pulses payload is busy while copying. |

## Playable milestones

This was the original sequence. See [C23 controls](#c23-controls) for the features delivered since then and [remaining work](#remaining-work) for the current queue.

- **A · Reliability and orientation** (1–3). Complete panel, memory and MIDI checks before distribution. Finish J24 on physical LEDs in parallel.
- **B · Playable variations** (4–7). A Fill, a degree change per pass and one Randomize proposal can build a chorus. One draw or evolving proposal per target.
- **C · Remix and return** (8–10). After these ten, J62 then J61 extend Pulses. J65b adds groups if pins fall short. [J67 Energy](jam-j67.en.md) is in C23. Time Mute and Solo on the instrument.
- **D · Keep a take**. J39, J28b (copy while stopped), J69a (one mono track pass). In parallel J34 extends Beat on Play+. J29 precedes the CC part of J55. J41 starts with Echo and Loop. Try J66 and J77 without extra voices.
- **E · Targeted depth**. J44b at the first recall requirement, J30, J35–37, J40 then J69b, J45, J47a, J51, J52b, J54, J56, J64, J68, J76, J78 and J80 as tests justify them. Compare J64 and J58 by ear before keeping both.
- **Research**. J46, J47b, J48, J50 and J53 still need a demonstrated use case or budget. Existing controls cover J71. No reserved storage.

## Build history through B2R

**Make it easy to hear a change, compare it and return to the original during playback.** J19 remains the public beta. J20–27, J24M and J31–33 reached `main` in [PR #6](https://github.com/Malakof/freeplay/pull/6). [PR #9](https://github.com/Malakof/freeplay/pull/9) and then [PR #8](https://github.com/Malakof/freeplay/pull/8) brought J42a, J44a and J43 version identification to `main` (`ee5604a`). [A01](jam-a01.en.md) continues ranks 1–3 with inversions, the menu and project protection. The [test log](jam-campagne.en.md#a01) separates emulation from hardware checks. [B01](jam-b01.en.md) tests a fourth-pass Fill on all three profiles.

[Priorities by lot](#priorities-by-lot) · [Architecture and walkthroughs](jam-integration.en.md) · [Test record](jam-campagne.en.md) · [21 design notes and control map](jam-ergonomie-live.en.md#tranches)

**[B2R trial](jam-b2r.en.md).** After Repeat, the locked filter follows Chance. The global Filter CC preview can still override this value. Test ordinary notes separately. [Measurements](jam-campagne.en.md#b2r).

**[B2L correction](jam-b2l.en.md).** Replay locks, Chance actions and Save feedback before adding features. A regression in the final cutoff value under Rnd Repeat blocks the p3 kit. [Measurements](jam-campagne.en.md#b2l).

**[B02 trial](jam-b02.en.md).** Vary clears its amount on a stale source. Save at zero keeps the draw but can discard Redo. Cycles counts first-step visits before Live Rec suppresses a hit. B2D isolates the J52 degree styles. Previous is still under study. [Test log](jam-campagne.en.md#b02).

**What is in B2R.** Five items have moved beyond study since `ee5604a`. Auto Fill (J57) and Vary (J58) are together in B2R. The [35-attack Line test](jam-j17.en.md) (J72) passes in emulation. [Cycles by degree](jam-campagne.en.md#b2d) (J52) and [Slicer pins](jam-campagne.en.md#b2s) (J65) are two separate prototypes, also shown in the gallery. Old sets keep their defaults. The 63 factory set openings in emulation establish neither complete playback nor sound quality.

## Early specifications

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
| J28 | **[Temporary Control][temp]** inspired by Torso T‑1. Scale upcoming note lengths on one MIDI track while held. | Medium | Release, Stop and page exit restore the latest base. Save excludes the gesture. Defer copying to J28b. |
| J29 | **LFO to MIDI CC**. Continuously modulate an external synth’s filter. Start with one CC on one output. | Medium to high | Cap messages per second, remove duplicates, prioritise Note Off and restore the last known value. Check Jack and USB on the same channel number. |
| J30 | **LFO to Play+ synth macros**. Route one global source to a first internal destination. | High | Check step locks, manual value restoration, patch changes and audio load. Check both original Play profiles for regressions. |

**Historical prototypes.** On Fill, Hits Mirror and the Repeat touch guard were [built together on J18](jam-refinements.en.md). They added 154 bytes on Play+, 144 on RT and 148 on K66. Those figures exclude Follow. For the new [live grid scenarios](../cfw/tests/vdev_fill_live.py), use the matching image and a fresh virtual card per board and suite.

## Generative performance

### From selection to performance

| Place | First use | Exit rule |
|---|---|---|
| Randomize | Vary weights pitches from one row. [Previous](jam-j79.en.md) has passed emulator checks. Evolve would run only on this page. | One plan shared with Thin, Swap and Scatter. 0% restores the base. Save writes published pitches before output effects. |
| Pulses | One track and a playable template. Stack then Avoid against a frozen source grid. | Protect hits and rests. Editing the track cancels the preparation visibly. Manual Fill wins. |
| Line and Cycles | Try Arch 7 with Skip 5 before adding Phrase presets. Try one degree per pass. | One Line configuration with a phase per track. Distinguish Hits, Grid and passes. Off restores the base. |
| SLICES → PLACE | Pin the slices to keep before Shuffle. Fixed Sample still changes the dominant sound. | Back cancels, click applies. Shift + Back in Slicer restores cuts. At Home, Shift + Back then Shift + Perform undo and redo a sequence edit. |
| Jam, Perform and Loop | All 48 MIDI pads retain their functions. Try mutes before Energy. J69a targets one complete monophonic track pass on one output. | In Creative with a valid MIDI selection, release the last held pad. In stock Perform, watch for the selection prompt and tap a latched effect again, including Loop without a selection. For future capture, reject incomplete passes and confirm on an empty variation while stopped. |
| Matrix and editors | Try one manual A/B source on Sample. Read one LFO at the onset for J77. | Back restores the latest base. Touching a knob can still edit a route. |
| Variations | Follow Actions selects a section at a boundary. J70 weights the options. | Manual selection wins, empty destinations are skipped. |

J43a groups existing settings by use. A text indicator identifies track, state and output even without colour. In A01, the message appears when editing and shows the last observed output. No new global shortcut.

## Priorities by lot

**P0** reliability or prerequisite, **P1** high musical return for the cost, **P2** structural extension, **P3** specialised or costly, **P4** research or duplication. Priority covers the first remaining slice including qualification. Later increments may have lower priority.

**Use** estimates live frequency from 1 (occasional) to 3 (frequent or always on). **Cost** is S for a local adaptation, M for several interacting paths, L for an engine, driver or substantial memory risk. The digit from 1 to 3 indicates increasing uncertainty. These qualitative ratings measure neither elapsed time nor audience size. Benefit, frequency and cost together drive priority.

Owners are modules under [cfw/src](../cfw/src), without extensions. **Needs** lists requirements for the slice or qualification. — means standalone. + means Play+ only, RT,K the two original boards. MIDI indicates bank 2, requiring external gear on RT and K66, with internal synths available on Play+. Other rows target all three profiles, with audio timing checks on K66 and placement checks on RT. J44b* applies only to first persistence of a new setting. Some sequencing decisions reflect musical use independently of code dependencies.

| Lot | P | Status | Use | Cost | Benefit | Owner | Needs | First adaptation and reuse | Acceptance test |
|---|---|---|---|---|---|---|---|---|---|
| J20 | P0 | Implemented | 2 | S1 | Fill without losing the kick | `jam` | J24M | On Fill · single Pulses map | 1→5→1 at next step |
| J21 | P0 | Implemented | 1 | S1 | Answer a bass line | `jam` | J24M | Hits Mirror · Line phase | Chord, rest, right release |
| J22 | P0 | Implemented | 2 | S1 | Reliable copy and linked fill | `jam` | J24M | Repeat · single touch, Follow template | Two detents, one copy, Undo |
| J23 | P0 | Implemented | 3 | S1 | Open or close a filter | `mod` | J24M | TRG and Matrix · signed depth | Old project remains bipolar |
| [J24](slices/j24.en.md) | P2 | Tested on all three emulated profiles | 2 | S2 | See protected steps | `jam+colors` | J24M | [Palette and restart checks](jam-j24.en.md#what-the-emulator-checked) cover the default and LED driver commands. Check a full restart and visibility on each board. | Three palettes, physical LEDs |
| J24M | P0 | Hardware required | 3 | M3 | Avoid dropouts and overload | `jam+mod` | — | Bench · peaks, stack, per-port events | Measure all three boards under load |
| J25 | P0 | Tested on all three emulated profiles | 2 | S2 | Remix without moving the beat | `slicer` | J31 | [Shuffle](jam-j25.en.md) editing, held-step refusal and repeatable Undo and Redo. Check audio continuity during edits. | Same Undo and Redo, held step |
| J26 | P0 | Tested on all three emulated profiles | 2 | M2 | Change a kit and keep exceptions | `fixed` | J24M | [Fixed Sample](jam-j26.en.md#projects-that-used-erode) keeps exceptions and ignores old ERODE values. Check the original sound after opening a copy on hardware. | Old projects, Undo, reopen |
| J27 | P0 | Tested on all three emulated profiles | 2 | M3 | Local filter retrigger | `mod+lfoui` | J24M | [TRG](jam-j27.en.md) covered the 32 LFO and track pairs and a separate continuous Drift run on all profiles. Check time and headroom on hardware. | Long Drift, 32 pairs, adjacent track |
| [J28](slices/j28.en.md) | P1 | Tested on all three emulated profiles | 3 | M2 | Build tension by touch | `jam+hooks` | MIDI,J43a | [Gate](jam-j28.en.md#c04-measurements) on upcoming sequencer notes, one MIDI row. Verify release timing and wake on hardware. | Release, Stop, page, Save excludes offset |
| [J29](slices/j29.en.md) | P2 | Under study | 2 | M3 | Animate an external synth | `jam+midifx` | J24M | [Motion](jam-j29.en.md) waits for a new press after a refusal. Verify receiver queues and note endings before continuous CC74. | Jack and USB, duplicates, Off first |
| J30 | P3 | Implemented in C23 | 2 | L3 | Modulate one internal macro | `mod+synthed` | + | [LFO1 Filter Locks](jam-j78.en.md#j30--a-single-destination). Play+ VAP Synth 1 only. Modulate CC105 locks for one run and restore the base at Stop. | Switch patches with no residual value |
| J31 | P0 | Tested on all three emulated profiles | 3 | M3 | Audition before placement | `slicer` | J24M | [Resident pad](jam-j31.en.md) before Play and cancellation on a simulated reload. Repeat with a real project on the virtual card. | Before Play, reload, DMA |
| J32 | P0 | Tested on all three emulated profiles | 2 | S2 | Recover a lost cut | `slicer` | J24M | [Cut recovery](jam-j32.en.md) covers APPLY, a held step, retry and stale sources. Check the combined gesture on the panel. | APPLY, held step, stale fingerprint |
| J33 | P0 | Tested on all three emulated profiles | 1 | S2 | Find the right threshold | `beat` | [Play+ and resident mono on Play](jam-j35b.en.md) | [Distinct sensitivity levels](jam-j33.en.md) on Play+ and resident mono material on Play. Check the physical knob and transients by ear. | 16→1, no PCM reread |
| [J34](slices/j34.en.md) | P2 | Implemented in C23 | 2 | L2 | Slice a whole loop | `beat` | + J33 | [BeatRAM](jam-j34.en.md#two-seconds-of-stereo-on-play). Play+ only. Opt in to a whole stereo loop below 131,072 frames. A pool edit cancels the scan. | 2 s stereo, same thresholds, cancel |
| J35 | P3 | Tested on all three emulated profiles | 2 | L3 | Beat on original Play | `beat` | RT,K J34 | [Beat on Play](jam-j35b.en.md) accepts short resident mono samples. Measure deadlines and listen for clicks on both original Play boards. | Same signal, same cuts as Play+ |
| J36 | P3 | Under study | 1 | L3 | Continuous high pitches | `stream+streamk` | J24M | [C25 shares aligned reads](jam-j36.en.md#c25-streaming). Measure misses on real cards. | Above 105, several SD cards |
| J37 | P3 | Implemented in C23 | 1 | L3 | Sustain a sound without clicks | `mod+stream` | J44b\* | [Short loops](jam-j36.en.md#j37--resident-sample-boundaries). Repeat a resident forward region. Check the joins by ear. A tagged mask recalls eligible rows. | Seam and recall compatible with Slice |
| J38 | P4 | Implemented in C23 | 1 | S2 | Reach more CCs | `ccpreset` | — | [Send CC](jam-j38.en.md). Send one of eight additional controllers over a known Jack or USB route. No additional lock bank. | Switch silently, preserve locks |
| [J39](slices/j39.en.md) | P2 | Tested on all three emulated profiles | 2 | S2 | Isolate a dense phrase | `jam_loop` | — | [Loop priority](jam-j39.en.md) under contention. Listen for shortened releases at a unison. | 32 competing attacks and selection changes |
| J40 | P3 | Under study | 1 | L3 | Replay longer takes | `jam_loop` | J24M | [Compare 32 and 42 entries](jam-j40.en.md). Resolve early releases after eviction before increasing capacity. | Over 32 attacks, no lost releases |
| [J41](slices/j41.en.md) | P2 | Under study | 2 | L3 | Play Echo with Loop | `jam+jam_loop` | J42b,J24M | [Echo releases its notes before Loop starts](jam-j41.en.md). Simultaneous effects remain open. | Count overload, Stop drains all |
| J42 | P0 | Tested on all three emulated profiles | 3 | M2 | Preserve note tails | `jam_chord+midifx` | — | [Echo and ARP](jam-j42.en.md#keep-an-echo-ringing-after-stop) preserve releases after Stop. Check unisons on receivers and measure the longest Stop burst. | Two Offs at block 396, live pad immediate |
| J43 | P0 | Tested on all three emulated profiles | 3 | M2 | See what is playing | `jam+ui` | — | [Jam controls](jam-j43.en.md) during playback with one Jack route. Check Back during a sustained note and on USB. | Back during playback, no lost release |
| J44 | P0 | Tested on all three emulated profiles | 3 | M3 | Reopen projects safely | `mod+fixed` | — | [Recovery](jam-j44.en.md#what-happens-at-restart) handles different layouts under one name. Check real storage delays and power interruption with disposable copies. | Factory and old→Jam, preserve unknowns |
| J45 | P3 | Under study | 1 | L3 | More independent motion | `mod+lfoui` | J24M,J44b\* | [448 routes on four sources](jam-j45.en.md) tested. Measure the live audio budget before adding banks. | Legacy routes, stack and CPU |
| J46 | P4 | Under study | 1 | L3 | Granular textures | `stream` | J24M | [One tapered grain](jam-j36.en.md#j46--one-resident-grain) in a host test. Check a single resident voice on the instrument. | Bounded peaks, no audio SD access |
| J47 | P3 | Under study | 1 | M3 | Carve out frequencies | `svf` | J24M | [Notch experiment](jam-j45.en.md#j47--notch-experiment) in isolation. Listen for changes when switching slopes. | Resonance and level on eight tracks |
| J48 | P4 | Under study | 1 | L3 | Separate USB mix channels | `usbaudio` | J24M | [USB meters](jam-j48.en.md#following-a-quiet-return) follow quiet signals to zero. Verify independent returns, startup and Windows transfers. | Returns, startup, Windows transfers |
| J49 | P4 | Implemented in C23 | 1 | L3 | Control another instrument | `hooks+jam` | Norns | [USB Grid](jam-j49.en.md). Dedicated receiver and channel 16. Outgoing pads and relative knobs only. Test cable loss separately. | Restore pads and notes after disconnect |
| J50 | P4 | Under study | 1 | L3 | Expand percussion | `synthed` | + J24M | [Two PERC voices](jam-j78.en.md#j50--existing-percussion-voices) keep their individual settings. Check the mix. | Listening, peaks, Undo and recall |
| J51 | P3 | Under study | 1 | M2 | Accelerating echoes | `jam` | J42b,J24M | [Fixed Echo vs six shorter intervals](jam-j51.en.md). Check a single voice with a reserved release. | Six taps, reserved release, tail cut |
| [J52](slices/j52.en.md) | P1 | Tested on all three emulated profiles | 2 | S2 | Shift bass pitch on one pass | `jam+jam_chord` | MIDI | [Cycles](jam-j52.en.md) covered 15 and 16 steps, Mashup, Repeater and unison releases at the Jack driver. Check the receiver and physical timing. | 15 against 16, release the right pitch |
| J53 | P4 | Under study | 1 | L3 | Transform incoming playing | `hooks+midifx` | J42b,J24M | [115 pitch pairs in a model](jam-j53.en.md). Verify real input and release ownership. | Clock loss, disconnect without feedback |
| J54 | P3 | Implemented in C23 | 1 | M3 | Emphasise one attack | `mod+jam` | J27 | [TRG Half](jam-j45.en.md#j54--half-depth-on-one-step). Halve local modulation on a selected Sample attack. Check repeats, swing and mutes. | Other steps and phases unchanged |
| [J55](slices/j55.en.md) | P2 | Tested on all three emulated profiles | 3 | M3 | Move between two textures | `mod+jam` | J28a | [HAND](jam-j55.en.md) on one Sample track. Check feel and audio deadlines. Continuous MIDI control still depends on J29. | Endpoints and return, CC only after J29 |
| J56 | P3 | Implemented in C23 | 1 | L3 | Chain sections | `jam+hooks` | — | [Chain](jam-j56.en.md). Alternate two visited nonempty variations on one open row every one or four passes. | Two nonempty variations, manual wins |
| [J57](slices/j57.en.md) | P1 | Tested on all three emulated profiles | 3 | S2 | Refresh a groove every four passes | `jam` | J43a | [Auto Fill](jam-b01.en.md#quick-restarts) checks stopped transport on Play. Test external clock starts and rapid changes on hardware. | Manual priority, Stop and restart |
| [J58](slices/j58.en.md) | P1 | Tested on all three emulated profiles | 3 | M2 | Vary bass within its vocabulary | `rnd+thin` | — | [Back cancels the draw](jam-c0r.en.md) and Home Save stores a session. Check held steps and physical key releases. | Jack, Undo, Redo. Clear on exit |
| [J59](slices/j59.en.md) | P1 | Implemented in C23 | 3 | M2 | Keep a melody for this session | `jam` | MIDI | [Déjà Vu](jam-j59.en.md). Eight repeatable five- and seven-hit contours. No learned phrase memory. | Five values over sixteen, rest and resume |
| [J60](jam-j60.en.md) | P1 | Tested on all three emulated profiles | 2 | M2 | Evolve a phrase in either bank | `rnd+thin` | J58a,J57a | [C17](jam-j60.en.md#c17-panel-checks) changed the preview twice, froze it and returned to zero in both banks. Check the physical gesture, timing and the sound. | Four passes, freeze, return, no automatic Undo |
| [J61](slices/j61.en.md) | P2 | Tested on all three emulated profiles | 2 | M2 | Make space for bass | `jam` | — | [Pulse Avoid](jam-j61.en.md#live-mode-changes) preserves the reserved steps across mode changes. Check rapid edits and sustained MIDI on the device. | Same with reversed order, preserve protections |
| [J62](slices/j62.en.md) | P2 | Tested on all three emulated profiles | 2 | M2 | Build drum density gradually | `jam` | J22 | [Stack](jam-j62.en.md#switching-during-playback) changes its map and Fill rule together. Check dense rolls and sustained notes under load. | Nested positions, rotation, protections |
| J63 | P4 | Implemented in C23 | 1 | L3 | Explore grooves by movement | `jam` | J62 | [Groove XY and Fill XY](jam-j63.en.md). Blend four rhythmic weightings in nine positions on one row. | Corners, centre, independent densities |
| J64 | P3 | Tested on all three emulated profiles | 1 | M2 | Recall familiar transitions | `rnd` | J58a | [Vary Links](jam-j64-links.en.md#c08-checks) on whole rows of single notes. Compare both banks by ear. | Maximum fidelity invents no edge |
| [J65](slices/j65.en.md) | P1 | Tested on all three emulated profiles | 2 | S2 | Change snares and keep the kick | `slicer` | J25,J31 | [Slicer pins](jam-j65.en.md) for all occurrences of an original slice. Check pad feedback and audio continuity. | Multiplicities, no valid swap, Undo |
| [J66](slices/j66.en.md) | P2 | Implemented in C23 | 2 | M3 | Make one line answer another | `jam` | MIDI | [Same Above and Contra Above](jam-j66.en.md). Use a monophonic external MIDI lead and a separate channel for the answer. | Unison and contrary motion, 15 against 16 |
| [J67](slices/j67.en.md) | P2 | Implemented in C23 | 3 | M2 | Build intensity by bringing tracks in | `jam` | J43a | [Energy](jam-j67.en.md). Admit the first one to eight rows in both banks. Mute and Solo stay independent. | Keep mutes across banks |
| J68 | P3 | Implemented in C23 | 1 | M2 | Bring motion home | `mod` | J55a | [Wander Home](jam-j45.en.md#j68--wander-and-home). Bring temporary Attack or Decay movement back to its base immediately or over one to eight bars. | Immediate then 1, 2 or 4 bars |
| [J69](slices/j69.en.md) | P2 | Under study | 2 | L3 | Keep the last complete pass | `jam_loop+jam` | J42b,J24M | [15- and 16-step tests](jam-j69.en.md) show that Loop holds only part of the pass. Capture after Line and Cycles and before effects. Refuse conflicts with Pulses and occupied variations. | Reject loss, occupied variation or held note |
| J70 | P4 | Implemented in C23 | 1 | L3 | Shape tension across a piece | `jam` | J56 | [Weighted Chain](jam-j70.en.md). Draw between two variations every four turns with 3 to 1 or 1 to 3 odds. | Minimum repeats, manual priority |
| J71 | P4 | Covered by existing controls | 1 | S1 | Regenerate one parameter | `rnd` | — | [Randomize by field](jam-j71.en.md) covers single fields and two paired edits. Slides are separate. | Only selected fields change |
| [J72](slices/j72.en.md) | P1 | Tested on all three emulated profiles | 2 | M2 | Offset pitch and accents | `jam` | MIDI | B01, three emulated profiles. [Arch 7 with Skip 5](jam-j17.en.md) in All MIDI over 211 hits. | Minimum period of 35, return on 211 |
| J73 | P4 | Implemented in C23 | 1 | L3 | Answer a human phrase | `midifx+jam` | J53 | [Key Reply](jam-j73.en.md). One answer after the final isometric key release while stopped. External input still depends on J53. | Human input interrupts reply without feedback |
| J74 | P4 | Implemented in C23 | 1 | M2 | Explore a two-axis contour | `jam` | J59 | [XY 4×4](jam-j59.en.md). Run through sixteen pitch offsets on a fixed path with separate clocks per track. | Both axes simultaneous, single read |
| J75 | P4 | Implemented in C23 | 1 | M2 | Mutate a rhythm | `jam` | J62 | [Mutate and Fill Mutate](jam-j63.en.md). Move one eligible hit with a 1–128 seed. Pins and protected rests stay put. | 15 and 16 steps, reset to seed |
| J76 | P3 | Implemented in C23 | 1 | M3 | Answer an accent | `jam` | J51,J42b | [Accent Reply](jam-j76.en.md). One octave reply on reserved channel 16 for a strong attack. Keep the receiver separate. | One generation, silent at Stop |
| [J77](slices/j77.en.md) | P2 | Implemented in C23 | 2 | M2 | Use an LFO for pitch | `jam+mod` | MIDI | [LFO4 Shape](jam-j77.en.md). Use shape, polarity and depth over eight or sixteen positions. The clock comes from the grid or hits. | Hold pitch and release correctly through modulation |
| J78 | P3 | Implemented in C23 | 1 | M2 | Compare timbre variants | `synthrand+synthed` | + | [Patch comparison](jam-j78.en.md). Play+ only. Switch between a synth patch and a draw. Test the result by ear. | Cancel, change patch, recover parent |
| [J79](slices/j79.en.md) | P1 | Tested on all three emulated profiles | 3 | S2 | Compare two ideas before Save | `rnd` | J58a | [Previous](jam-j79.en.md) keeps the chosen draw through Save. Test held notes on an external receiver. | A ↔ B, invalidate on edit |
| J80 | P3 | Tested on all three emulated profiles | 1 | M2 | Invert a phrase | `rnd` | — | [Invert](jam-j80.en.md#invert-intervals) on single notes. Verify chords separately and check the timing by ear. | Double reversal identical, scale and limits |

**J44a prototype.** The appended block has 2,312, 1,636 and 8,396 bytes free on Play+, RT and K66. Jam has 44 bytes left. See [measurements and qualification conditions](jam-campagne.en.md#j44a).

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
| 3 | [Beat on Play+](beat-slicer.md) accepts up to 32 slices. The original limit was less than 256 KiB. C23 also supports [BeatRAM](jam-j34.en.md#two-seconds-of-stereo-on-play) below 131,072 stereo frames. Manual slicing allows 64 slices. | Check memory and playback with a two-second stereo loop on Play+. [RT and K66](jam-j35b.en.md) use short resident mono samples. |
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

**For each stage.** Use Claude Opus 5.6 at xhigh effort for the [design and implementation reviews](jam-integration.en.md#revue-et-livraison-de-chaque-tranche). Run all three profiles, including extended MIDI tests, interrupts, panel controls and legacy project loading. Check repeatability, undo and note releases. Update the English guide and gallery. Report virtual tests separately from hardware observations.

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
