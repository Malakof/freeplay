# Testing checklist

**C25 Test 1 · Play+ only.** [Private kit and recovery](jam-c25-install.en.md) · [Emulator results](jam-campagne.en.md#c25) · [Audio CPU](jam-audio-cpu.en.md). Original Play RT and K66 remain in emulation. A passing build cannot establish physical updater, recovery or audio timing behaviour.

## First session on Play+

- [ ] Complete the [manual update and version check](jam-c25-install.en.md#manual-update). With the unit off, remove the test PPF from the test card on a computer. Check that the card’s `/Firmware` folder is empty before restarting. Keep the official recovery card separate.
- [ ] Record model, firmware label, build number, card, sample rate and connected ports. Check a cold start on a disposable project using the power adapter before connecting a computer or external MIDI.
- [ ] Play one short kick, stop, restart and try [Fill Mutate and Fill XY](jam-j63.en.md#try-a-temporary-fill). Test both release orders. Listen for a return to the single kick. Shift + Fill deletes steps.
- [ ] Try the [two Slicer edits](beat-slicer.md#edit-held-steps). Record whether you touched Sample Start before turning. Photograph TRIG and the orange step numbers. Release the pads, return Home and check one Undo.
- [ ] Compare [Vary](jam-c0r.en.md), [Chain](jam-j56.en.md) and [Energy](jam-j67.en.md) individually. Check Back, Save, Undo and Stop. Start again from a known row after each exercise.
- [ ] Load a factory copy, then a legacy copy. If a [recovery message](jam-j44.en.md) appears, stop and back up the entire card before any edit or save. Otherwise save each under a new name. Reopen, compare settings and listen.
- [ ] Record peak load, overruns, any missed attacks and the last note after Stop. Increase load in stages. Stop at the first freeze, unexpected restart or uncontrolled output.
- [ ] For a separate [streaming test](jam-j36.en.md#c25-streaming), start with one long sample. Compare two layers in sync, then offset one start. Note the card, file, pitch, voice count and first audible gap. Increase the load only while playback stays stable.
- [ ] Track the [12 studies](jam-roadmap.en.md#remaining-work) separately. They are outside this release.

## Send a test report

**A short video with sound is enough to start.** Keep the screen, hands and pads in frame. Say what you expected, then show what happened. When a screen freezes, take a photo and note the last gesture. If the device stops responding, a log may never be written.

<p><a href="../screens/jam/c25-version.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@dc8ea48c0e5703e5aed13e9261234b723c7b7411/screens/jam/c25-version.png" width="50%" align="top" alt="Play+ · FreePlay Jam C25" title="In Settings, open Firmware and check the second line for FreePlay Jam C25 and 1.3.0. Several versions share build 2097. Photograph both lines before reporting a test."></a><a href="../screens/jam/c01-dump.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@d01c88b214c384a15ae0b00355c2f1f2396a2ceb/screens/jam/c01-dump.png" width="50%" align="top" alt="Play+ · debug message after Undo" title="The diagnostic message appeared after three seconds in this emulator test. Shift and Back had already undone the last step. Send a photo or video first to preserve the performance."></a></p>

Read the second and third rows of **Settings → Firmware**. The first example shows a Play+ emulator running **FreePlay Jam C25  1.3.0** with **Build 2097**. The second shows a diagnostic on C01. Keep the revision label as well as the number. There is no need to open Update Firmware.

| What happened | What to include |
|---|---|
| Still on the update screen | Photograph the entire screen. Include the exact wording, the time since it last changed, the model and the name of the file you chose. Leave the firmware file private. Skip the menu and diagnostic shortcut. |
| After startup | Model, the second row of **Settings → Firmware**, the build number if visible and the last two or three actions. Mention whether the project was new, a factory set or an older save. |
| Unexpected restart | If present, copy `FreePlay/crash.txt` on Play+. A power loss can erase a pending report. Check that the report matches the incident. |
| Display or startup problem | Photo and `FreePlay/status.txt` if present. A healthy first boot may produce no file. An earlier status report can be updated on later boots. |
| Clicks, silence or stuck notes | Tempo, track, output, channel, effects and whether Stop clears the symptom. If the build has the [Audio CPU views](jam-audio-cpu.en.md), photograph Peak and Overruns before switching the meter off. |

**Protect your last edit.** On the C01 Play+ emulator, Shift + Back undid the last step as soon as Back was pressed. The diagnostic message appeared three seconds later. If `FreePlay/debug.txt` is already available, include it. Avoid using this shortcut on a take you want to keep. A fully frozen unit cannot process a shortcut.

Attach only the relevant reports and media. Keep firmware images, personal projects, sample packs and full card backups private. If sharing publicly, review names and anything visible in the recording first.

> Play+ · FreePlay Jam C25 · factory set copy · 120 BPM
>
> MIDI 1 to Jack channel 1 · Vary at 100% → Back → Save
>
> Expected a session bookmark. The notes changed instead. Happened twice in three attempts.

## Review each live control

Each slice owner runs Claude Opus 5.6 at xhigh effort twice through `crystal-global:llm-call`. Review the physical gesture, conflicting controls and cost before implementation. Review the final code, actual panel screenshots, release builds, memory, stack, timing and interaction tests on all three profiles afterwards. Document the decisions, fix blocking findings and repeat affected checks. See the [slice process](jam-integration.en.md#revue-et-livraison-de-chaque-tranche) and [live scenarios](jam-ergonomie-live.en.md#concerts).

- [ ] Start from saved settings, play for ten minutes and evolve two tracks without reopening the configuration menu.
- [ ] Check both release orders, overlapping contacts, short, long and double presses, page changes, failed selection, Stop and restart.
- [ ] Return to the original pattern, keep a separate idea without interrupting playback and verify what was actually captured. Record any step requiring Stop or another hand.
- [ ] Separate emulator evidence, hardware measurements and musical assessment. Repeat on the combined build after integration.

## Wave A hardware checks

[A01](jam-a01.en.md) is a private development build. Keep the kit on the computer pending a separate hardware session. Record each model, base firmware, image digest, card, receiver and tempo. Use copies for all project tests.

- [ ] Verify cold boot and recovery separately on Play+, Play RT and Play K66. Identify the complete A01 name in Settings → Firmware.
- [ ] Open a factory set after an edited Jam project, then an older set. Confirm neutral defaults, remembered settings and sample assignments. Save under a fresh name and reopen after restart.
- [ ] Verify that New Project starts clean next to a saved project named Project. Compare originals against backups. Reserve injected read and write failures for the virtual bench.
- [ ] Change Cycles and Line while playing. Check the last observed output after swapping USB and Jack order. Return with Back and check every release.
- [ ] Capture the actual notes on both ports, then the Play+ synth. Include Step ARP, inversions, overlapping unisons, Echo alone, four occupied groups followed by a fifth, saturation and rapid Stop/Play. Record how each receiver handles identical notes.
- [ ] Measure interrupt duration and entry latency independently, stack high-water marks, MIDI throughput and LED legibility under load. Keep listening notes separate from timing data.

## B01 Auto Fill prototype

Use the [B01 example](jam-b01.en.md) in a future hardware session on Play+ 1.3.0 and each Play 1.6.0 board. Record each result separately from A01. Compare against **Auto Fill → Off** on the same build.

- [ ] Start on step 1 with all 16 tracks playing forwards at 1/1 on their first variation. Check the two snare hits for eight passes. Swap the reference between a 15-step sample track and a 16-step MIDI track. Include a silent first step, Repeat, opposite microtiming offsets and a 64-step reference.
- [ ] Hold **Shift**, touch **Chance** without turning it and release Chance during the fourth pass. Check that the scheduled Fill finishes and the next one stays on time. Compare **Hits Mirror** with long notes on Jack and USB. Check releases after Stop.
- [ ] Preview **On Fill**, then **Fill Follow**. Check that the previewed track follows only manual Fill while another track follows the schedule. Compare with continuous **Follow**.
- [ ] Change the reference while playing. Check **Stop to arm**. Try a length or speed change on another track, Reverse, Rearrange, Live Rec, a queued variation, a pattern change and CC123 separately. Check manual fallback and a fresh count after restoring the settings and stopping. Compare rapid Stop/Play with a full stop.
- [ ] Open a copy of a factory project after using Auto Fill. Verify **Off** and unchanged steps. Compare audio timing, stack and MIDI throughput with Auto Fill off and on under load. Record listening results separately.

## B2R emulator checks

Use a fresh boot for each run. Keep B2R on the computer. These are [emulator scenarios](jam-b2r.en.md) for all three profiles. A correct count alone can hide a wrong controller value.

- [ ] Run [the Jack test](../cfw/tests/vdev_plock_repeat.py) with `--plain`, without flags and with `--fixed`. Check 24 locks per run with exact filter values, no new attacks, matching releases and unchanged steps. At lock entry require both filter ramps on their intended tracks with `--fixed`, at least one ramp on MIDI 6 with the default draw and none with `--plain`. Inspect ordinary notes separately.
- [ ] Run [the port test](../cfw/tests/vdev_plock_ports.py) without flags and with `--six`. On Play+ repeat both with `--synth`. Expect one value of 53 on each silent step, on USB CC 74 or Synth 1 CC 105.
- [ ] Try a winning and a losing Rnd Cutoff pair. Compare the output before and after the global Filter CC preview at 0% and 100%. Capture the selected track and destination, the modulation result and the actual controller value.
- [ ] Run [the Vary return test](../cfw/tests/vdev_j58_return.py) alone, then separately with `--note`, `--home-active` and `--save-first`. Check the recalled steps as well as the message. A closed page can still own Save. Check Redo before pressing Save again. With `--history` expect a zero-dose Save to discard Redo on both Vary and the original type (`--stock`). Add `--control` to skip Save and require Redo to restore the previous edit.
- [ ] Before hardware qualification, verify the Repeat field and shared Chance state under preemption, nested stack use, timing and physical port output. Compare the same pattern with and without ordinary notes under Repeat. Record any difference in the receiver’s sound.

## Basics

- [ ] It updates, restarts and works as normal.
- [ ] Check the digest before updating and look for **Menu → Jam → Pulse Tools** afterwards. The version row may truncate the `-J19` suffix.
- [ ] Start with a blank project on a spare card. Check quiet Start and Stop before adding synths, CC and USB. Record the tempo, port, channel and effects before any dropout. [J19 Audio CPU](jam-j19.en.md#cpu) is unreliable on the two M7 profiles. Use independent timing measurements.
- [ ] Try Pulses with one kick, rotate it one step, cancel and confirm the original pattern is intact. Reopen a copy after saving.
- [ ] Capture actual MIDI output during repeated Stop and restart. Check [the two octave cases](jam-j19.en.md#midi) with the same destination, with a different channel and with a second Stop. Check for early or missing releases. Stop if a note hangs, the device resets or the audio breaks up.
- [ ] Check the [separate Step ARP overlap](https://github.com/Malakof/freeplay/issues/2) with two consecutive chords, then a short first chord. Record each gate and the receiver model.
- [ ] Your existing projects load and sound the same.
- [ ] The Menu has LFO and Matrix rows.

## Slicer

- [ ] Put a break on a track. On its Start / End page, hold Shift, press the top key and turn the encoder to Slice.
- [ ] SLICES: turn the encoder. Does the waveform show the cuts?
- [ ] Press Play once, then tap the pads: each plays its slice.
- [ ] CUT: move a cut with the encoder. Click to split a slice, Shift + click to remove a cut. Any clicks in the sound?
- [ ] PLACE (Shift + bottom key): try On my trigs, Like the sample and One per step. Click to write, press Play. Does it sound like your loop?
- [ ] Undo brings your old trigs back.
- [ ] Switch back to One Shot: the trigs play the whole sample. Switch to Slice again: are your cuts still there?
- [ ] Save, then reload the project. Are your cuts still there?

## LFOs and Matrix

- [ ] Pick track 1, hold Map and touch the Filter knob. Press Play: does the filter move?
- [ ] Pick another track and map something else to the same LFO. Each should move only on its own track.
- [ ] Try all four LFOs with the top key.
- [ ] Open the Matrix. Does each knob change the square in the same position? On the pads, hold an LFO's block, press a destination, then set the amount on the grid's last column.
- [ ] Open the Filter knob page while it's playing. Does the curve move?
- [ ] **Try fast rates and Volume. Do you hear stepping or zipper noise?**
- [ ] **Map lots of things across all tracks. Do you hear dropouts?**
- [ ] Save, then reload the project. Are your LFOs still there?

## Sequencing

- [ ] Hold a trig and turn Volume: only that step changes.
- [ ] Hold a step and click the encoder: a lock trig. Put one in the middle of a long sample with a different Filter value. Does the sound change without a new note?
- [ ] On the Chance page, set up a second pair with Shift + PAIR. Does the trig play as you'd expect?
- [ ] Try a melodic Fill type (past Random+) and a new Randomize type.
- [ ] Give one track its own scale on the Note page (Shift + SCALE).
- [ ] Short-press View until the isometric keyboard comes up, and play it.

## Sound

- [ ] Filter page: Shift + TYPE through low-pass, high-pass, band-pass and bipolar, Shift + SLOPE for 24 dB. Sweep the cutoff while it plays: smooth, no clicks?
- [ ] Overdrive page: Shift + TYPE. Do the types sound different?
- [ ] Reverb / Delay page: open the editors with Shift + top key and Shift + bottom key, and change a few rows.
- [ ] Turn a knob while a long note plays: do you hear the change straight away?
- [ ] On Attack / Decay, does the amber line move through the envelope? Hold Shift there and set Sustain and Release. Do they sound right?

## Samples, MIDI and USB

- [ ] Load a long sample (a few MB). Does it play to the end without gaps?
- [ ] In Load Files, add a favourite (Shift + top key) and find it again at the top.
- [ ] On a MIDI track's Repeat page, try the Arp and the Echo (Shift + top key, Shift + bottom key).
- [ ] In *MIDI → CC Mapping → (channel) → Load Preset*, pick your synth. Do the CC knobs control what `cfw/presets/cc_presets.csv` says?
- [ ] Connect USB: does *Menu → USB Audio* show the meters? (On the original Play, set *Menu → USB Audio → USB Audio* to On and restart it first.)

## Everything else

- [ ] Colour a track in *Settings → Track Colours*, and a folder in *View Sample Pool*.
- [ ] Wait with nothing playing: does the screensaver come up, and does any key wake it?
- [ ] Tap tempo on the Tempo page with Shift + top key.
- [ ] Screen Brightness, Screen Dim and Knob Touch in Settings.
- [ ] Delete a project you don't need from *File → Delete Project*.

## Going back

- [ ] Flash the official firmware. Does it all work as before?

## Screenshot delivery

Use the [English gallery](screenshots.md) as the reference for new archives. Check that the README and site link to it. Capture each new panel on the matching virtual firmware and inspect it before publishing. Only include the original PNGs from `screens/` and the stills directly under `site/screens/`. The recordings and LED textures serve the interactive model separately.

Build a local snapshot from a clean checkout in an empty output folder.

```sh
mkdir -p cfw/build/gallery-dev
python3 site/tools/screenshots.py HEAD cfw/build/gallery-dev
```

Keep the resulting `dev-` archive separate from release assets. For a new release, use its matching checkout, substitute the release tag for `HEAD` and choose a new output directory. The tool checks the PNGs against that revision.

Extract the archive locally. Open the English gallery in `index.html` at narrow and wide widths. Verify every thumbnail, tooltip and full-size link. Check the revision, notices and `SHA256SUMS`. Keep firmware, factory content and private files out of the archive.

Attach the screenshot ZIP to the matching GitHub release and compare the downloaded bytes. Update the download link in the gallery, the release notes and the site. Recheck all images in the rendered GitHub gallery. Leave previously published archives unchanged, including any older bilingual galleries.

## Local development kits

For new private Play+ kits, check that `READ-FIRST.md` contains the English instructions for that exact build. Check the source revision in `REVISION` and verify both image digests against `SHA256SUMS` before using the kit for emulation. Older archives may also contain `LIRE-AVANT.md`. Leave them intact. Keep firmware images and private kit archives out of public releases.
