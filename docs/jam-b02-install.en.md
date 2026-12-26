# Play+ · B02 local development kit

**Do not install on the device.** Board qualification is pending. Hardware and musical validation are pending. Keep the folder and ZIP on your computer. Do not copy any files to a microSD card or start an update or Reset, even if the build report describes these operations.

This private kit targets the **Polyend Play+ 1.3.0** only. It is incompatible with both original Play boards. The experimental version `1.3.0-FreePlay1.0.2-B02` is separate from the [public J19 beta](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). The second row in Settings → Firmware shows FreePlay Jam B02 and base version 1.3.0. This version covers Jam controls, note releases and project protection. Identify each file by its digest.

**B02 limitation.** During playback, a P-Lock with **Action 1 → Rnd Note** can trigger a note and send its control twice. On the MIDI bench with **Chance 1 → Always**, setting this step to **Play Step** sent the controller once and kept the note silent. For a fixed value, clear random actions on the other pairs as well.

## Verify both images on your computer

On macOS, run this command from the local `PlayPlus-B02` folder.

```sh
shasum -a 256 -c SHA256SUMS
```

Both lines should show `OK`. To compare the digests directly, open `SHA256SUMS` and check both entries against this table. Stop if a file is missing or a digest differs.

| Purpose | Path in the kit | SHA-256 |
|---|---|---|
| B02 development | `Installation/Firmware/PlayPlus_FreePlay.ppf` | `b1b443fd770a5ede838f10bdadd9f41c36ce709d27e5de23c4b9a543a823686c` |
| Official 1.3.0 recovery | `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the images in separate folders. The official file is the 1.3.0 base. It contains neither your projects nor a backup of your installed version. Keep the official file for your current version as well if it differs. Do not publish the PPF files or the archive.

`REVISION` identifies the source revision. `PlayPlus_FreePlay.md` describes image changes and build checks. The `Licences` folder includes attributions. New kits include these instructions in `READ-FIRST.md`. Older archives may also contain a French copy in `LIRE-AVANT.md`.

## Outstanding checks

**Auto Fill** is off when opening a project. In emulation, choose a reference track in Jam while stopped, on variation one at 1/1 speed. Set Fill held and No Fill on different steps. Check passes 3, 4 and 5 separately. Hold Shift and touch Chance to add a manual Fill. Change the reference while playing, then check the next start after a full stop. A single track on a different variation or speed can leave only manual Fill available. Set Auto Fill to Off to cancel.

Use the following notes to examine the build in emulation. Use project copies and a fresh virtual card for each image and suite.

- [On Fill](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j20.en.md) and [Hits Mirror](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j21.en.md) use **Shift + touching Chance**. Check the return on the next step, phase and long note releases. **Shift + Move left** cancels the Pulses preview.
- [Follow and Fill Follow](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j22.en.md) use the latest unpinned playable step. Check that one touch of Repeat confirms a single copy to an empty variation and that **Shift + Back** undoes it.
- [LFO](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j23.en.md) offers **POL → Bi / Uni**. Compare positive and negative amounts and check project recall. [Jam palettes](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j24.en.md) are temporary. Readability on physical LEDs remains unverified.
- [Audio CPU](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-audio-cpu.en.md) distinguishes average and peak load, overruns and rejected echo repeats. **Off** disables measurement. Emulation cannot measure physical audio timing or Jack and USB output saturation.
- [Shuffle](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j25.en.md) redistributes slices without moving hits. Audition a short loop before Play. **Shift + Back** in the Slicer undoes the last cut edit. From Home it undoes placement or Shuffle.
- [Fixed Sample](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j26.en.md) shows the affected steps before confirmation. Check that an exception keeps its sample, then add a hit on an empty step and check which sample it stores. With [LFO TRG](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j27.en.md), verify that retriggering a kick filter leaves the bass alone. Measure the load before drawing conclusions about audio headroom.

The specific [Step ARP #2](https://github.com/Malakof/freeplay/issues/2) case passes on all three emulated profiles. Check an Up 2 Oct step after a long chord on the same track. With two tracks sharing one channel, independent release still takes priority. Hold a step and check that the Slicer refuses both Shuffle and cut undo. Hardware boot, recovery, saves, MIDI throughput and listening tests are outstanding. Digests identify files and cannot guarantee safe installation.

With B02, open a copy of a factory set after enabling Line, Cycles and Pulse Tools in another project. Verify that the original pattern plays. A settings file that opens but fails validation should remain intact even after editing. If **Settings unsaved** appears, save under a fresh name and verify the copy by reopening it. Keep the originals separate. Earlier firmware can overwrite settings it does not recognise.

In a future authorised session, use a working copy and check the following.

- Compare a long chord followed by an inversion on one track with two tracks and a live pad sharing a channel. Check Jack, USB and synth releases. Record the receiver model and how it treats overlapping notes at the same pitch.
- Change Cycle 2 and Phrase during playback. Check legibility and the displayed output. Return with Back, then check pad releases and Stop.
- Start a blank project next to a copy named Project. Check neutral settings, preservation of both originals and reopening under a new name after restart. Simulate write failures only on the virtual bench.

Test only on copies. Keep stack, load and throughput observations separate from listening impressions.

## Vary, Cycles and Auto Fill

- On the virtual bench, select one track with several pitches. Compare the last Randomize type at 0% and 100%. Keep a copy of the set. Even Save at zero can discard Redo for a previous edit.
- After marking the pattern with Save at home, check for **Session saved**. After Vary, leave the page, touch Note without turning, then Back and Shift + Save. Check for **Session recalled** and compare all 16 rows. **Randomization reset** alone keeps the written pitches.
- Verify note lengths and releases on a repeated first step, including keyboard input with Live Rec. With 15 and 16 steps, each track’s fourth pass can differ from the fourth pass of the Fill reference. Test brief stops and external transport again.
