# J19 · Preparing the Play+ and the official recovery image

[Français](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19-install.fr.md) · [Polyend Play+](https://polyend.com/downloads/play-plus-downloads/) · [Manual 1.3, sections 11.3 and 11.4](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf)

**Experimental image for Play+ only.** Built on official firmware 1.3.0. Offline checks and virtual boot leave the physical updater, on-device audio timing and emergency recovery untested. The device could become unusable and data could be lost. The upstream FreePlay installer produces a different build.

Build this local kit on a computer from your own files. The repository provides [build instructions and results](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.en.md). Review the [CPU limits](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.en.md#cpu) as well. The archive has two images for separate purposes. **Never extract it directly onto the card.**

Play+ J19 test image · SHA-256 `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94`

## Before testing

1. Check the model on the unit, its installed version and the availability of the matching official recovery file. Keep your current official version as well if different. The included fallback restores 1.3.0.
2. Save the song, back up the entire microSD to a computer and use a copy of the card with a test project. Keep the originals separate.
3. In the local PlayPlus-J19 folder run `shasum -a 256 -c SHA256SUMS`. Stop on any mismatch. The test image is `Installation/Firmware/PlayPlus_FreePlay.ppf`. The recovery file is `Retour/Firmware/PlayPlus_v1.3.0.ppf`.
4. Prepare recovery first. The manual says Reset picks a file at random. To make this predictable, set aside a recovery card with only the official file in `/Firmware`. Never press Reset with the experimental image on the card.

## Deliberate installation

Start with an empty **Firmware** folder at the root of the test card. Copy only the test file, keeping its name. Check the copy with SHA-256 and eject safely. Insert the card, use stable power and open **Menu → Settings → Firmware → Update Firmware**. Check the file name before confirming. Allow the device to restart without removing the card or cutting power.

Check **Menu → Jam → Pulse Tools**. The display can truncate `1.3.0-FreePlay1.0.2-J19`. Identify the file by its SHA-256 digest. At low volume, start with an empty project, then try Stop during a note, Grid/Hits and cancelling Pulses. Save and reload a test copy. Stop testing if audio breaks up, a note sticks or the menu is missing.

**MIDI check.** Stop a long step with ARP and play one octave lower on the same channel. Listen to the +12 repeat, then try a two-octave arpeggio without Echo. A fresh attack at the original pitch cancels protection. If in doubt, change channels or let the old gate expire. [Details and limits](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.en.md#midi).

**During playback.** With two overlapping chords on the same track, Step ARP “Up 2 Oct” can still shorten the upper note. Shorten the first chord or separate the channels. [Issue details](https://github.com/Malakof/freeplay/issues/2).

## Recovery

If menus work, use Update Firmware with the official file. If the Play+ fails to boot, prepare the recovery card with the official file alone, insert it and follow section 11.4 of the manual. The recessed Reset button is next to USB. Keep power connected throughout installation. Contact Polyend if recovery fails. Restoring firmware does not restore edited projects.
