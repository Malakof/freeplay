# FreePlay Jam · Play for ten minutes without reopening the settings

[Roadmap](jam-roadmap.en.md) · [Integration](jam-integration.en.md) · [C23 tests](jam-campagne.en.md#c23) · [First session](TESTING.md#first-session-on-play) · [Screenshots](screenshots.md) · [Design notes for the 21 features](#tranches) · [Eight ten-minute rehearsals](#concerts)

**The decisive test is still open.** Prepare the piece, develop two tracks, return to the initial pattern and keep an idea without stopping playback. Today you can prepare a working variation and recall the starting one. Continuously keeping the cumulative result of several processes remains a separate problem.

The [initial text](https://github.com/Malakof/freeplay/blob/2c7250211e65d894c6509a8ae76c2e93ea9c8ee7/docs/jam-ergonomie-live.fr.md) keeps the hypotheses, the first mock-ups and the three original concerts. The decisions below and the linked design notes replace them for development. **A control to try in a design note is not a promise from the installed firmware.** A01 designates the baseline in emulation. B01 adds Auto Fill on a separate branch. B1C and B02 are two separate trials derived from B01.

<a id="reperes"></a>

## Getting your pattern back

**Before playing.** Keep a copy of the project. In Variations, identify the original variation of each track. On the row you want, open column 19, hold the source pad, then press an empty slot. Run the trials on the copy. Do not assume that column 1 contains the right version or that the eight rows have the same free variation.

| What has just happened | Return gesture | What remains |
|---|---|---|
| Manual Fill or held effect | Release Chance or the held pad. | In Creative mode, an automatic condition can continue. In original Perform, tap a locked effect again. A note that has already started ends according to its articulation. |
| Randomize before Save | On the upper frame, bring Amount back to 0%. | The stored steps. At zero, the draw can still be used while the context is valid. |
| Pulses preparation | Grid, whole track, no step held, Shift + Move left. | The written pattern. The draft's rotation and protections are lost. |
| Wrong edit | Return to the home screen and read the labels under Shift. Shift + left key below the display for Undo, Shift + right for Redo. | The edit history. A hold and an edit are two different things. |
| Wrong section | Variations, pad of the starting variation for the next cycle, Shift + pad for the next step. | The session settings, the mutes and the other tracks. The collective recall with held encoder + pad is suitable only if the column has been prepared on all tracks. |
| Pattern state to recall | Touch Note without turning it, then Back. Save sets the reference point with **Session saved**. To recall it after Randomize, touch Note again, then Back and Shift + Save. Wait for **Session recalled**. | In the B02 trials, Back alone leaves Shift + Save assigned to Randomize. **Randomization reset** keeps the written notes. Recalling the pattern does not reload the project. |

**Reading the front panel.** The upper left key (HG) and the lower left key (BG) are the keys to the left of the two display frames. Below the display, read the label of the left key before pressing. Back can close a page without arming Live Rec. Check the REC indicator. In the centre, Play or Stop, and under Shift the pattern chain. On the right, Perform or Redo. On the grid, columns 17, 18, 19 and 20 are Mute, Solo, Variation and Select. Shift changes their function. The encoder is the clickable wheel. The touch-sensitive knobs keep their own role.

The original reference points come from the official manuals [Play, rev. 1](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/15093926/Polyend-Play-Manual-1v6b-1.pdf) (p. 14, 18–23, 136–146 and 150–153) and [Play+, rev. 2](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/06154307/Polyend-Play-Manual-1v2v0d.pdf) (p. 18, 22–27, 166–176 and 180–181). The design notes flag where the fork differs. The images in the guides show the firmware running in emulation. The small text frames in the design notes are working diagrams.

<a id="tranches"></a>

## The 21 design notes

Each design note states the physical access, the target, the exit during playback and when stopped, the refusal, the cost to measure and the rejection criteria. The 9 P1 and 12 P2 design notes keep their identifiers. A priority reflects how much the idea deserves study, including when the trial led to a decision to defer.

<a id="randomize"></a>

### Randomize

On the two-frame page, keep your hand on Randomize while listening. The chosen row is **the source and the destination**. Compare at 0% before Save. Log the notes actually sent as well as the knob position. In the B02 trial, holding Shift then pressing Save relaunches the draw on this page. In the other order, Save has already acted. Do Redo before any Save, even at 0%. On B02, **No change** indicates that the notes stay the same. An entry can still join the history. The home screen alone does not signal the return to the pattern control. In the trial on all three profiles, it took touching Note without turning it and then returning with Back to obtain **Session recalled**. See the [test of the two returns](jam-campagne.en.md#retour-randomize).

In the hold test on all three profiles, releasing Shift alone, or with a frame key, could remove the 64 steps from the selection. So there is no promise of A/B via Shift + upper left key (HG). On B02, intercepting HG in simulation keeps the 64 positions. Also test the case where HG arrives before Shift. The two draws can give the same image and the same LEDs. A visible confirmation of the choice is still needed. Evolve cannot take the re-roll detent at the end stop without a new explicit decision.

<a id="j58"></a>

- **[J58 · Vary](slices/j58.en.md)** · P1 · [C05 can still lose Redo](jam-b2l.en.md). A [separate Save trial](jam-c0r.en.md) protects both rows at 0% with the editor open. Save at home remains a risk.
<a id="j79"></a>

- **[J79 · Previous](slices/j79.en.md)** · P1 · [C02](jam-c02.en.md) includes [Vary A/B](jam-j79.en.md). Compare two draws at the upper stop without changing the saved steps.
<a id="j60"></a>

- **[J60 · Step Evolve](slices/j60.en.md)** · P1 · The separate [Vary Run trial](jam-j60.en.md) changes the draw every four loops. Verify Save and exit in the combined build.

<a id="pulses"></a>

### Fill and Pulses

On the grid, distinguish the [On Fill](jam-j20.en.md) play rule, the [Pulses preview](jam-j18.en.md) and the [confirmed copy](jam-j22.en.md). Prepare the rule before the concert. With no step held, Shift + Track Length distributes, Shift + Filter rotates, Shift + Sample Attack moves the cursor and Shift + Repeat protects. Shift + Move left also discards the protections. The side columns keep their role.

In the [B01 prototype](https://github.com/Malakof/freeplay/pull/11), a finger on Chance can extend the fourth pass. Removing it ends the hold. Some tracks can still play the Fill. The rhythmic preview prepared in On Fill or Fill Follow is the manual exception, even when other tracks are automatic. Do not generalise this exception without a new trial.

<a id="j57"></a>

- **[J57 · Auto Fill](slices/j57.en.md)** · P1 · Prototype B01. Manual Fill remains available on the fourth pass.
<a id="j62"></a>

- **[J62 · Density · Stack](slices/j62.en.md)** · P2 · [C03](jam-j62.en.md) preserves existing hits when adding others. Test dense patterns and pinned sources on the panel.
<a id="j61"></a>

- **[J61 · Rhythmic relations · Avoid](slices/j61.en.md)** · P2 · [C05](jam-j61.en.md) previews one track in the gaps of another. Recheck the preview after indirect edits.

<a id="line"></a>

### Line and Cycles

Prepare [Cycles](jam-j14.en.md) and [Line](jam-j17.en.md) in Jam. A Cycles pass, a Grid step and a Hits onset are three different events. The target message appears briefly at the change. Up to and including B01, a Repeat retrigger on the first step can skew the pass count. In B1C p1, counting grid calls exclusively removes this duplicate, but Live Rec can itself suppress those calls. B1C p2, carried into [B02](jam-b02.en.md), counts the visit to the first step before Live Rec masks the hit. Check the progression and the sound separately. A synchronous playhead therefore does not guarantee two synchronous counters.

Line offers a single choice of Groove, Phrase and Advance. All MIDI gives each track a phase without duplicating the choices. Two lengths already exist. **Skip 5 and Arch 7** are the first phase test. The J61 rhythmic link observes the programmed positions before Chance. The J66 melodic link will have to prove which pitch is actually heard and at what moment. These two links do not necessarily share their source.

<a id="j52"></a>

- **[J52 · Cycles per scale degree](slices/j52.en.md)** · P1 · [C02](jam-c02.en.md) includes [four styles by degree](jam-j52.en.md). Check sustained unisons and scale transitions.
<a id="j59"></a>

- **[J59 · Déjà Vu in Phrase](slices/j59.en.md)** · P1 · Design reduced to reproducible sequences in Line. One configuration, separate positions per track.
<a id="j72"></a>

- **[J72 · Two lengths in Line](slices/j72.en.md)** · P1 · Verified in emulation on B01. Arch 7 and Skip 5 realign every 35 onsets. Tested on all three profiles, listening still to be done.
<a id="j66"></a>

- **[J66 · Melodic response between tracks](slices/j66.en.md)** · P2 · Trial deferred. Distinguish a note that is heard from a position occupied in the grid.
<a id="j77"></a>

- **[J77 · Pitch driven by an LFO](slices/j77.en.md)** · P2 · Study limited to one read per onset. The rate in MIDI-only use remains to be qualified.

<a id="slicer"></a>

### Slicer

Set the [cuts](jam-j31.en.md) then open [PLACE](jam-j25.en.md). A slice can appear several times. Protecting its identity serves a different purpose from preserving a step or its silence in Pulses. The pin trial must therefore let you hear the original during the choice. The [cut undo](jam-j32.en.md) stays local. The placement undo concerns step editing.

Test on a resident loop first. The presence of a Beat result on Play+ establishes neither that a longer loop plays nor that it auditions without interruption. Compare the thresholds with [J33](jam-j33.en.md).

<a id="j34"></a>

- **[J34 · Beat on a long loop](slices/j34.en.md)** · P2 · [Check the sample size at 170 BPM](jam-j34.en.md). Play+ requires the entire sample in memory. Both Play boards keep manual slicing.
<a id="j65"></a>

- **[J65 · Shuffle · pins](slices/j65.en.md)** · P1 · [C02](jam-c02.en.md) includes [PLACE pins](jam-j65.en.md) for all occurrences of an original slice. Check pad feedback on the board.

<a id="modulation"></a>

### Modulation and holds

A hold must give back the last edited base value, even after a page change. Compare [unipolar modulation](jam-j23.en.md), the duration of a MIDI note and [Motion](jam-j8.en.md) on an external synth. The Play can restore the last CC it sent. A change made directly on the synth can remain unknown to it.

The first A/B scene trial sets the amount of a Matrix correction on Sample. A full preset, taking over the front panel knobs and driving an external CC are three separate extensions. Never present setting a scene's amount as a write to the project.

<a id="j28"></a>

- **[J28 · Temporary Control](slices/j28.en.md)** · P1 · [C04](jam-j28.en.md) shortens upcoming sequenced notes while the lower left key is held on the empty Perform preset. Check release timing on hardware.
<a id="j29"></a>

- **[J29 · Continuous MIDI modulation](slices/j29.en.md)** · P2 · Extension deferred. Motion remains momentary, on known controllers and destinations.
<a id="j55"></a>

- **[J55 · A/B scenes](slices/j55.en.md)** · P2 · Study reduced to one manual Matrix source on a Sample track.

<a id="live"></a>

### Running the piece

The grid remains the starting point. On both banks, use the Mute and Solo pads to build the section. Keep one reference variation per track. A future capture must be reachable before the pass you heard is replaced. Returning from Perform, checking the selection and holding a combination within the time of a single pass can already lose the idea. Measure this delay before choosing a control.

<a id="j67"></a>

- **[J67 · Energy and mutes](slices/j67.en.md)** · P2 · Deferred. Use Mute and Solo first to bring tracks in and take them out.
<a id="j69"></a>

- **[J69 · Capture a MIDI pass](slices/j69.en.md)** · P2 · Study deferred. Save the parameters of a complete pass to an empty variation.

<a id="perform"></a>

### Perform and cues

In Creative mode on the MIDI bank, choose the tracks before Perform. Columns 11–12 give [Echo](jam-j7.en.md), 13–14 [Motion](jam-j8.en.md), 15–16 [Loop](jam-j10.en.md). Only one request is active. Holding two pads then releasing the last one does not give the first one back. When nothing is selected, the fork's function can let the original firmware act. **If the control has stayed on original Perform**, notably without a valid MIDI selection, a brief tap can lock an effect. Watch for the original selection prompt and check the pads. Tap again the one that stayed active and check the sound before leaving, then again on reopening. Loop can act without a selection. Lifting the finger is enough only for a momentary hold.

The Play manual carries a caveat about Perform in MIDI, then describes a MIDI page and a grouping of tracks that share a channel or a synth (p. 150–153). The Play+ section describes locking and holding (p. 180–182). Check the effective selection of both banks on the firmware in use. Jam's Creative mode has its own conditions.

Do not ask the musician to keep reading a line of text that disappears or hides the setting. Show the target before the operation, then its consequence. Back up a colour with a position, a shape or a label. Check the three [palettes](jam-j24.en.md) under several real lighting conditions.

<a id="j39"></a>

- **[J39 · Capture priority in Loop](slices/j39.en.md)** · P2 · Trial giving priority to the selection. The current loop remains an ephemeral capture.
<a id="j41"></a>

- **[J41 · Simultaneous Loop and Echo](slices/j41.en.md)** · P2 · Deferred until load and MIDI note-end measurements are taken. Today the last scene pad takes over.
<a id="j24"></a>

- **[J24 · Palettes and states](slices/j24.en.md)** · P2 · Implemented for the Jam cues. Legibility on the device remains to be checked.

<a id="carte"></a>

## Map of controls and exits

| Surface | In play | What you can keep and how to exit |
|---|---|---|
| Home screen, grid and Variations | 17 Mute, 18 Solo, 19 Variations, 20 Select. Shift + Chance without turning for Fill. | Release the gesture. Find the starting variation again on each row. |
| Menu → Jam | Encoder for the target, the rule and the style. Prepare before Play. | Back leaves the menu. Off removes the rule. Leaving does not switch off Cycles or Line. |
| Randomize | Upper left key (HG) for the amount and lower left key (BG) for the type. [Vary on B02](jam-b02.en.md) and the later prototypes. | Zero amount to compare. Save writes the proposed values, even on the home screen after Back. To leave this context, touch Note without turning, then press Back. Previous and Freeze remain to be tested. |
| Chance and P-Lock | Hold the step and click the encoder. Check P-Lock added. In Chance, BG selects the action. | To remove the lock, hold the step, click and check P-Lock off. A press on the pad alone can change the step. |
| Pulses | Grid on a whole track. Shift and the knobs of the lower row. | Shift + Move to the left clears the draft. Only when stopped, a free variation, arming, then a separate confirmation. |
| SLICES → PLACE | Shift + BG to enter, encoder for the mode, pads to audition, HG to run Shuffle again. | Back abandons and a click writes the placement. Restore the steps from the home screen. |
| LFO → Matrix | Select the source before changing an amount. A short BG press enters the matrix. | Back first releases a held cell. A modulation edit may remain. |
| Perform MIDI Creative | Select an effect, then hold it. The other hand stays free as long as effects are not stacked. | Release the last Creative pad. If the original mode has intervened, tap again any pad left active and check the note ends. |
| Output capture | No general access today. | A full pass, a free destination and a return path remain to be demonstrated. |

**Touches.** For any extension, handle the entry, the movements, the loss of the page and both release orders. Consume the end of a touch claimed by Jam even if the page disappears. Do not steal a short press for a double or long press without comparing the latency. Keep the double-press reset wherever it exists. A touch-sensitive knob sends a touch before the first detent. Test the resting hand without movement, slow rotation, the end stop and removal of the hand after Stop.

**Four returns.** Freeze means keeping the last published proposal while the transport advances. Reset stays local to the designated parameter. Home means returning to the home screen without a general reset. Undo and Redo apply to the edits that actually joined the history. Neither leaving the page nor Stop counts as Undo.

### Is a Live page needed?

| Solution compared | Gain and physical cost | Decision |
|---|---|---|
| Keep the current surfaces | No screen added. About eight actions for six mutes and two bank changes in the proposed exercise. The common return and the capture are still missing. | Accepted for the baseline. Time it on the device. |
| Extra page in Jam | Two or more transitions per round trip, plus the choice of parameter. About 22 gestures in the simulation of the same build-up. Even if the list is reused, each ordinary binding adds a settings word, descriptors and the cost of rendering it. | Deferred. Evaluate a comparative build only if the captures or the grouped entries fail. |
| Global shortcut, header bar or double press | Risk of deselection, of cancelling a hold or of delaying the initial control. The pattern name and Audio CPU already occupy the header bar. | Rejected without proof of a free touch. Prefer a local message. Require a durable state and an accessible stop for any autonomous engine. |

The gesture counts are hypotheses that still have to be timed. No binary size for a Live page has been measured. Compare the first user with the same image without this feature on all three profiles, region by region, with the RAM actually allocated and the stack under interrupt. B01 occupies 4116 of the 4120 bytes of Jam. Do not count a padding area twice or preallocate a manager for pages, gestures or copies. B02 reuses the Thin double plane exclusively. J65 will have to prove its storage in the Slicer. No format change is planned.

<a id="combinaisons"></a>

## Combinations

“Allowed” describes the stated scope. “Conditional” is a trial contract, sometimes for two future features. “Excluded” means that you must leave or release the first feature before the second. Appearing in this table does not amount to validation on a board.

| Combination | Status | Musical rule and check |
|---|---|---|
| Line, Groove and Phrase | Allowed in J17 | One pitch and one accent, one phase per track in Hits. Also measure 7 × 5. |
| Manual Fill and Auto Fill | Allowed on B01 | The finger extends the pass. Releasing does not disable the automatic behaviour. |
| [P-Lock and Repeat](jam-b2r.en.md) | Allowed on B2R for the locked filter | After a repeat, a single filter send with no note onset. Ordinary notes remain exposed on the same track. |
| Rnd Cutoff and Filter CC | Conditional | The global amount can replace the local draw. Return to 0% to check this. Test on an isolated track. |
| Vary and Previous | Conditional | A → B → A with the amount and source unchanged. Invalidate on a change of context. |
| Vary and Evolve | Conditional | Same map, two modes. Freeze at the boundary without producing an edit. |
| Vary and Cycles scale degree | Conditional | Listen to both, write only the Vary pitches. |
| Déjà Vu and independent lengths | Conditional | Two periods that divide 210, with no break at the 211th onset. |
| Déjà Vu and Groove | Conditional | Keep a single advance for the voices of a chord. |
| Density and Auto Fill | Conditional | Maintain the manual exception for the Pulses preview. |
| Density and Link on the same track | Excluded | A single rhythmic draft per target. |
| Rhythmic Link and melodic response | Conditional | Distinguish the frozen grid from the note heard. Forbid loops between tracks. |
| Déjà Vu and LFO pitch on one track | Excluded | A single choice in Phrase. |
| Energy and scenes | Conditional | Separate destinations, no implicit shared control. |
| Energy and manual mute | Conditional | The manual mute keeps priority on return. |
| LFO CC and scene on the same CC | Excluded | Identify the port, the channel and the controller already taken. |
| Temporary and scene on the same parameter | Excluded | A single offset. Restore the last base after release. |
| Loop and Echo | Excluded at present | J41 study after checking the note ends, the load and both release orders. |
| Evolve and capture | Excluded at present | A full pass and autonomy after exit would be needed. |
| Shuffle and a change of slice or sample | Excluded | Warn and invalidate the proposal. No click should still be able to write it. |
| Pulses and Swap or Scatter on the target | Excluded from the contract | Check the refusal and the preservation of the protections before any extension. |
| Capture and armed Pulses copy | Excluded | A single owner of the copy. Preserve the destination. |

<a id="concerts"></a>

## Eight ten-minute rehearsals

These test scores come from Fable’s adversarial simulation. The targeted checks confirm some gestures. **No complete rehearsal on the instrument is attested.** Before each trial, prepare the routings, a working project, a reference variation and a free destination. Note the profile, the version, the tempo and the return point. Do not reopen the configuration between the first Play and the last Stop. Note the changes of play screen separately.

### 1 · Progressive techno

1. Before Play, in B01, set **Jam → Auto Fill** on the reference track. On the grid, listen to the transition between passes 3, 4 and 5. Left hand on the mutes, right hand free. Check one snare in Fill and another in No Fill.
2. On a Vary trial, choose MIDI 1, touch Randomize, press the **lower left key (BG)**, turn to Vary, press the **upper left key (HG)**, then set the amount. Do not follow on blindly with Filter. Leaving Randomize can remove the preview. Check the working copy before Save.
3. In Variations, call up another hi-hat variation. In B01, check the manual return. Return to the pattern through the starting variation and play the Fill by touch. **Log a failure** if the automatic restart is essential, because re-arming requires an observed stop. Compare with a step condition that skips three passes and plays the fourth, without assuming that it drives Hits Mirror.

### 2 · Jungle and break remixing

1. On Play+, prepare the slices of a short loop before the gig. In SLICES, **Shift + lower left key (BG)** opens PLACE. Choose Shuffle. One hand auditions on the pads while the other runs Shuffle again with the **upper left key (HG)**. Listen to the kick drum before each decision.
2. Release all the pads. **Back** abandons. Repeat, then click the encoder to write to the copy. Check Undo and Redo from the home screen. The positions and the slices must stay identical.
3. Compare one and two stereo bars, then two mono bars at 170 BPM. Record the listening and analysis limits separately. If the long loop does not reside in memory, stay with a prepared set of slices. The J65 pins and the J34 long analysis require two separate trials.

### 3 · Generative ambient

1. Before Play, choose **Line → All MIDI**, **Advance → Hits**, **Groove → Skip 5** and **Phrase → Arch 7**. Assign two separate MIDI routes. On the grid, listen to 35 onsets per track with offset rests.
2. One hand removes the second track and brings it back with mute. The other plays a manual Fill. Note the phases of each track. A chord advances only once in Hits. Do not equate the return of the sound with the reset of the counter.
3. Return to the starting variations. If the phrase requires another Line preset in the menu, **count one break**. The two tracks currently share the configuration. The J59 presets remain to be tried. J72 measures the existing combination.

### 4 · Improvised house, bass and drums

1. Select the MIDI bass and choose the keyboard with View. Check the text **Live Rec**. If the key shows Back, return to the home screen first. Enable Live Rec, look for the **REC** indicator, play the bass, then disable recording.
2. Return to the Sample grid and select the whole drum kit. Without holding a step, hold Shift with one hand and turn Track Length with the other. In On Fill, touch Shift again, then Chance. Release Shift, then release Chance at the return point you want.
3. Compare the recorded track with the original drums. Live Rec can drop the automatic behaviour. A pad on the prepared row can exit Pulses. The Pulses copy requires Stop. Do not count this operation as a continuous capture.

### 5 · All MIDI, several external synths

1. Prepare four Jack channels and one USB route, with one identical channel number on both ports. Select the MIDI target before Perform. Let one sequenced onset pass to identify the route.
2. One hand holds Echo, releases it, then tries Loop and finally Motion. The other changes the selections only between two holds. Do not rely on the first effect resuming after the second. Try a shared channel and a track with no route separately.
3. Check each receiver. On a copy, repeat the test with no selection. Tap again any effect left locked before leaving Perform. Reopen it and check that nothing resumes. The current code can let the original Perform act. Block any simultaneous extension that leaves a note, a CC or an effect held.

### 6 · From an empty pattern

1. Prepare only the project and the outputs. On the Sample grid, choose a sound, place a hit and select the track. Add a few hits by hand. Switch to MIDI and play four different notes with Chord set to None.
2. Start playback, prepare Pulses on one row and test Vary on another in the versions concerned. Use one hand to select and the other to set the amount. An empty track provides no source. A single pitch gives a variation with no audible difference.
3. Time the first useful variation. Keep the original on its variation, bring the amount back to zero and compare. Check that neither the rests nor the controller steps have become notes.

### 7 · Recovering from a mistake

1. During playback, deliberately choose a wrong amount, then a wrong target. Release the gesture in progress. Read the target before acting. On Randomize, bring the amount back to zero. On the Pulses grid, **Shift + Move to the left** abandons the preparation, protections included.
2. For a write already made, return to the home screen, check the label and use Undo. Try Redo separately. For another section, recall the original variation. Never use Reset by reflex on a parameter page.
3. Touch Note without turning, then press Back and Save. Check **Session saved**. Open Vary, set the amount, then press Save. On a copy, compare the two responses after Back. Try Shift + Save directly, then start again and insert the Note touch and Back before Shift + Save. Compare the messages and the grid with the reference. Count the touches, the page exits and the notes left active. Returning to the right variation does not restore a lost session setting. If a note sticks, stop the trial and log the port, the channel and the last gesture.

### 8 · Keeping a bar with several treatments

1. On a MIDI copy, prepare Cycles, then Line. Play the sequence with Vary without leaving the page for Perform. Compare the pitches of the map, the MIDI outputs and the bytes written by Save.
2. Repeat with a Perform effect, separately. The hand resting on Loop cannot change page at the same time and still guarantee the hold. A retrospective capture would require access to the freeze in this context and a recognisable complete bar.
3. Replay the pattern reference test from rehearsal 7, this time with Line and Cycles. Remove the treatments and read back. Distinguish a saved note map, a held effect and an output capture. **A faithful capture of the whole during playback remains unavailable.** Compare the result with an independent trace. Going through Stop to copy remains a failure of the continuity criterion.

For each of the eight trials, record minutes 0, 2, 5, 8 and 10, the menus reopened, the unavailable control, the maximum number of hands, the track and the port, the successful returns and the part actually kept. Note the musical impression, the physical measurements and the emulator assertions separately.

## Arbitration of the first global review

Fable examined the original study, both manuals, the screens, the branches and the eight walkthroughs. Its objections and the responses are reproduced here. The detail of the proposals for each feature is in the 21 design notes. [Evidence and second reading](jam-campagne.en.md#revue-ergonomique).

| Question | Decision and reason |
|---|---|
| 1 · Counter before J52 | **Accepted.** Isolate B1C. A Repeat retrigger does not count as a new pass. The return after Stop must remain possible outside the grid. |
| 2 · Re-arm J57 automatically | **Modified.** First make the fallback readable. Resume only on a certain boundary and after checking all 16 tracks. A variation or Live Rec must be able to stay in manual with no unexpected accent. Compare the native per-step conditions. |
| 3 · Make column 1 a universal return | **Modified.** Choose and protect the initial variation of each row. No reserved column, no implicit copy. Some tracks already have an arrangement. |
| 4 · A single new draw | **Modified.** Document one extra detent at the end stop of Type for B02. Keep the original shortcuts. Do not repurpose Shift + lower left key (BG). |
| 5 · Previous for four bytes | **Modified.** Four bytes describe a seed. The context, the validity, the reset and the cost of access still have to be proved. |
| 6 · Check Save and Live Rec | **Accepted.** Front-panel bench on the virtual instrument, output trace and byte comparison. Check the route of each hit and the true REC state. |
| 7 · Refuse Perform with no selection | **Modified.** Make the refusal explicit in the reserved Creative MIDI context. Preserve the original effects in the other contexts. First prove the real action of the original firmware, because a function return is insufficient. |
| 8 · Permanent state in the header bar | **Modified.** Keep the pattern name and Audio CPU first. Try a short word local to the action. Require a persistent indication and a stop gesture before any invisible autonomous activity. |
| 9 · Print Pulses during playback | **Rejected for the first trial.** A write to the source track would lose the reference. Keep the explicit copy when stopped and record the limit in the continuity test. |
| 10 · Reuse the Pulses body | **Deferred.** Its content serves the copy. Demonstrate the lifetimes, the exclusions, the restoration and the gain at the first need. No memory union in advance. |
| 11 · J28 hold | **Modified.** Defer any touch that also edits the ordinary length. The touch under Shift already shares gestures with the grid. Test the entry, both releases and the loss of the page separately. |
| 12 · Long beat before the pins | **Modified.** J34 addresses the need for long Play+ loops. J65 can be tried on a resident loop on all three profiles. A short track must not depend on the future long analyser. |
| 13 · Live view and Energy | **Deferred.** Test the mutes and the variations in a timed rehearsal. A new page must remove gestures and give access to both the return and the capture. |
| 14 · Reliability of the touch Fill | **Accepted.** On the board, hold Chance for four bars after releasing Shift. Check loss of touch, page changes and the LEDs under several lighting conditions. |

**Another rejected proposal.** Extending Save to the output treatments would change its contract. The musician would risk reapplying Line or Cycles to values already transformed. Distinguish a parameter write, a momentary loop and a future note capture to an explicitly named destination.
