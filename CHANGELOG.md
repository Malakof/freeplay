# Changelog

## [FreePlay Jam C25 · Play+ Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c25-test.1) · 26 December 2026

- Apply the first Sample Start click from Home to the held Slice step before the standard Start control can move its boundary.
- Use the original slice selection for every whole hit in a group. One Undo from Home restores both assigned and whole hits. [Try it](docs/beat-slicer.md#edit-held-steps).
- Share matching reads across private voice buffers and rotate equal deadlines. [C24 and C25 measurements](docs/jam-j36.en.md#c25-streaming) cover aligned, paired, staggered and independent streams.
- Keep the [Play+ kit](docs/jam-c25-install.en.md) private. Hardware tests remain open.

## [FreePlay Jam C24 · Play+ Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c24-test.1) · 26 December 2026

- Port display, scanner, long path, stereo and sample pack fixes from FreePlay 1.0.3 and 1.0.4. [Upstream comparison](docs/jam-roadmap.en.md#upstream-changes).
- Assign a slice to a held step with a pad or encoder. Keep latched selections, Beat preview and cut recovery separate.
- Protect silent steps in Walk and Mirror, align preview with Save at zero and guard ARP drawing when the last note ends.
- Search the [Jam catalogue](https://malakof.github.io/freeplay/#controls) by name or roadmap identifier, browse all 14 added Randomize modes and open the [240-screen gallery](docs/screenshots.md).
- [Read the first test instructions](docs/jam-c24-install.en.md). Only Play+ running official 1.3.0 is in scope. Hardware validation is open.

## [FreePlay Jam C23 · Play+ Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c23-test.1) · 26 December 2026

- Prepare a [private Play+ kit](https://github.com/Malakof/freeplay/blob/jam-c23-test.1/docs/DEVELOPING.md#play-first-hardware-test) with separate official recovery, exact digests and a [first-session checklist](https://github.com/Malakof/freeplay/blob/jam-c23-test.1/docs/TESTING.md#first-session-on-play). The candidate is byte-identical to C23 Preview 1. Hardware validation is open.
- Explore the [presentation site](https://malakof.github.io/freeplay/), the [238-screen gallery](https://github.com/Malakof/freeplay/blob/jam-c23-test.1/docs/screenshots.md) and the [12 remaining studies](https://github.com/Malakof/freeplay/blob/jam-c23-test.1/docs/jam-roadmap.en.md#remaining-work). The public release contains no PPF files.


## [FreePlay Jam C23 · Source preview 1](https://github.com/Malakof/freeplay/releases/tag/jam-c23-preview.1) · 26 December 2026

For Play+ 1.3.0 and Play 1.6.0 (RT and K66) in emulation only. [All 19 controls and their limits](docs/jam-roadmap.en.md#c23-controls) · [Build instructions](docs/DEVELOPING.md#c23-source-preview) · [Test results](docs/jam-campagne.en.md#c23) · [Gallery](docs/screenshots.md)

- [Mutate](docs/jam-j63.en.md) moves one hit and Groove XY blends four rhythms. Use **Shift + touch Chance** for a temporary Fill. The physical Fill key still opens the editor and applies a generator on the next press.
- Alternate two variations with [Chain](docs/jam-j56.en.md), favour one with [Weighted Chain](docs/jam-j70.en.md) or bring in one row at a time with [Energy](docs/jam-j67.en.md).
- Try [Déjà Vu or XY 4×4](docs/jam-j59.en.md), follow a MIDI lead in the [same or opposite direction](docs/jam-j66.en.md) or shape notes with [LFO4](docs/jam-j77.en.md).
- [TRG Half and Wander Home](docs/jam-j45.en.md#j54-and-j68--one-attack-and-return-to-base) change how modulation starts and returns. [Short loops](docs/jam-j36.en.md#j37--resident-sample-boundaries) repeat a resident region on One Shot tracks.
- Send an [extra controller](docs/jam-j38.en.md), answer a [keyboard note](docs/jam-j73.en.md) or an [accent](docs/jam-j76.en.md), or use the [USB Grid adapter](docs/jam-j49.en.md) with a dedicated receiver. Reserve channel 16 before enabling Accent Reply or USB Grid.
- On Play+, compare [two synth patches](docs/jam-j78.en.md), try LFO1 on VAP Synth 1 filter locks or import a [BeatRAM stereo loop](docs/jam-j34.en.md#two-seconds-of-stereo-on-play).
- Missing settings use neutral defaults. Keep copies of both the project and its workspace before switching versions. Saves that use these controls can require Jam.

## [FreePlay Jam C22 · Source preview 1](https://github.com/Malakof/freeplay/releases/tag/jam-c22-preview.1) · 26 December 2026

For Play+ 1.3.0 and Play 1.6.0 (RT and K66) in emulation only. [Build instructions](docs/DEVELOPING.md#c22-source-preview) · [Results and limits](docs/jam-campagne.en.md#c22) · [Gallery](docs/screenshots.md) · [Roadmap](docs/jam-roadmap.en.md#beta-progress)

- [Pulse Avoid](docs/jam-j61.en.md#live-mode-changes) and [Stack](docs/jam-j62.en.md#switching-during-playback) now switch the rhythm and Fill rule together. Rotated previews retain their pinned rests.
- With [Vary](docs/jam-c0r.en.md) open, Back cancels the preview. Save at Home stores the session again. A draw with unchanged pitches keeps Redo available. [Previous](docs/jam-j79.en.md) passed held-note checks.
- [Auto Fill](docs/jam-b01.en.md#quick-restarts) starts a fresh count even when the panel restarts before the next screen refresh. The fourth pass still respects Repeat and manual holds.
- [Beat](docs/jam-j35b.en.md#checking-a-preview-during-playback) cancels obsolete cuts when the sample pool changes. A louder tail in the previous window no longer pulls the next cut backwards.
- [Echo and ARP](docs/jam-j42.en.md#keep-an-echo-ringing-after-stop) handle delayed note endings after Stop, including a fifth group of interrupted notes. New gates retain their release velocity.
- [Project recovery](docs/jam-j44.en.md#what-happens-at-restart) compares settings layouts when a working copy shares the project name. If **Project chosen** appears, back up both files before editing, saving or switching projects.
- [Fixed Sample](docs/jam-j26.en.md#projects-that-used-erode) passed a legacy project check through Undo, Redo, Save As and a fresh reopen. Keep a backup before using the bytes that once stored ERODE.

## [FreePlay Jam C18 · Source preview 1](https://github.com/Malakof/freeplay/releases/tag/jam-c18-preview.1) · 26 December 2026

[Build for emulation](docs/DEVELOPING.md#c18-source-preview) · [Results and limits](docs/jam-campagne.en.md#c18) · [Gallery](docs/screenshots.md)

- [Vary Run](docs/jam-j60.en.md#c17-panel-checks) passed automatic changes, freeze and return to zero in Sample and MIDI on all three C17 profiles.
- After one hit, [Drift](docs/jam-j27.en.md) matched the reference for 480,910 uninterrupted blocks on each C18 profile, including the former 16-bit boundary.
- [Cycles](docs/jam-j52.en.md) passed 15- and 16-step pitch and note release checks at the virtual Jack driver, including unisons and non-linear playback.
- The [palette check](docs/jam-j24.en.md#what-the-emulator-checked) covers the default at the display boot hook and LED commands for locks, selection and muted rows on all three emulated profiles.
- The [Drift test](cfw/tests/test_j27_matrix.py) checks all 32 LFO and track pairs on C18 with staggered hits and a neighbouring voice.
- The [USB meters](docs/jam-j48.en.md#following-a-quiet-return) refresh when a quiet signal appears or falls to zero. The Outputs page follows the Reverb and Delay order where those labels are shown.
- C13 and C14 each passed all 63 factory project openings on isolated virtual cards. Opening a project does not establish playback quality.
- The [Beat threshold checks](docs/jam-j33.en.md#later-c17-emulator-checks) cover wraparound, cached peaks, the delay before Apply and Undo across the three emulated profiles.
- The [emulator results](docs/jam-roadmap.en.md#emulator-results) now document the tested scope and remaining checks for J25, J31, J32, J39, J43, J55, J65.
- The [roadmap](docs/jam-roadmap.en.md#prototype-checks) now distinguishes partial software checks from outstanding playback, project and physical panel tests.
- The [emulator results](docs/jam-roadmap.en.md#emulator-results) identify the exact checks for Gate, Vary Links, Invert and Line, with separate follow-up work for each.
- C10 and C11 each opened all 63 factory examples in emulation, covering 27 projects on Play+ and 18 on each original Play profile.
- [Motion](docs/jam-j29.en.md) waits for a new press after a refusal. [Map and Matrix](docs/jam-j55.en.md#opening-map-or-matrix-with-a-track-selected) edit the selected Sample tracks from the first touch.
- C16 adds [Invert](docs/jam-j80.en.md#invert-intervals), gives [waiting Loop notes](docs/jam-j39.en.md) their turn, fixes [Echo release order](docs/jam-j41.en.md) and protects held controls on the [variation grid](docs/jam-j56-cancel.en.md) and [Slicer](docs/jam-j35b.en.md).
- C09 opened all 63 factory examples in emulation, including 27 on Play+ and 18 on each original Play profile.
- The [CC preset guide](docs/jam-j38.en.md#can-i-reach-a-second-set-of-controls) explains which edits can send a note while stopped and how switching assignments redirects existing locks.
- The [two-track Phrase guide](docs/jam-j59.en.md) shows when the new shape takes effect and how to return to the opening. It explains what happens to older settings on Open.
- Two [Stack moves](docs/jam-j63.en.md#move-the-hit-on-step-10-to-step-11) now have panel checks for 15 and 16 steps. C08 opened all 63 factory examples in emulation.
- C14 aligns [Randomize](docs/jam-j71.en.md) with Save on steps missing volume, velocity or duration.
- The [Stack guide](docs/jam-j63.en.md#move-the-hit-on-step-10-to-step-11) shows five ways to move a hit and put it back on 15 or 16 steps. It explains when a new pin can change the hit count or reset rotation.
- C13 lets you [cancel a pending variation change](docs/jam-j56-cancel.en.md) by tapping and releasing the playing slot before the track wraps.
- C12 keeps [missing pitches](docs/jam-j80.en.md#missing-pitches-in-c12) out of the preview and clears held pads on a [Slicer](docs/jam-j35b.en.md) exit during a sample load.
- C11 adds [Preview CC](docs/jam-j38.en.md) and prevents [Save Preset](docs/jam-j38-save.en.md) from replacing a file after a failed read. An interrupted write can still damage the file.
- C10 brings [Beat](docs/jam-j35b.en.md) to resident mono samples on Play RT and K66. Wait for sample loading to finish before entering the Slicer.
- C09 adds [HAND](docs/jam-j55.en.md) for one Sample track. A pitch returns on the next foreground update for the same voice, unless a newer edit has replaced it.
- C08 adds [Vary Links](docs/jam-j64-links.en.md) for whole tracks with recurring pitches. Enable it from the Jam menu at 0%. It works with A/B and Run.
- C07 gives selected MIDI rows priority during [Loop capture](docs/jam-j39.en.md) and leaves incomplete pitch pairs unchanged in [Mirror](docs/jam-j80.en.md).
- [Two MIDI tracks](docs/jam-j66.en.md) kept their order at 224 simultaneous attacks per profile. An [LFO timing test](docs/jam-j77.en.md) shows why the proposed pitch shift can change when a Sample voice starts.
- [Variation changes](docs/jam-j56.en.md) can remain queued even after tapping the current slot. The [Follow Actions experiment](docs/jam-j70.en.md) tests weights and empty slots offline.
- [Call & Response](docs/jam-j73.en.md) explains the existing grid command and tests a separate model for detecting the end of a performed phrase.
- [USB return](docs/jam-j48.en.md) explains why effects can still sound at Through 0. [Routing incoming notes](docs/jam-j53.en.md) covers release tracking and port order in a simulation.
- [Play+ synth tests](docs/jam-j78.en.md) show which later edits Undo can discard. The [external control study](docs/jam-j49.en.md) checks which pads reach the local scene handler.
- [LFO tests](docs/jam-j45.en.md) exercise all 448 routes and show a limit when restoring a clipped value. [Accent response](docs/jam-j76.en.md) tests the timing of one forced echo.
- [Motion on Jack and USB](docs/jam-j29.en.md) explains when controller values return to their starting point. [Capturing a pass](docs/jam-j69.en.md) compares a full track with the notes in the last beat.
- [High notes and sample boundaries](docs/jam-j36.en.md) documents missed frames under controlled refill schedules, envelope restarts and a single grain simulated on a computer.
- [Mute and Solo](docs/jam-j67.en.md) covers changing banks while MIDI notes play. CC74 can still reach a muted track. The [Echo interval comparison](docs/jam-j51.en.md) measures six repeats. [Echo and Loop](docs/jam-j41.en.md) can cut a note short when they share its channel and pitch.
- The [Vary listening guide](docs/jam-j64.en.md) compares 1,024 draws with an experiment that preserves transitions between pitches.
- The [Loop comparison](docs/jam-j40.en.md) reproduces a shortened repeated note after eviction. The [rhythm comparison](docs/jam-j63.en.md) checks two ways to move hits around protected steps. Both are test tools.
- The [Play detector experiment](docs/jam-j35.en.md) compares six signals with the Play+ reference at sixteen sensitivity settings. Both Play profiles still use manual slicing.
- The [Phrase listening test](docs/jam-j59.en.md) compares two MIDI tracks with different rhythms. It covers the existing presets and the clock limit for a future 4 × 4 sequence.
- The [Beat guide](docs/jam-j34.en.md) lists one- and two-bar loops at 170 BPM that fit in memory. The new tests cover analysis, cancellation and Undo. The sample size limit is unchanged.
- [C06](docs/jam-j60.en.md#c06-checks) preserves [Redo in the open Vary editor](docs/jam-c0r.en.md) at 0%. Save from home can still clear Redo.
- [Vary Run](docs/jam-j60.en.md) changes a single track every four loops in C06. The first Save during Run freezes the preview. A second press writes it.
- [C04](docs/jam-j28.en.md) shortens upcoming sequenced notes while you hold the lower left key on the empty Perform preset. The base note length stays editable.
- [C05](docs/jam-j61.en.md) previews one track in the gaps of another. Pulse Avoid defaults to Off when opening a project. The guide shows two refusals that display a green tick.
- [C03](docs/jam-j62.en.md) adds Stack and Fill Stack. Turning through Follow with every source pinned now preserves the requested density when returning to the original mode.
- [C02](docs/jam-c02.en.md) combines scale degrees, pins for repeated slices and the previous Vary draw on all three emulator profiles. The saved modulation format is unchanged.
- [Live controls and test sessions](docs/jam-ergonomie-live.en.md) map the controls, conflicts and exit gestures across 21 development proposals. The individual notes distinguish existing features, experimental branches and hardware checks. [English roadmap](docs/jam-roadmap.en.md#priorities-by-lot)

### Cycles, Shuffle and Vary trials

- [Four Cycle pitch settings](docs/jam-j52.en.md) shift notes by one or two degrees on selected passes.
- [Pin a slice](docs/jam-j65.en.md) to protect all its hits in Shuffle.
- [Compare the last two Vary draws](docs/jam-j79.en.md) at 100% on one track.

### C01 · Pulses memory

- [What to send after a test](docs/TESTING.md#send-a-test-report) shows the build label, diagnostic files and the Undo side effect of Shift + Back.

- Keep all 64 pin positions in eight bytes. Reserve the other 56 bytes for temporary controls without changing the saved settings or their defaults.
- Compare four modes and six lengths per profile against B2R with [the ARM replay](cfw/tests/vdev_c01_pins.py). See [beta progress](docs/jam-roadmap.en.md#beta-progress) for qualification status.

### B2R · Length and Vary checks

- [Compare four draws and check the Length target](docs/jam-gestures.en.md). Five Play+ captures show the selection and default changes. Added repeatable panel tests for both banks on all three profiles.

### B2R · Filter locks after Repeat

- Keep the previous note’s Repeat filter ramp out of the locked filter send on bank two. The device mapping, the individual Chance decisions and live Randomize still apply. Set Filter CC to 0% in Randomize to hear the step without that override. The test compares received CC values and note ends on three emulated profiles.
- Ordinary notes may still inherit a filter change. Hardware, timing and listening checks are outstanding.
- [Filter walkthrough](docs/jam-b2r.en.md) · [Measures and limitations](docs/jam-campagne.en.md#b2r)

### B2L · Locked steps and Vary feedback

- Keep p3 in emulation. A failed Rnd Repeat action left the final cutoff CC at an unintended value on 6 of 15 locked visits in the comparison with B02.

- Keep P-Lock steps silent during playback even with Rnd Note. Apply the cutoff action of each passing Chance pair on the second bank. Sample locks still use the stored value. Avoid Rnd Repeat for precise controller automation.
- Identify Vary when Save writes no notes and Redo is no longer available. Flag a changed source, a missing second pitch or a multiple-track selection with a warning.
- [Play a held note](docs/jam-b2l.en.md) · [Test record](docs/jam-campagne.en.md#b2l)

### B02 · Vary and first-step counting (J58a and J14)

- [Vary](docs/jam-b02.en.md) draws from the eligible pitches on one selected row. The amount is reversible. Save uses the last published preview. A stale selection clears the amount without changing the draw or writing to the grid.
- A zero amount or an identical result leaves the draw available. A **No change** message refers to the notes. As with stock Randomize, even an empty Save can remove a previous Redo. Use Redo before pressing Save.
- [Cycles](docs/jam-j14.en.md) counts each physical visit to step one, including silent steps and attacks suppressed by Live Rec. Repeat and direct keys do not count as additional visits. The manual Fill release message now reads **Fill released**, as automatic Fill may still be active.
- No new project fields. Validation on physical boards and musical evaluation remain open.

- Known limitation on B02. A P-Lock with Rnd Note in Action 1 can retrigger a note and send a controller twice. See the [reproduction and workaround](docs/jam-campagne.en.md#verrous).

### B01 · Auto Fill prototype (J57a)

- [Auto Fill](docs/jam-b01.en.md) uses a sample or MIDI track as the reference for a Fill every fourth pass. The setting defaults to **Off** and resets when a project opens. The project format is unchanged.
- **Fill held**, **No Fill** and **Hits Mirror** follow the schedule. Manual Fill can add a turnaround without resetting the count. During an **On Fill** or **Fill Follow** preview, the previewed track responds to manual Fill alone.
- The prototype requires all 16 tracks to play forwards at 1/1 on their first variation. After a timing or pattern change, restore those settings and restart from a full stop. All 141 regression runs, nine additional step tests and 63 factory project openings passed in emulation. Hardware and listening tests are pending.

### A01 · Development build for wave A

- [Jam controls](docs/jam-a01.en.md) group performance, pattern, variation and diagnostic settings. Editing Cycles or Line briefly shows the target, phase and last observed MIDI output.
- Inversions preserve live pad releases and their velocity. Only a scheduled release from the same track can follow a displaced pitch. A full eight-input chord passes releases through.
- A failed settings read can no longer authorise overwriting the file. A differing workspace is kept separate on restart. The project format, neutral defaults and backwards reader are unchanged.

### J43 · Display prototype

- [Settings → Firmware](docs/jam-j43.en.md) now shows FreePlay Jam, the work item and the base version on a single row. The full system identifier retains the upstream FreePlay version.
- This display build follows J44a. Project formats are unchanged. J43 and J44 refer to work items, independent of release order.

### J44a · Local prototype

- [Opening older projects and factory sets](docs/jam-j44.en.md) clears active Jam transformations while keeping session preferences. Missing settings get neutral defaults. The firmware menu label contains the **J44** suffix but clips it on screen. This build includes J42a.
- **Settings unsaved** warns that Jam rejected the project settings file and will skip writing it. Use **Save Project As** with an unused name. Older firmware may overwrite newer formats.
- In-memory ARM checks passed for 11 project formats and 10 workspace formats on Play+, RT and K66. All 63 factory demo and board combinations loaded in emulation. The project directories stayed intact. The firmware updated some workspace settings. Listening and hardware checks are pending.

### J42a · Step ARP and Slicer

- [Step ARP overlap](docs/jam-j42.en.md) addresses [issue #2](https://github.com/Malakof/freeplay/issues/2) during uninterrupted playback. A scheduled release from the same track can wait for the generated upper note to end. The Jack test passed in emulation on all three profiles. Hardware checks are pending.
- The Slicer shows **Release steps** when a held step blocks Shuffle or cut undo. Cut undo distinguishes **No cut undo** from **Source changed**.

### Live performance and modulation

- [J20 · Pulses On Fill](docs/jam-j20.en.md) keeps the prepared rhythm on the pads and plays it only while Chance is held with the momentary Fill gesture. Rotate and pinned steps remain available.
- [J21 · Hits Mirror](docs/jam-j21.en.md) reverses Groove accents and Phrase pitch offsets during Fill while keeping the attack count.
- [J22 · Follow and Repeat](docs/jam-j22.en.md) lets new hits follow the last unpinned playable source continuously or during Fill. A successful Repeat confirmation consumes one touch to prevent accidental further edits.
- [J23 · Unipolar LFO](docs/jam-j23.en.md) adds a POL setting per global LFO. Each route keeps its own sign. The project layout stays the same.
- [J24 · Jam LED palettes](docs/jam-j24.en.md) adds two session options for Pulses, Groove, Phrase, Perform flashes and Randomize previews. Physical LED contrast remains unverified.
- [Audio CPU in development](docs/jam-audio-cpu.en.md) adds average and peak block load, overruns and rejected MIDI channel echo pairs. Hardware timing remains unverified.

### Sample, LFO and Slicer prototypes

- [J25 · Slice Shuffle](docs/jam-j25.en.md) previews a new order for slices already assigned to steps. **REROLL** changes the proposal. Confirm once to update assignments while keeping timing, accents and cuts intact.
- [J26 · Fixed Sample](docs/jam-j26.en.md) previews replacements and keeps hits with other samples. Enable follow for new pads on this track.
- [J27 · LFO TRG](docs/jam-j27.en.md) restarts continuous sample modulation on each hit of a chosen track. Other tracks keep their own phase.
- [J31 · Pad audition before Play](docs/jam-j31.en.md) lets Play and Play+ preview slices before the first track playback. The sample must be fully in RAM with less than 256 KiB of PCM.

- [J32 · Cut undo](docs/jam-j32.en.md) restores the last cut edit and the affected steps’ Sample Start and End locks with **Shift + Back** on Play and Play+. This also covers Beat **APPLY** on Play+ until another edit or placement.
- [J33 · Beat preview on Play+](docs/jam-j33.en.md) lets **Sample Start** jump between distinct cut layouts in either direction. The encoder keeps all 16 sensitivity levels. All 26 stereo checks passed on a virtual Play+.

## FreePlay Jam J19 · [Beta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1)

Source release for Play+ 1.3.0 and Play 1.6.0 (RT and K66). The tag identifies the same firmware as the [J19 verification record](docs/jam-j19.en.md). No hardware validation yet. The source archives exclude the legacy 1.0.2 patches. [Guide](README.md) · [Known Step ARP overlap](https://github.com/Malakof/freeplay/issues/2)

- Protect sounding octave echoes and transposed arp notes against late sequencer releases after Stop. Preserve release counts, including unisons and another Stop. Publish each pair of echo events together.
- Reduce work in the LFO lookup, MIDI queue scan and USB meters. Keep the 17 Jam controls in a table. Reduce display code on Play and check all six compressed font streams using the linked decoder on each board.
- Add collision, preemption, K66 UART, font and audio comparison tests. Document [measurements and remaining limits](docs/jam-j19.en.md) and [Play+ kit preparation](docs/jam-j19-install.en.md). No project format change. Bundled patches still target 1.0.2.

## FreePlay Jam J18 · experimental source build

Based on [upstream 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18). [Guide](README.md) · [Test record and limitations](docs/jam-qualification.en.md)

- Play+ gains automatic Beat slicing and stereo onset detection.
- J1–J5 add MIDI fixes, Call & Response, arpeggio orders, echo variations, Thin Out and generative step, scale and timing tools.
- J6–J10 add live selection, momentary echoes, CC Motion, Strum, step arpeggios and MIDI Loop.
- J11–J15 add Jam preferences, an average audio load display, loop gate and velocity, ARP Latch, track cycles and chord inversions.
- J16–J18 add neighbour conditions, Fill, Groove, Phrase, Pulses and Rotate.
- Play+ 1.3.0 and both original Play 1.6.0 targets identify this build with `-J18`. The legacy installer still supplies the original 1.0.2 packages. Its archive keeps the official recovery image separate.
- Added virtual MIDI endurance, transport and release tests. The main-loop watchdog now covers short inputs and selects the matching Play symbols.
- Known limitation under investigation. A long step released after Stop can shorten an octave echo from a newly held pad on the same destination.

The following entries describe upstream releases.

## FreePlay 1.0.2

**Fixed**

- Randomize: turning the amount now plays the type on the screen, and applying it keeps exactly what you heard. Before, all nine FreePlay types sounded like Duke Nuke until you applied them.
- Isometric keyboard: with a knob's page open, the encoder changes that page again, so you can switch synth patches while you play. Press Back to shift the keyboard with it.

Settings → Firmware shows `1.3.0-FreePlay1.0.2` on the Play+ and `1.6.0-FreePlay1.0.2` on the original Play.

## FreePlay 1.0.1

**Fixed**

- The Master FX menu (Shift + View) shows each effect with its preset again, and a click lets you change it right in the list. In 1.0 the screen only said "Click to open".

Settings → Firmware shows `1.3.0-FreePlay1.0.1` on the Play+ and `1.6.0-FreePlay1.0.1` on the original Play.

## FreePlay 1.0

Every page redrawn, a new Slicer, four LFOs, and a lot more. Runs on the Play+ 1.3.0 and on both kinds of original Play (1.6.0, RT and K66), all three tested on hardware. Settings → Firmware shows `1.3.0-FreePlay1.0` or `1.6.0-FreePlay1.0`.

**New**

- The original Play with a K66 processor gets FreePlay too, with everything the RT Play has. One file, `PolyendPlay_FreePlay.ppf`, carries both versions, like the official firmware, and each Play installs its own.
- Every page redrawn: a home screen with the track's filter, envelope, waveform and effects at a glance, and a picture on every knob page.
- A new Slicer: 2 to 64 slices, every cut placeable by hand and snapped to a quiet point, the pads play the slices, and nothing touches the pattern until PLACE (On my trigs, Like the sample or One per step). Two engines per track: One Shot and Slice.
- Four LFOs (0.1 had two), and the Matrix on the pads: hold an LFO, press a destination. An LFO can move another LFO's rate.
- Parameter locks on every page, and lock trigs: a step that changes the sound without a new note.
- Three chance / action pairs per trig.
- Fill types: Scale Run, Harmonize, Bassline, Melodic Walk. Randomize types: Melodic Walk, Octave Jump, Mirror, Humanize, Accent, Ratchet, Chance Dice, Action Dice, Start Scatter.
- Scale and root per track.
- Isometric keyboard across the whole grid, a short press of View away.
- A new filter engine: low-pass, high-pass, band-pass and bipolar, 12 or 24 dB, per track, without clicks.
- Overdrive types per track (Drive+, Drive, Sat, Soft, Hard), and Bit Depth as a sample-rate reducer with its own bit crush.
- Reverb and Delay editors, with your own presets.
- Turn a knob while a sample plays and you hear it at once, not just on the next trig.
- Long samples stream from the SD card instead of filling the sample pool (experimental).
- File browser: favourites, a play key for files, Load Files opens where you were. The Sample Pool on one screen with waveforms. Sample packs show whether they fit before you load them.
- Arp and Echo for MIDI tracks, and synth tracks on the Play+.
- USB audio: a meter per output, your computer's audio mixed in with its own effect sends, and recording from USB straight to a sample. On the original Play, turn it on in Menu → USB Audio → USB Audio (from the next start-up).
- MIDI knob pages, with the CC knobs named by their mapping.
- Play+ synths: a patch editor on the knobs, a patch per trig, randomize.
- Track colours and pattern colours, next to the folder colours.
- Screensavers: Life, Cascade and Pipes, only while nothing plays.
- A mixer when several tracks are selected, a pattern overview, Perform cards, and what an export will write before it does.
- A crash report on the card (`FreePlay/crash.txt`) if the device ever restarts by itself.
- Faster screen: screen updates take about half the work, with exactly the same picture (Play+, RT and K66 Plays).
- Pads light up sooner: the firmware looks for changed pad lights every 2 ms instead of every 20 ms.
- A faster main loop: two checks the official firmware repeats thousands of times a second now skip empty data, so the device reads its knobs and pads about 20 % more often than 0.1 did, and about 70 % more often than the official firmware (Play+ and RT Play; partly on the K66).
- Settings → Controls: Stock puts back the official way of doing whatever FreePlay reworks.
- The installer takes Polyend's zip as downloaded, and in Chrome or Edge it can write the files to the card for you.

**Changed**

- Shift works the same way on every page: Shift + one of the two keys left of the screen picks an extra value, and it stays picked when you let go of Shift. Turn to change it. A tap of the key again, or Back, returns to the main values.
- The reverb no longer clicks when it's fed something loud (the official one does).
- LFO amounts go twice as far: at 100 % an LFO swings the whole range each way.
- Your LFO settings now go along with Save Project As.
- Delete Unused Samples asks before it deletes.
- FreePlay needs no files of its own on the card any more (0.1 had a FreePlay folder).

**Removed**

- The 0.1 Slice menu, Points and To Folder (saving slices as their own samples): the new Slicer replaces them.
- Menu → Tap Tempo: it's on the Tempo page (Shift + top key).

**Fixed**

- Recording the Play+ over USB no longer clicks. When a pattern got busy, the audio reached the computer a moment late, and the computer filled the gap with a few samples of older audio.
- Knob pages no longer slow the device down while it plays. Parameter changes during playback felt laggy in 0.1.
- Pad lights stay as the official firmware sets them while the grid shows tracks 9 to 16.
- Long sample names no longer run into other text.
- Delete Project also removes the project's LFO, Sustain and Release settings, so a new project with the same name starts clean.
- Folder colours: a folder set back to White no longer takes up one of the 96 places.
- New projects are always saved in the Projects folder (the official firmware could put one in the card's root).

**Known limits**

- LFOs, Sustain and Release work on sample tracks only.
- Slicer: a slice's pad only plays once the track has played; undo doesn't bring back a moved cut.
- Long samples: on the Play+, a long stereo sample pitched up a lot can have short gaps.

## FreePlay 0.1 beta

The first public release, for the Play+ 1.3.0 and the original Play 1.6.0 with an RT processor. Runs on my own Play+. The original Play build has only run on a virtual device.

**New**

- Slicer: pick a track with its select pad, set the slices, choose In time, Every step or My trigs, and apply. Trigs are made for you. Place cuts by hand with Points, or save each slice as its own sample.
- Two LFOs with seven shapes, tempo sync and restart on Play. Each LFO has its own amount for every track and parameter.
- Matrix: one knob per parameter, in a grid laid out like the knobs. The encoder works too.
- Hold Map and touch or turn a knob to map it.
- Knob pages show a parameter moving when an LFO is on it.
- Moving playhead in the waveform and envelope views.
- Sustain and Release on the Shift layer of the Attack / Decay knob.
- Sample Start / End editor with a waveform and zoom.
- MIDI CC presets: 8 slots of your own, and 43 synths.
- Knob-page visuals: Master VU meter and limiter history, Note keyboard, Volume and Pan meters, Filter curve, Attack / Decay envelope.
- Preset lists on Shift: reverb, delay, limiter, saturation, scale and root note.
- Folder colours in the sample pool and on the step pads.
- Tap tempo, Shift + encoder for bigger moves, Screen Brightness, Screen Dim, Knob Touch, File → Delete Project.
- Synth randomizer on the Play+.
- An installer that runs in your browser.

**Known limits**

- K66 Plays aren't supported yet.
- LFOs, Sustain and Release work on sample tracks only.
- Nothing has been tested on a real original Play.
