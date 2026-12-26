# Saving a CC preset

<p><a href="../screens/jam/j38-refused.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-refused.png" width="50%" align="top" alt="Save Preset · card error" title="An emulated read failure prevented a safe update. Check the file on a computer before trying again. An error after a write can also leave incomplete data."></a><a href="../screens/jam/j38-saved.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-saved.png" width="50%" align="top" alt="Save Preset · User 8 saved" title="After restoring normal card access, the emulator wrote User 8 and checked the other seven slots. Choosing an occupied slot replaces it without an extra confirmation."></a></p>

Open **Menu → MIDI → CC Mapping**, select a Jack or USB channel and choose **Save Preset**. Pick a slot from **User 1** through **User 8**. **Selecting an occupied slot replaces that preset immediately, without confirmation.** A successful save confirms the slot by name. These presets are shared across projects.

If you see **Card error: check file**, check the card and the preset file before trying again. An error during a write or close can damage the preset file or leave it unavailable for another save in the same session. Keep a backup of `/Projects/cfwCC`.

Save checks the preset file when you select the slot. A complete record with the expected format allows an update in place. If the file cannot be opened for reading, the firmware can create a new file only when the path is unused. It refuses to overwrite an empty, short or unrecognised record. There is no automatic repair.

## Recovering from a failed first save

If the first save fails after creating the file, it may leave a zero-byte file. Repeating Save will keep refusing this file.

1. Stop playback and shut down the player before removing the card.
2. On a computer, back up the card and check the exact size of `/Projects/cfwCC`.
3. If it is **zero bytes**, rename it to an unused name such as `cfwCC.empty`. Restore a known good backup as `cfwCC` if you have one. Otherwise, the next successful Save can create an empty bank with the chosen slot filled.
4. If the file contains data, keep it for recovery. Check the card and restore a verified backup before saving again.

The update writes in place. A power loss or a change of card during a save can damage all eight presets.

A readable header does not guarantee that the assignments are intact. The preset check uses the file length and signature. A damaged slot can pass both checks. After a failed close, the emulator could no longer reopen the file on the next attempt. This can prevent Save and hide user entries from Load and Preview for the session. Stop making changes, preserve a copy of the file and verify it before retrying.
