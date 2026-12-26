# FreePlay Jam C25 · Play+ first hardware test

**Experimental Play+ 1.3.0 image.** Use only the C25 Test 1 kit below. C24 and the original FreePlay releases have different images. The menu update, physical recovery, timing and sound have not been verified on a Play+. A failed update can leave the unit unusable or cause data loss. For the original Play RT and K66, stay with emulation.

[Official downloads](https://polyend.com/downloads/play-plus-downloads/) · [Play+ manual, sections 11.3 and 11.4](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf) · [Build the private kit](https://github.com/Malakof/freeplay/blob/jam-c25-test.1/docs/DEVELOPING.md#play-first-hardware-test) · [Emulator results](https://github.com/Malakof/freeplay/blob/jam-c25-test.1/docs/jam-campagne.en.md#c25)

## Identify the kit

Use the local **PlayPlus-C25-Test1** folder. Keep the ZIP private and extract it on a computer only. The public release contains source and screenshots. The old 1.0.2 browser installer produces different firmware.

Run `shasum -a 256 -c SHA256SUMS` inside the extracted folder. Require both files to report OK. On Windows, run PowerShell `Get-FileHash -Algorithm SHA256 */Firmware/*.ppf | Format-List Path,Hash` and compare both hashes manually. Check the exact file names and SHA-256 digests below. If anything differs, stop. The included build report is `PlayPlus_FreePlay.md`. The `REVISION` file identifies the [firmware source](https://github.com/Malakof/freeplay/commit/a748d7898d50877047e2f302ca13b5e5da12af5a).

| Purpose and path | SHA-256 |
|---|---|
| Test · `Installation/Firmware/PlayPlus_FreePlay.ppf` | `98436079428247bd47ccf033d44a74f1a2b26045a2f64ba7cc38188428f61640` |
| Official recovery · `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

## Prepare recovery first

1. Confirm **Play+** and official **1.3.0** on the unit before this trial. Stop here for any other model or version. The fallback in this kit restores **1.3.0**.
2. Save your work. Back up the entire card, including projects and their working copies, on your computer. Put the original card aside. Test with disposable copies.
3. Prepare a separate recovery card with **only** the official `PlayPlus_v1.3.0.ppf` in the root `/Firmware` folder. Check the copy against the official digest above. With stable power, check that the unit lists this file in the firmware update menu. Back out without installing. Power down before switching cards. Keep this card separate and labelled. This check does not prove recovery.
4. Put disposable copies of a short sample and a factory project on a working test card. With an empty `/Firmware` folder, copy just `PlayPlus_FreePlay.ppf` into that folder. Verify the copied file against the test digest and eject safely. Never put both images on one card.

## Manual update

With the unit off, insert the test card. Power the Play+ from its adapter and open **Menu → Settings → Firmware → Update Firmware** and confirm the exact test file name before proceeding. Allow the update and restart to finish without touching the unit, disconnecting power or removing the card. **Never use Reset with the experimental file on the card.**

If progress appears stuck, keep power connected and leave the card in place. Photograph the display, note the elapsed time and contact Polyend support before interrupting the update. No safe timeout has been verified for this trial.

After boot, open **Settings → Firmware**. Highlight the second row without pressing it and photograph the screen. Expect **FreePlay Jam C25** and **1.3.0**. The full version is `1.3.0-FreePlay1.0.2-C25`. The build number alone does not identify this revision. If the label differs or the unit is unstable, stop testing.

Once the update and restart have finished and you have confirmed the version, power off normally. On a computer, remove only `PlayPlus_FreePlay.ppf` from the test card’s `/Firmware` folder. Confirm the folder is empty. Eject safely, reinsert the test card with the unit off and start the Play+ again. Keep the private kit on the computer and the official recovery card separate.

## First five minutes

1. Start at low volume using the power adapter, with no computer or external MIDI device attached. Open an empty project. Check Play, Stop and a restart with one short sample on step 1.
2. Use a disposable 16-step Sample row with one kick on step 1. A wrong Length gesture can reset notes or clear the row. Choose **Jam → Pulse Tools → Fill Mutate**. Leave Auto Fill off. Select the track and release the pads. Hold Shift and turn Track Length four clicks right. With Shift held, turn Filter until you see **Mutate seed 2**. During playback hold Shift and touch Chance without turning. On a fresh draft the emulator plays steps **1, 2, 3, 5 and 13** while held. Release Chance and listen for just step 1. **Shift + Fill deletes steps.**
3. Check a copy of a factory project. Missing Jam settings use neutral defaults. Save under a new name and reopen it. New saves may need Jam. If you see **Project chosen**, **Cache skipped** or **Settings unsaved**, preserve both copies before editing, saving, opening another project or choosing New. Read the [recovery notes](https://github.com/Malakof/freeplay/blob/jam-c25-test.1/docs/jam-j44.en.md#what-happens-at-restart).
4. On a spare Slice track, select slice 1. Return Home and hold a whole hit. Turn Sample Start one click right immediately. Expect TRIG and slice 1. Release, return Home and press Shift + Back once to restore the whole hit. Repeat with a deliberate touch and pause before turning. Report any difference between the two gestures. On a longer test, try [two held steps together](https://github.com/Malakof/freeplay/blob/jam-c25-test.1/docs/beat-slicer.md#edit-held-steps).
5. Add one track or effect at a time. Record audio glitches, stuck notes, display freezes or unexpected resets. Leave USB Grid and Accent Reply off until you have a dedicated receiver.

For a problem, send a photo or short video, the firmware label, tempo, active tracks, exact gestures, expected result and observed result. Include the Audio CPU reading if available. Capture the evidence before using Shift + Back, which can undo an edit. See [the report template](https://github.com/Malakof/freeplay/blob/jam-c25-test.1/docs/TESTING.md#send-a-test-report).

## Return to official firmware

With working menus, use the separate recovery card and Update Firmware to select the official image. If the unit fails to boot, follow section 11.4 of the Play+ manual with only the official image on the recovery card. Reset may select a file at random. Contact Polyend if recovery fails. Returning to official firmware does not restore edited projects.
