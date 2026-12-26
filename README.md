# FreePlay Jam · Play and Play+

[Explore the instrument](https://malakof.github.io/freeplay/) · [Jam features](https://malakof.github.io/freeplay/#controls) · [243 screenshots](docs/screenshots.md) · [Start a jam](#start-a-jam) · [Jam guides](#jam-guides) · [Roadmap](docs/jam-roadmap.en.md#beta-progress) · [Send a test report](docs/TESTING.md#send-a-test-report) · [Licences](NOTICE.md)

Turn a single kick into a rotating rhythm, vary a bass line over four passes or hold MIDI echoes under your fingers. FreePlay Jam extends [FreePlay 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18) with performance tools for the Polyend Play and Play+.

**[C25 · Play+ Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c25-test.1)** · [Build a private kit](docs/DEVELOPING.md#play-first-hardware-test) · [Installation and recovery](docs/jam-c25-install.en.md) · [19 C23 controls](docs/jam-roadmap.en.md#c23-controls) · [Test results](docs/jam-campagne.en.md#c25)

The first physical trial targets **Play+ only**. Start from official Play+ 1.3.0. Installation, recovery and sound on the instrument remain unverified. Keep original Play RT and K66 builds in the emulator. The complete 1.0 beta still has [12 open studies](docs/jam-roadmap.en.md#remaining-work).

**What changed in C25?** The first turn of Sample Start now assigns a slice to a held hit from Home. Editing a group gives the same result in either order. Voices reading the same sample in sync can share a card read. [Compare C24 and C25](docs/jam-j36.en.md#c25-streaming) · [Earlier upstream changes](docs/jam-roadmap.en.md#upstream-changes).

**Try a live Fill.** Put a kick on the first step of a 16-step track. Choose [Pulse Tools → Fill Mutate](docs/jam-j63.en.md#mutate-one-hit). Select the track, hold Shift and turn Track Length four clicks right. Turn Shift + Filter to select a seed. Leave Auto Fill off, start playback and release all pads. Hold Shift and touch Chance without turning it. Release Chance to bring the kick back. **Shift + Fill deletes steps.** The physical Fill key opens the editor. Its second press can overwrite steps.

Try [Auto Fill every fourth pass](docs/jam-b01.en.md), [Vary Run](docs/jam-j60.en.md) or [compare two draws](docs/jam-j79.en.md). In Vary, **Save** writes the preview and **Back** cancels. At Home, **Save** stores a session and **Shift + Save** recalls it. See [Save and Redo](docs/jam-c0r.en.md) and [Length gestures](docs/jam-gestures.en.md).

**[Factory sets and older projects](docs/jam-j44.en.md).** Missing settings preserve the original behaviour. If **Settings unsaved** appears, stop playback. Back up the entire card, including the working copy, before making any change. Then use **Save Project As** with an unused name. Projects that use Jam features may require Jam.

**Live controls.** Fit [a bass line around a kick](docs/jam-j61.en.md) or [shorten MIDI notes while holding a key](docs/jam-j28.en.md). Prepare a rhythm with [Pulses On Fill](docs/jam-j20.en.md), invert accents and pitch movement with [Hits Mirror](docs/jam-j21.en.md), or add hits that [follow the original melody](docs/jam-j22.en.md). Try a [unipolar LFO](docs/jam-j23.en.md) on the filter or change the [Jam LED palette](docs/jam-j24.en.md). The [progress log](docs/jam-campagne.en.md) tracks tests and outstanding hardware checks. Use [Fixed Sample](docs/jam-j26.en.md) to swap the snare while keeping the claps. [LFO TRG](docs/jam-j27.en.md) restarts the kick filter without shifting the bass.

**Slicer controls.** On Play and Play+, [shuffle slices across existing hits](docs/jam-j25.en.md), [audition slices before Play](docs/jam-j31.en.md) with a sample fully in RAM, or [undo a cut edit](docs/jam-j32.en.md). [Skip identical Beat results](docs/jam-j33.en.md) on Play+ or with a resident mono sample on Play. For a longer stereo loop on Play+, see [BeatRAM](docs/jam-j34.en.md#two-seconds-of-stereo-on-play).

| Instrument | Official input | C25 output built locally | Scope |
|---|---|---|---|
| Play+ | 1.3.0 | `PlayPlus_FreePlay.ppf` | Experimental first hardware test |
| Play RT or K66 | 1.6.0 | `PolyendPlay_FreePlay.ppf` | Emulation only |

The public release ships source and screenshots. Supply your own official firmware locally. The legacy 1.0.2 installer cannot build Jam. [J19](docs/jam-j19.en.md) and [C22](docs/jam-campagne.en.md#c22) remain available for earlier results.

## Start a jam

[Live controls and eight rehearsals](docs/jam-ergonomie-live.en.md) · [All 62 roadmap items](docs/jam-roadmap.en.md#priorities-by-lot)

[C25 checks and limits](docs/jam-campagne.en.md#c25) · [All 14 Jam Randomize modes](https://malakof.github.io/freeplay/#bank-7)

**Change two hits together.** Select slice 8 on a Slice track. Hold a step that plays slice 3 and a step that plays the whole sample. Open Start / End and turn the encoder one click right. You get slices 4 and 8. Release both, return Home and press Shift + Back once to undo both edits. [Try the two Slicer checks](docs/beat-slicer.md#edit-held-steps).

<a href="screens/jam/c24-held.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@309f8cf0e95fa5f5495171e5346a3215bfad9a92/screens/jam/c24-held.png" width="50%" alt="Play+ · Slice assignment for one held step" title="The TRIG indicator marks an individual step. Moving the encoder assigns a different slice while the other hits and the cuts stay in place."></a><a href="screens/jam/c25-mixed.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@dc8ea48c0e5703e5aed13e9261234b723c7b7411/screens/jam/c25-mixed.png" width="50%" alt="Play+ · Two held hits assigned to slices 4 and 8" title="With slice 8 selected, hold the hit on slice 3 and a whole hit. One encoder click moves step 1 to slice 4 and assigns slice 8 to step 5. Release both, return Home and undo once to restore the pair."></a>

**Try a live transition.** Place one kick on step 1 of a 16-step track. Enable **Menu → Jam → Pulse Tools**, return to the grid and select the track with its rightmost pad. Hold **Shift** and turn **Track Length** three clicks right. You should see hits on steps 1, 5, 9 and 13. Turn **Filter** one click right to move them to 2, 6, 10 and 14. Turn **Move** left to return to the original pattern.

<p>
<a href="screens/jam/nei.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/nei.png" width="33%" align="top" alt="Last decision on the previous row" title="NEI lets step 1 on MIDI 2 play if the last step evaluated on MIDI 1 passed its condition. Offset the reply to hear the exchange clearly."></a><a
 href="screens/jam/line.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/jam/line.png" width="33%" align="top" alt="Velocity and pitch cycles" title="On MIDI 1, Push 3 varies the accents and Rise 5 shapes the pitch. With Advance set to Grid, rests count towards both cycles."></a><a
 href="screens/jam/pulses.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/pulses.png" width="33%" align="top" alt="Four hits in preview" title="Pulses 4 previews four hits on MIDI 1, routed to Jack channel 1. Select the whole track and use Shift + Track Length to adjust the hit count."></a>
</p>

**Try a four-pass bass line.** Open **Menu → Jam**, select a MIDI row in **Cycles** and set the four passes to Short Soft, Long Loud, Loud and Base. For a subtler variation, try Base, Short, Base and Long Loud. To keep an arpeggio going while you turn knobs, enable **ARP Latch** and use the isometric keyboard. On Play+, the [patch LFO guide](docs/jam-j11.en.md) shows how to modulate a synth filter.

<p>
<a href="screens/jam/latch-menu.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/jam/latch-menu.png" width="33%" align="top" alt="ARP Latch enabled" title="With ARP Latch on and the arpeggiator running, an isometric keyboard chord keeps playing after you lift your hands. Press View to release it."></a><a
 href="screens/jam/cycles.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/jam/cycles.png" width="33%" align="top" alt="Four cycles on the virtual Play+" title="Cycle 1 is Short Soft, Cycle 2 is Long Loud and Cycle 3 is Loud. Cycle 4 returns to Base. Choose All MIDI to apply this sequence to every MIDI track."></a><a
 href="screens/jam/voicing.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/voicing.png" width="33%" align="top" alt="Inv Up Strum on MIDI step 1" title="On the first step of MIDI 1, Inv Up Strum raises the lowest note by an octave, then plays the resulting chord from low to high."></a>
</p>

To try the MIDI effects, put four notes on consecutive steps and select the track with its rightmost pad. Start playback and press **Perform**. Hold a **Delay** pad for echoes, a **Reverb** pad to sweep an external synth’s CC or a **Loop** pad to repeat the last beat. Release the pad to finish.

<p>
<a href="screens/jam/scale-walk.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/scale-walk.png" width="33%" align="top" alt="Scale Walk in Randomize" title="On MIDI 1, Scale Walk starts from the first selected note. Raise Randomize to let the line move in small intervals through the track’s scale."></a><a
 href="screens/jam/step-strum.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/step-strum.png" width="33%" align="top" alt="Strum on MIDI step 1" title="Strum staggers the chord tones on step 1 of MIDI 1. Hold that step and Shift, then turn Chord to compare articulations."></a><a
 href="screens/jam/perform-reverse.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/perform-reverse.png" width="33%" align="top" alt="Reverse loop on MIDI track 1" title="Reverse 1/4 plays the last beat of MIDI 1 backwards. Move between the two Loop pads on the top row to compare both directions."></a>
</p>

**Try three more gestures.** For [Scale Walk](docs/jam-j5.en.md), turn **Randomize → Type** past **Scatter Steps**. Then use [Thin Out](docs/jam-j3.en.md) to leave more space in the line. For [Strum](docs/jam-j9.en.md), hold a MIDI step, press **Shift** and turn **Chord**. To [reverse the last beat](docs/jam-j10.en.md), hold the top right **Loop** pad in Perform.

To develop the pattern, try [neighbour conditions](docs/jam-j16.en.md) or [Groove and Phrase](docs/jam-j17.en.md).

**J19 test coverage.** Play+ 1.3.0 and both Play 1.6.0 profiles have been tested. A saved Strum step reopens on a virtual SD card. All 33 Play+ factory packs loaded in the emulator after moving one loose WAV into its Kick folder. See the [pack check](docs/jam-tests.en.md#play-factory-packs) before trying your library. Installation, SD reload and sustained MIDI traffic still need testing on hardware.

## Jam guides

[Test log](docs/jam-campagne.en.md) · [Integration notes](docs/jam-integration.en.md) · [Live control studies](docs/jam-ergonomie-live.en.md)

| Stage | Guide |
|---|---|
| C23 · Rhythm | [Mutate and Groove XY](docs/jam-j63.en.md) · [Chain](docs/jam-j56.en.md) · [Weighted switches](docs/jam-j70.en.md) · [Energy](docs/jam-j67.en.md) |
| C23 · Pitch | [Déjà Vu and XY](docs/jam-j59.en.md) · [Two-track replies](docs/jam-j66.en.md) · [LFO4 Shape](docs/jam-j77.en.md) |
| C23 · Sound | [Short loops](docs/jam-j36.en.md#j37--resident-sample-boundaries) · [TRG Half](docs/jam-j45.en.md#j54--half-depth-on-one-step) · [Wander Home](docs/jam-j45.en.md#j68--wander-and-home) |
| C23 · MIDI | [Key Reply](docs/jam-j73.en.md) · [Accent Reply](docs/jam-j76.en.md) · [Send CC](docs/jam-j38.en.md) · [USB Grid](docs/jam-j49.en.md) |
| C23 · Play+ | [BeatRAM](docs/jam-j34.en.md#two-seconds-of-stereo-on-play) · [Patch comparison and filter locks](docs/jam-j78.en.md) |
| Trials | [Cycles by degree](docs/jam-j52.en.md) · [Pin a slice](docs/jam-j65.en.md) · [Compare Vary A and B](docs/jam-j79.en.md) |
| B2R | [Length and Vary control checks](docs/jam-gestures.en.md) |
| B2R | [Repeat and filter locks](docs/jam-b2r.en.md) |
| B2L | [P-Lock and Chance](docs/jam-b2l.en.md) |
| B02 | [Vary one track](docs/jam-b02.en.md) |
| B01 | [Auto Fill every fourth pass](docs/jam-b01.en.md) |
| A01 | [Jam controls, note releases and project recovery](docs/jam-a01.en.md) |
| J44a | [Older projects and Settings unsaved](docs/jam-j44.en.md) |
| J42 | [Echo after Stop, Step ARP overlap and Slicer messages](docs/jam-j42.en.md) |
| J33 | [Compare Beat layouts on Play+](docs/jam-j33.en.md) |
| J34 | [Check which loops fit at 170 BPM](docs/jam-j34.en.md) |
| J35 | [Beat on Play RT and K66](docs/jam-j35b.en.md) · [Detector comparison](docs/jam-j35.en.md) |
| J40 | [Check how many attacks fit in Loop](docs/jam-j40.en.md) |
| J59 and J74 | [Compare two Phrase tracks with different attack counts](docs/jam-j59.en.md) |
| J63 and J75 | [Move five hits while protecting key steps](docs/jam-j63.en.md) |
| J64 | [Compare independent draws with familiar pitch changes](docs/jam-j64.en.md) |
| J32 | [Undo the last cut edit](docs/jam-j32.en.md) |
| J31 | [Audition a slice before Play](docs/jam-j31.en.md) |
| J25 | [Shuffle assigned slices](docs/jam-j25.en.md) |
| J26 | [Fixed Sample](docs/jam-j26.en.md) |
| J27 | [LFO retrigger per track](docs/jam-j27.en.md) |
| J24 | [Jam LED palettes](docs/jam-j24.en.md) |
| J23 | [Unipolar LFO and signed routes](docs/jam-j23.en.md) |
| Audio CPU | [Peak, overruns and lost echoes](docs/jam-audio-cpu.en.md) |
| J22 | [Pulses Follow and Repeat confirmation](docs/jam-j22.en.md) |
| J21 | [Hits Mirror during Fill](docs/jam-j21.en.md) |
| J20 | [Pulses On Fill](docs/jam-j20.en.md) |
| J19 | [Stop, CPU, space and stress tests](docs/jam-j19.en.md) |
| J18 | [Long MIDI tests and limits](docs/jam-qualification.en.md) |
| Flash | [Space by board](docs/jam-size.en.md) |
| CPU | [Performance and options](docs/jam-performance.en.md) |
| Beat | [Automatic slicing on Play+](docs/beat-slicer.md) |
| Play+ | [Remaining envyu features and their value](docs/jam-j18-envyu.en.md) |
| Play+ | [C25 test image and recovery](docs/jam-c25-install.en.md) |
| J18 | [Live Pulses and Rotate](docs/jam-j18.en.md) |
| J17 | [Groove and Phrase](docs/jam-j17.en.md) |
| J16 | [Neighbour conditions and Fill](docs/jam-j16.en.md) |
| J15 | [Chord inversions and Strum](docs/jam-j15.en.md) |
| J14 | [Four cycles per track](docs/jam-j14.en.md) |
| J13 | [ARP Latch](docs/jam-j13.en.md) |
| J12 | [Loop Gate and Loop Velocity](docs/jam-j12.en.md) |
| J11 | [Jam options, audio load and synth LFOs](docs/jam-j11.en.md) |
| J10 | [MIDI Loop and reverse](docs/jam-j10.en.md) |
| J9 | [Strum and per-step arpeggios](docs/jam-j9.en.md) |
| J8 | [CC Motion on Reverb pads](docs/jam-j8.en.md) |
| J7 | [Momentary MIDI echo](docs/jam-j7.en.md) |
| J6 | [Perform track selection and mute lights](docs/jam-j6.en.md) |
| J5 | [Beat Accent, Loose Timing and Scale Walk](docs/jam-j5.en.md) |
| J4 | [Swap Steps, Scatter Steps and In Scale+](docs/jam-j4.en.md) |
| J3 | [Echo and Thin Out](docs/jam-j3.en.md) |
| J2 | [Scale, note length and arpeggios](docs/jam-j2.en.md) |
| J1 | [Call & Response and MIDI fixes](docs/jam-j1.en.md) |
| MIDI | [Original ranking and trade-offs](docs/jam-playplus.en.md) |

## Play and Play+ · J4 generative variations

[Guide and tests](docs/jam-j4.en.md)

On a 16-step track, enter a note on every odd step. Tap the rightmost pad to reselect the track, including its rests. In **Randomize**, choose **Type** and turn past **Thin Out**. Return to the top row and raise the amount while the pattern plays.

<p>
<a href="screens/jam/swap-steps.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/swap-steps.png" width="33%" align="top" alt="Swap Steps on MIDI 1" title="Swap Steps is still at 0% on MIDI 1. Select at least two active steps and raise the amount to swap their notes and settings."></a><a
 href="screens/jam/scatter-steps.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/scatter-steps.png" width="33%" align="top" alt="Scatter Steps on MIDI 1" title="Scatter Steps is selected on MIDI 1. Include empty steps in the selection to give the hits somewhere new to land in the pattern."></a><a
 href="screens/jam/in-scale-plus.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/in-scale-plus.png" width="33%" align="top" alt="In Scale+ on sample track 1" title="In Scale+ is selected on the first sample track. Turn the amount past 50% to give the draw a chance of including notes outside the scale."></a>
</p>

**Swap Steps** trades notes while keeping the rhythm. At 100% in this example, **Scatter Steps** moves the notes to the eight even steps. Above 50%, **In Scale+** can take some notes outside the scale if Scale Filter is off.

Turn back to **0%** to discard the preview. Press the physical **Save** key to apply it. To undo, press **Back**, then **Shift + Back**.

## Play and Play+ · J3 Echo and Thin Out

[Guide and tests](docs/jam-j3.en.md)

On a MIDI track, open **Repeat**, hold **Shift** and press the lower left screen key. Turn **Echo** on. From ON, turn the encoder five steps to the preset name. Click, turn to browse, then click to load or press **Back** to cancel. **Oct PingPong** alternates between the octave above and the original note. **Swell** makes each repeat louder.

For a sparser groove, reselect the track and choose **Thin Out** in **Randomize** on a sample or MIDI track. The pads dim as you turn the knob. Below 75%, the first step of every group of four is protected. Press **Save** to keep the result or turn the amount back to zero to restore the full phrase.

<p>
<a href="screens/jam/oct-pingpong.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/oct-pingpong.png" width="33%" align="top" alt="Four alternating octave echoes" title="With Pitch set to Oct PP, the four echoes alternate between the octave above and the original note. A 20% fade softens each repeat."></a><a
 href="screens/jam/swell.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/swell.png" width="33%" align="top" alt="Four repeats with rising velocity" title="Swell keeps the pitch steady and increases the velocity of four echoes spaced 2/16 apart. Play the first note softly to hear the rise."></a><a
 href="screens/jam/thin-preview.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/thin-preview.png" width="33%" align="top" alt="Thin Out preview at 50 percent" title="At 50%, Thin Out protects steps 1, 5, 9 and 13. Listen for gaps between those beats, then turn the amount back to zero to bring the hits back."></a>
</p>

## Play and Play+ · J2 generative jam

[Guide and tests](docs/jam-j2.en.md) · [Call & Response and MIDI fixes](docs/jam-j1.en.md) · [Original feature shortlist](docs/jam-playplus.en.md)

Reselect the track after entering your notes. In **Randomize**, use **In Scale** to vary the melody within each track’s scale, **Note Length** to change how long MIDI notes play, or **Call & Response** to give the phrase a new ending. Listen as you turn the knob, then press **Save** to keep the result. To undo, leave the page with **Back** and press **Shift + Back**.

<p>
<a href="screens/jam/in-scale.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/in-scale.png" width="33%" align="top" alt="In Scale on MIDI 1" title="In Scale is at 0% on MIDI 1. The amount sets the chance of replacing each note with a pitch in the scale within an octave of the original."></a><a
 href="screens/jam/note-length.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/note-length.png" width="33%" align="top" alt="Note Length on MIDI 1" title="Note Length is selected in Randomize on MIDI 1. Raise the amount to vary note durations while keeping the pitches and grid positions intact."></a><a
 href="screens/jam/response.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/response.png" width="33%" align="top" alt="Call and Response on MIDI 1" title="Call &amp; Response is selected at 0% on MIDI 1. Select eight notes and raise Randomize to make the second half answer the first."></a>
</p>

On a MIDI track, open **Repeat**, hold **Shift** and press the top left key. Try the three new **ARP** orders with a held chord. Choose **1/2** to play one note every two beats.

<p>
<a href="screens/jam/half-note.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/half-note.png" width="33%" align="top" alt="Play a chord from the outside in at half-note speed" title="The arpeggiator on channel 1 is running in Converge mode. At a rate of 1/2, a new note starts every two beats and Gate controls its length."></a><a
 href="screens/jam/diverge.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/diverge.png" width="33%" align="top" alt="Work from the centre out" title="Diverge starts with the middle pair of a four-note chord and works out to the lowest and highest notes. The display shows the order at 1/16."></a><a
 href="screens/jam/pinky.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/pinky.png" width="33%" align="top" alt="Return to the highest note on every other step" title="In Pinky mode, the arpeggiator returns to the highest note between the other chord tones. Look for the upper marks on every other step."></a>
</p>

**Converge** plays from the outside in, **Diverge** from the inside out. **Pinky** returns to the highest note every other step.

Save a separate project copy before switching versions. [Read the compatibility notes](docs/jam-j2.en.md#going-back-to-older-firmware).

## Play+ · Beat Slicer

[Controls and virtual tests](docs/beat-slicer.md) · [MIDI feature priorities](docs/jam-playplus.en.md)

Beat detects up to 32 slices in short resident samples. Use mono on [original Play](docs/jam-j35b.en.md). Play+ also handles stereo and supports [BeatRAM imports](docs/jam-j34.en.md#two-seconds-of-stereo-on-play) for longer loops. Open the Slice engine and tap **SLICES** again to detect attacks. Adjust sensitivity and audition the slices on the pads. **CANCEL** discards the preview. **APPLY** replaces the cuts and opens **CUT**. Use **Shift + Back** inside Slicer to restore the previous cuts. **PLACE** writes the steps separately.

<p>
<a href="screens/beat/attacks.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/beat/attacks.png" alt="Beat preview on a virtual Play+ with eight detected slices" title="At sensitivity 8 of 16, Beat suggests eight slices. Check the white markers against the attacks before choosing Apply or Cancel."></a>
</p>

<p>
<a href="screens/beat/slices.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/beat/slices.png" width="50%" align="top" alt="Tap SLICES for Beat" title="On Play+, Attacks is divided into 16 equal slices. Tap Slices again to let Beat suggest cuts at the start of each hit."></a><a
 href="screens/beat/applied.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/beat/applied.png" width="50%" align="top" alt="CUT selected after APPLY" title="After Apply, slice 4 is selected and Cut reads 457 ms. Fine-tune that boundary before using Place to write the slices to steps."></a>
</p>

<p>
<a href="screens/beat/low.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/beat/low.png" width="50%" align="top" alt="No hits, Cancel only" title="Beat shows No hits at the lowest sensitivity. Turn the encoder to raise the sensitivity and pick up quieter attacks in the loop."></a><a
 href="screens/beat/stream.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/beat/stream.png" width="50%" align="top" alt="Sample too long for Beat" title="Sample too long for Beat means this sound exceeds the analysis limit. Try a shorter loop that fits entirely in sample memory."></a>
</p>

## Upstream FreePlay guide

The following control reference is adapted from [the upstream guide](https://github.com/sloppyjoo/freeplay/blob/217be18/README.md). See the [Jam guides](#jam-guides) for the public beta and features in development. [View the virtual screenshots](docs/screenshots.md).

<p>
<a href="screens/home.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/home.png" alt="Redrawn Home Screen, track 1 selected, track 1 contains a sliced drum break. sequence playing at 120 bpm" title="Track 1 is playing slice 5 of 8 in break120 at 120 BPM. Follow the yellow line across the waveform to see where the current hit falls."></a>
</p>

## What's in it

**Slicing**
- [Slicer](#slicer): cut a sample into 2 to 64 slices, place every cut by hand, then lay them out on the pattern
- [Sample Start / End editor](#sample-start--end-editor) with a real waveform
- [Moving playhead](#moving-playhead): see where the sample is as it plays

**Modulation**
- [LFOs and Matrix](#lfos-and-matrix): four LFOs, with separate amounts for every track and parameter, and a mod matrix on the pads

**Sequencing**
- [Parameter locks and lock trigs](#parameter-locks-and-lock-trigs): change the sound mid-note without a new trig
- [Three chance pairs per trig](#three-chance-pairs-per-trig)
- [New Fill and Randomize types](#new-fill-and-randomize-types)
- [Scale per track](#scale-per-track)
- [Isometric keyboard](#isometric-keyboard) across the whole grid

**Sound**
- [Better knob pages](#better-knob-pages): VU meter, keyboard, filter curve, envelope, effect pictures
- [A new filter](#a-new-filter): low-pass, high-pass, band-pass and bipolar, 12 or 24 dB
- [Overdrive types and Bit Depth](#overdrive-types-and-bit-depth)
- [Reverb and Delay editors](#reverb-and-delay-editors)
- [Sustain and Release](#sustain-and-release) on samples

**Samples and files**
- [Long samples](#long-samples) stream from the SD card
- [File browser and Sample Pool](#file-browser-and-sample-pool): favourites, waveforms, folder colours

**MIDI, USB and synths**
- [Arp and Echo](#arp-and-echo) for MIDI tracks
- [USB audio](#usb-audio): meters, computer audio in, recording straight to a sample
- [MIDI knob pages and CC presets](#midi-knob-pages-and-cc-presets): save your own, or load one of 43 synths
- [Play+ synths](#play-synths): a nicer patch editor, a patch per trig

**And the rest**
- [Colours](#colours) for tracks, sample folders and patterns
- [Screensavers](#screensavers)
- [Smaller things](#smaller-things): tap tempo, faster encoder, mixer, screen brightness, deleting projects and more
- [Faster screen and pads](#faster-screen-and-pads): screen updates take about half the work, pads light up sooner

## The controls this guide talks about

FreePlay follows the same controls throughout

- **The two keys left of the screen.** The two tiles at the screen’s left edge name what each key does. Hold Shift to see the page’s extra values: Shift + a key picks one, and it stays picked when you let go of Shift. Turn the encoder to change it. A tap of the key again (or Back) returns to the main two.
- **The encoder**, the big knob next to the screen. Shift + encoder zooms the waveform views and moves values in bigger steps everywhere else.
- **The select pads**, the rightmost pad on each row of the grid. On FreePlay's screens, pressing one picks that row's track. The track you've picked blinks blue.
- **Back**, the left soft key under the screen. It always takes you out of where you are.

## How to install

Read the [Play+ Test 1 procedure](docs/jam-c25-install.en.md) first. Use the [C25 source and kit instructions](docs/DEVELOPING.md#play-first-hardware-test) with your own official Play+ 1.3.0 file. Verify both SHA-256 values, back up the entire card and prepare separate test and recovery cards. Never extract the kit onto a card. After a successful update and version check, power down and remove the test PPF from the card on a computer before playing. A failed update can cause data loss or leave the unit unusable. The original Play is outside this hardware trial.

## Going back to the official firmware

Prepare a separate recovery card with the official file as the only image in `/Firmware`. On Play+, Reset can select a file at random. If the menus work, use **Settings → Firmware → Update Firmware** with the correct official file. Otherwise follow your model's emergency procedure. Recovery is unverified with C25 and does not undo project edits.

## Slicer

Every sample track runs one of two engines: One Shot (the stock way) or Slice. On the Start/End page, Shift + top key picks one (more to come). On a Slice track, that page is the Slicer.

<p>
<a href="screens/slicer_main.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/slicer_main.png" alt="The slicer" title="The Slicer divides break120 into 16 slices. The first cut is at 125 ms. The orange steps play slices 1 to 8. On Play+, tap SLICES to preview Beat."></a>
</p>

- **SLICES** (top key): the encoder sets 2 to 64 even slices.
- **CUT** (bottom key): the encoder moves the selected cut. It snaps to a quiet point, so there's no click. Click splits the slice in two, Shift + click removes the cut.
- Tap a pad to select and audition a resident slice before playback.
- Shift + encoder zooms in.

**Change one step.** On a Slice track hold a trig before opening **Start / End**. Turn the encoder to step through slices or tap a slice pad to assign it. Latched steps count too. From Home, a first turn of Sample Start on a held whole hit assigns the selected slice immediately. Release the steps before splitting, merging or opening PLACE. Return Home and press **Shift + Back** to undo a step change. Inside Slicer, that shortcut restores cuts.

**Place a pattern.** Press **Shift + bottom key** for **PLACE**. Turn the encoder to choose how the slices land:

| | |
|---|---|
| **On my trigs** | Each of your trigs gets the next slice, in order. |
| **Like the sample** | Each slice lands where it falls in the sample, spread over the track. |
| **One per step** | Slice 1 on step 1, slice 2 on step 2, and so on. |

The numbered squares and the pads show the result first. Click to write it (one undo brings the old trigs back), or Back to leave it.

After that, moving a cut only changes the trigs that play its slices. Back on One Shot, the trigs play the whole sample, and the cuts wait for you. They're saved with your project.

## Sample Start / End editor

A full waveform view. The encoder moves a cursor, the top key sets the start and the bottom key the end. Shift + encoder zooms in, up to 128 times.

<p>
<a href="screens/startend.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/startend.png" alt="The Start / End editor" title="The white markers span the full sample from 0 ms to 2 s. Move Start closer to the hit you want, then adjust End to isolate its tail."></a>
</p>

It shows the trigs you're holding, or else the home track. If the end is before the start, the page says REV.

## Moving playhead

An amber line shows where the sample is as it plays, on the home screen, in the Start / End editor and the Slicer. The Attack / Decay page shows it on the envelope too.

<p>
<a href="screens/playhead.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/playhead.png" alt="The playhead" title="The yellow lines track playback of break120 in 1-Shot mode. Compare their positions with the attacks in the two-second sample as the pattern loops."></a>
</p>

## LFOs and Matrix

Open it from Menu → LFO, or from the LFO key on the home screen.

**Each LFO has its own amount for every parameter on every track.** So LFO 1 can sweep the filter on track 1 and move the pan on track 3 at the same time, and LFO 2 can work on the same filter if you want. If several are on the same thing, they add together.

### Setting up an LFO: Menu → LFO

<p>
<a href="screens/lfo.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/lfo.png" alt="The LFO screen" title="LFO 1 runs at 1.60 Hz with SYNC set to Free. Choose BPM for musical divisions. The sixth box shows bipolar modulation (POL Bi)."></a>
</p>

There are four LFOs. The top key steps through them (Shift + top key goes back), each in its own colour.

Turn the encoder to move between the settings, click to take one, turn to change it, and click again to let go.

| Setting | What it does |
|---|---|
| **Rate** | How fast it moves, from 0.05 to about 47 Hz. With **SYNC** set to **BPM**, choose a length from 8 bars to 1/32. |
| **Shape** | Sine, Triangle, Ramp Up, Ramp Down, Square, Random or Drift (a smoother random). |
| **Depth** | Scales every route from this LFO. Each route keeps its own amount and direction. |
| **Sync** | **Free** runs at its own speed. **BPM** follows the project tempo. |
| **RETRG** | **Off** lets the cycle run. **Play** restarts it when playback starts. Select RETRG and hold Shift while clicking the encoder to toggle [retriggering on each hit](docs/jam-j27.en.md) for the selected tracks. |
| **POL** · [J23](docs/jam-j23.en.md) | Bi moves on both sides of the base. Uni moves in the direction set by each route’s sign. |

### Mapping it: pick a track, then turn knobs

Hold MAP and touch a knob, then turn it to set the amount. Tap MAP to open the Matrix.

<p>
<a href="screens/lfo_map.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/lfo_map.png" alt="Mapping the Filter knob" title="The message at the bottom of the screen confirms that LFO 1 is mapped to the filter on track 1. Hold Map and turn Filter to adjust the amount, shown here at 70."></a>
</p>

That's it. Press Play and listen. Hold Shift as well to reach the knob's second parameter, like Resonance on the Filter knob. To remove a mapping, hold Map, touch the knob and let go.

### Seeing it all: Menu → Matrix

<p>
<a href="screens/matrix.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/matrix.png" alt="The Matrix" title="Orange lines link LFO 1 to Micro (+10) and Filter (+70). Select a cell with the encoder to change its value or hold Shift and click to clear it."></a>
</p>

Open it from Menu → Matrix, or from the LFO page. It turns all the pads into a patch bay.

| | | | | |
|---|---|---|---|---|
| Microtune | Note | Sample End | Reverb | Delay |
| Pan | Volume | Sample Start | Overdrive | Bit Depth |
| Resonance | Filter | Attack | Decay | LFO Rate |

On the pads, the four LFOs are the 2 x 2 blocks on the left, and the blocks on the right are the destinations, laid out like the table. Hold an LFO's block and press a destination to patch or unpatch it. Then set the amount with the knobs, or with the grid's last column, next to the select pads: it's a fader for the route you just patched, from +50 at the top to −50 at the bottom. The last block holds the LFOs' rates, one corner each, so one LFO can speed up or slow down another. Tap an LFO's block to see it on the screen.

Prefer the encoder? Turn it to move between squares, click to take one, turn to change it, and click again to confirm. Shift + click clears a square. The top key switches between LFOs, and the select pads switch tracks.

The boxes at the top right show the tracks: a lit box means this LFO is moving that track, and a white frame marks the track you're editing. To edit several tracks at once, hold one select pad and tap the others. Shift + select pad picks all of them.

### Seeing the LFO work

Every page shows its parameters moving in real time. Turning a knob yourself shifts the LFO’s movement with it.

<p>
<a href="screens/lfo_filter.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/lfo_filter.png" alt="The filter page following an LFO" title="During playback, the yellow LFO1 badge appears on Cutoff and the white dot sits near 1 kHz. Watch the curve move as the filter sweeps."></a>
</p>

**Good to know:**
- LFOs work on sample tracks only for now.
- Filter, Volume, Pan and the other sound parameters move continuously. Sample Start, Sample End, Attack and Decay change at the start of each note.
- Your LFO settings are saved with your project, and *Save Project As* takes them along to the new copy.

## Parameter locks and lock trigs

Hold a trig and turn a knob: only that step changes, on every page, FreePlay's included. Hold an empty step and turn a knob for a new trig with that value, as on the official firmware.

A **lock trig** changes the sound without a new note. Hold a step and click the encoder: its pad lights dimmer. Click again to make it a normal trig. So a long sample can start on step 1, and a lock trig on step 9 can close the filter halfway through it.

On a MIDI track, a lock trig sends just its locked CCs; on a Play+ synth track, it moves the sounding synth's macros. Lock trigs survive copy and paste, variations, undo and saving.

## Three chance pairs per trig

The official firmware gives each trig one chance and one action. FreePlay gives it three pairs that work on their own, so things can get really wild. A trig only plays when all of its conditions pass.

On the Chance page, hold Shift and press PAIR, then pick pair 1, 2 or 3 (pair 1 is the official one) with the encoder or the Chance knob. They then edit that pair on the trigs you're holding, or else on the whole track. The page's last row, TRIG, switches a trig between Lock and Normal.

## New Fill and Randomize types

**Write notes with Fill.** Press Fill on the grid and turn TYPE past Random+ for four melodic types. Press Fill again to fill the steps you've selected, or every step of the selected tracks. **Shift + Fill deletes steps.** Shift + Back undoes that deletion. Select the track again if the selection is empty after Undo.

For a [temporary Fill](docs/jam-j63.en.md#try-a-temporary-fill), release all pads on the grid, hold Shift and touch Chance without turning it. Release Chance to end the variation. [Auto Fill](docs/jam-b01.en.md) can trigger a variation on a scheduled pass.

| Type | What it does |
|---|---|
| **Scale Run** | Up, down or up-and-down the scale |
| **Harmonize** | Triads or sevenths on your notes |
| **Bassline** | One of eight bass patterns |
| **Melodic Walk** | A wandering melody, as busy as you set it |

**Randomize:** turn the Type knob past the official types for nine more: Melodic Walk, Octave Jump, Mirror, Humanize, Accent, Ratchet, Chance Dice, Action Dice and Start Scatter.

Both undo as usual.

## Scale per track

Each track can follow the project's scale or have its own. On the Note page, hold Shift, press ROOT or SCALE and turn the encoder. The first choice, Project, follows the project.

Picking a scale turns on the Scale Filter: notes play in the track's scale, and the Note knob, the Chord page and the keyboards follow it when you enter notes.

## Isometric keyboard

Deluge-style, a short press of View away: View steps through the plain grid, the official small keyboard and the isometric keyboard across the whole grid. A long press still opens the piano roll.

It's always in key: the bottom-left pad is the lowest note, each pad to the right is the next scale note, and each row up is three scale notes higher. The root lights in the track's colour. On the home screen, the encoder shifts it by a scale note, Shift + encoder by an octave. With a knob's page open, the encoder changes that page. The side columns keep their usual jobs.

## Better knob pages

Visual feedback wherever possible: VU meters and limiter, filter curve, ADSR, reverb and delay visualization.

- **Master / Limiter:** a live VU meter, with a history that turns red where the limiter is working
- **Note / Microtune:** a keyboard with your note lit
- **Volume / Pan:** level and pan meters
- **Filter / Resonance:** the filter's response curve
- **Attack / Decay:** the envelope
- **Overdrive / Bit Depth:** each overdrive type’s real curve, and the crushed wave
- **Reverb / Delay:** the tail and the echoes, with the preset's name

Pages without a picture of their own, like Chance, Randomize, Play Mode and Repeat, get one too. When the trigs you're looking at have different values, the page shows the range.

Turn a knob while a sample plays and you hear the change right away, not just on the next trig.

<p>
<a href="screens/page_master.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/page_master.png" alt="The Master page" title="Master volume is at 0 dB and the peak reads −13 dB. Watch both channels and the Cut reading to see when the Squishy limiter kicks in."></a>
</p>

<p>
<a href="screens/page_note.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/page_note.png" alt="The Note page" title="The orange key marks C4 in the chromatic scale. Use Micro to fine-tune the sample in cents around that note, starting from zero."></a>
</p>

<p>
<a href="screens/page_volume.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/page_volume.png" alt="The Volume and Pan page" title="The orange bar reaches 0 dB and the pan control is centred. Move Pan towards L or R to make space for the other tracks in the mix."></a>
</p>

<p>
<a href="screens/page_filter.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/page_filter.png" alt="The filter response curve" title="The white dot marks the filter cutoff above 10 kHz. Try switching the slope from 12 to 24 dB with Shift + Slope to roll off more of the top end."></a>
</p>

<p>
<a href="screens/page_envelope.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/page_envelope.png" alt="The Attack / Decay envelope" title="Attack and Decay are both at zero on break120. Raise Attack gradually and listen for a softer leading edge on each hit."></a>
</p>

## A new filter

The sample filter runs on a new SVF engine: smooth sweeps, no clicks. On the Filter page, Shift + TYPE picks Low-Pass, High-Pass, Band-Pass, Bipolar (the official filter's way: one side low-pass, the other high-pass) or Off. Shift + SLOPE picks 12 or 24 dB. Each track keeps its own.

## Overdrive types and Bit Depth

On the Overdrive / Bit Depth page, Shift + TYPE gives each track its own drive: Drive+ (the official one), Drive, Sat, Soft or Hard. Bit Depth now lowers the sample rate, shown in Hz, and Shift + BITS crushes the bits on top.

## Reverb and Delay editors

On the Reverb / Delay page, Shift + top key opens the reverb editor (preset, size, diffusion, damping, pre-delay) and Shift + bottom key the delay (preset, time, feedback, ping-pong, lo-fi, tone). The encoder picks a row, the knob turns it, and you hear it straight away. Change a preset and it becomes your own, marked User.

The official reverb clicked when it was fed something loud. FreePlay's doesn't.

## Sustain and Release

On the Attack / Decay page, hold Shift and pick SUSTAIN or RELEASE with the left keys.

<p>
<a href="screens/envelope.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/envelope.png" alt="Sustain and Release" title="Sustain is off and Release is at 0% during playback. Hold Shift and pick Release with the left keys to fade out the end of the sample."></a>
</p>

- **Sustain** is the level the sound falls to after the Attack, over the time set by Decay. Off, the default, behaves exactly like the official firmware.
- **Release** fades out the last part of the sample.

These are set per track, for the track you touched last. Sample tracks have no "key released" moment, so Release always works from the end of the sample, and not from when a note stops. Sustain levels follow the same curve as the Volume knob, so 30% sounds like the Volume knob at 30%.

## Long samples

They stream straight from the SD card, so they don’t eat into your sample pool. Still experimental.

A sample over about 256 KB keeps only its first part in the pool, and the rest plays from the card. You load and use it like any other sample.

## File browser and Sample Pool

Favourites pinned to the top, and easier digging through subfolders.

In Load Files and the sample pack lists, the top key plays a file (or opens a folder), and the bottom key or Back goes up a folder. Shift + top key adds a file to the Favourites row at the top. Load Files opens where you loaded from last time.

*Samples → View Sample Pool* shows every folder and sample on one screen: waveforms, lengths, which tracks use each sample and how much memory each folder takes. *Load Sample Pack* counts WAV files in the pack’s subfolders and skips loose WAVs at its root, and *Delete Unused Samples* asks before it deletes anything.

## Arp and Echo

On a MIDI track's Repeat page (and synth tracks on the Play+), Shift + top key opens the arp and Shift + bottom key the echo. The encoder picks a row, a click changes it.

- **Arp:** plays the notes you hold (on the pads, or from trigs) Up, Down, Up-Down or Random, at 1/32 to 1/4, over 1 to 4 octaves, with its own gate length.
- **Echo:** 1 to 8 repeats, 1/16 to 16/16 apart, each one quieter and, if you like, transposed.

With both on, the arp is echoed. The settings belong to the MIDI channel and are saved with your project.

## USB audio

The original Play gets USB audio: set *Menu → USB Audio → USB Audio* to On, and from the next start-up your computer sees it as an audio interface (every track on its own channels on the RT Play, stereo on the K66 Play). The Play+ has it already.

On both, *Menu → USB Audio* has a meter for everything going in and out, and audio from your computer is mixed in, with its own level and its own reverb and delay send.

You can also record from USB straight to a sample: arm it, wait for a signal if you like, and press Stop. The take is saved in `Samples/USB Takes` and loaded into the pool.

## MIDI knob pages and CC presets

MIDI tracks get knob pages too: velocity, note length, program and chord with a picture each, and pitch bend on the Note knob. The CC knobs are named by what they're mapped to, like "CUTOFF · CC 74".

If you sequence an external synth, you've probably typed the same CC numbers into *MIDI → CC Mapping* more than once. Now you don't have to.

Go to *Menu → MIDI → CC Mapping*, pick a channel, and scroll to the bottom of the list:

- **Load Preset** lists your own presets, then 43 synths. Pick one and the channel's 8 CC numbers are filled in.
- **Save Preset** stores the channel's numbers in one of 8 slots, which every project can use.

<p>
<a href="screens/cc_presets.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@245478c5b5e882c7546e40a43f0747e0cf9a6b3a/screens/cc_presets.png" alt="CC presets" title="Korg minilogue xd is highlighted in Load Preset. Choose the model you have connected to assign its eight controller numbers to channel 1."></a>
</p>

Korg, Novation, Arturia, Moog, Sequential, Oberheim, Roland, Behringer, Elektron, Waldorf, ASM, Modal, Dreadbox, Access, UDO and Yamaha are included. The full list, with what every slot does on each synth, is in [`cfw/presets/cc_presets.csv`](cfw/presets/cc_presets.csv).

**Good to know:**
- The Play only has 8 CC slots per channel, so each preset is my pick of the 8 most useful controls, not the synth's whole CC list.
- The slots keep their stock names. On a synth with no reverb, the "Reverb Send" slot might hold LFO rate instead. Check the list above to see what's what.
- Your synth has to be set to receive CCs. It's usually a setting like `MIDI Rx CC` or `Param Rcv`.
- I checked a sample of these against the manufacturers' manuals, but I can't test 43 synths. If one's wrong, please tell me.

## Play+ synths

A nicer patch editor, a patch per trig, and randomizing.

On a synth track's home screen, **PATCH** (the bottom key) puts the patch on the 15 knobs, and the encoder turns the pages. The top key randomizes it, Shift + top key starts it from scratch, and Shift + Back undoes. On the VAP and WTFM engines, the bottom key then opens the synth's own mod matrix.

To give a trig its own patch, hold the trig, press the bottom key and turn the Sample knob: its second row is PATCH. *Synths → (synth) → Randomize* has Subtle, Medium and Wild, with undo.

## Colours

Give every track and sample folder its own colour. Hate colours? No judgement: the pads can look exactly like stock.

- *Settings → Track Colours*: a colour per track, live on the pads. STOCK POLYEND puts the official colours back.
- Folder colours: in *Samples → View Sample Pool*, press COLOR. Trigs light in their sample's folder colour, in every project.
- Pattern colours: hold a pattern pad and turn the encoder.

<p>
<a href="screens/colours.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/colours.png" alt="Choosing a folder colour" title="Spotty fog is red in the Sample Pool. Give each folder a colour so you can recognise the steps that use its samples on the pads."></a>
</p>

## Screensavers

They only kick in when nothing is playing and nobody is touching anything.

Pick Life, Cascade, Pipes or Off in *Settings → Screensaver*, and how long it waits in *Screensaver After* (1 to 30 minutes). Any key, pad or knob wakes it, and does nothing else.

## Smaller things

- **Tap tempo:** on the Tempo page, hold Shift and tap the top key in time.
- **Faster encoder:** hold Shift while turning. It moves 10 times as far on knob pages, a full octave at a time on Note, and 5 rows at a time in menus.
- **Faster Attack and Decay:** ten times faster per click than the official firmware.
- **Screen Brightness** and **Screen Dim**, in Settings.
- **Knob Touch: Turn Only**, in Settings, so touching a knob doesn't change the page until you turn it.
- **File → Delete Project**, so you don't need a computer to tidy up.
- **Mixer:** select two to eight tracks and open the Volume page. Each track gets a fader and a meter.
- **Pattern overview:** the Pattern key shows every pattern, the one playing and the one queued next.
- **Perform:** the effect you're holding shows its own card.
- **Export:** File → Export tells you how many files you'll get and how big they are.

## Faster screen and pads

The figures below come from the upstream guide. They do not measure C25 audio headroom.

- **Screen updates take about half the work.** The official firmware sends every byte to the display through a general-purpose driver. FreePlay sends the same bytes with much less work in between, so the screen keeps up better while you turn knobs during playback, and more of the processor is left for sound. The picture is exactly the same.
- **Knobs and pads are read more often.** Two checks the official firmware repeats thousands of times a second now skip empty data, so the device gets round to your knobs and pads about 70 % more often than the official firmware (Play+ and RT Play; partly on the K66).
- **Pads light up sooner.** The official firmware looks for changed pad lights only every 20 milliseconds. FreePlay looks every 2 milliseconds, so a pad lights about 10 times sooner after you press it.
- **Settings → Controls** is new. Set it to **Stock** and FreePlay goes back to the official firmware's way of doing the things it reworks. Today that's the faster screen, and later versions will put their reworked controls behind the same switch. It's there in case you ever suspect something.

## Known limits

- The four global LFOs, Sustain and Release target sample tracks. Play+ also has [synth modulation inside patches](docs/jam-j11.en.md).
- [Pad audition](docs/jam-j31.en.md) before playback requires a resident sample. [Cut recovery](docs/jam-j32.en.md) in Slicer is separate from step Undo at Home.
- Long samples are experimental. On the Play+, a long stereo sample pitched up a lot (above about note 105) can have short gaps: the card can't keep up.
- Long samples have no adjustable sample loop points.
- **Menu → Jam → Audio CPU** shows [block load and lost echoes](docs/jam-audio-cpu.en.md). Record the peak as well as the average. Physical timing still needs checking.

## Make your own version

FreePlay is open source, and I'd love to see what other people do with it. Fork it, change it, and share your own. [docs/DEVELOPING.md](docs/DEVELOPING.md) explains how to build it and test it on a virtual Play with no hardware needed, and [docs/FIRMWARE_NOTES.md](docs/FIRMWARE_NOTES.md) lists what's known about the official firmware so far. [CONTRIBUTING.md](CONTRIBUTING.md) has what would help most.

## Reporting bugs

[What to send after a test](docs/TESTING.md#send-a-test-report) · [Open an issue](https://github.com/Malakof/freeplay/issues)

Include the model, the **Settings → Firmware** label, your last gestures and a photo or short clip. If the device restarted by itself, look for `FreePlay/crash.txt` or `FreePlay/crash.bin` on K66. A freeze can leave no report. **Shift + Back can undo an edit** before a debug report appears.

## For the curious: how it works

FreePlay is written in C and compiled for the device's processor. The local build adds this code to your copy of the official firmware file, and changes a small number of pointers in the original firmware so it calls the new code. Every line of the official file that FreePlay doesn't need to change stays exactly as it was. The legacy 1.0.2 installer page is plain HTML and JavaScript (`install.html`, `patcher/freeplay.js`), so you can read exactly what it does.

## Credits and license

[sloppyjoo](https://github.com/sloppyjoo/freeplay) created FreePlay. [envyuu and play-envyu contributors](https://github.com/envyuu/play-envyu) provided the basis for Beat and several generative tools. The [changelog](CHANGELOG.md) distinguishes Jam from the original releases.

FreePlay code is available under the [MIT licence](LICENSE). The MIDI Guide preset data is shared under **CC BY-SA 4.0**. Read the [credits, changes and component licences](NOTICE.md) before sharing any build. Polyend, Play and Play+ are trademarks of Polyend. This project is independent of Polyend.
