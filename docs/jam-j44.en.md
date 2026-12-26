# J44 · Open an older project or factory set

[Guide](../README.md) · [Step ARP and Slicer](jam-j42.en.md) · [Progress](jam-campagne.en.md)

For Play+ 1.3.0 and Play 1.6.0 (RT and K66). Check the kit digest on your computer. The narrow **Settings → Firmware** row can clip the build suffix.

[![Virtual Play+ · Settings unsaved after opening an unsupported file](https://cdn.jsdelivr.net/gh/Malakof/freeplay@003c82833e021fd79a99c634f5fa9edcda63a071/screens/jam/j44-settings-unsaved.png)](../screens/jam/j44-settings-unsaved.png)

## Switch projects

1. Back up the entire card and work on a copy. Stop playback and release the pads. **Undo cannot take you back to the previous project.**
2. In **File → Open Project**, open an older project or factory set. Jam loads recognised settings and fills missing fields with defaults. Without a Jam settings file, the project starts with no added Jam modulation or MIDI effects.
3. Check the tracks and samples before playing. To keep a variation, choose **File → Save Project As** and give it a new, unused name. This command keeps the current settings active while making the copy.

| What changes | When you open another project |
|---|---|
| Project settings | LFO mappings, slice boundaries, Fixed Sample and TRG come from the opened project when those settings are present and recognised. |
| Live performance | ARP Latch, Cycles, Line and Pulse Tools return to Off. The current Fill and MIDI loop end. Steps already written stay with their project. |
| Session preferences | The LED palette, Random Steps, Gate Pattern and Vel Pattern stay available during the session. Check Groove and Phrase values before enabling Line again. |

## What happens at restart?

<p><a href="../screens/jam/j44-project-chosen.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0213933f81601df7140ff889669f477a263e9b0f/screens/jam/j44-project-chosen.png" width="50%" align="top" alt="Project chosen at a cold start" title="Archive has two different sets of Jam settings. The saved project uses the newer layout. An older working copy can still contain recent edits, so back up both files before changing anything."></a><a href="../screens/jam/j44-cache-skipped.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0213933f81601df7140ff889669f477a263e9b0f/screens/jam/j44-cache-skipped.png" width="50%" align="top" alt="Cache skipped during a slow startup" title="The workspace arrived at least 30 seconds after startup in this test. Jam kept the working copy untouched and loaded the saved settings. Back up the card before any edit, Save, Open or New."></a></p>

The instrument resumes its working pattern. Jam checks its own settings separately. The saved project uses `/Projects/cfwMod.<name>`. The working copy uses `/workspace/cfwMod` and must match the name.

- **Cache skipped** means the first named workspace arrived at least 30 seconds after startup. Jam leaves the working copy untouched while idle. It uses saved settings when available or defaults otherwise. Before the 30-second cutoff an unreadable or rejected working copy can also be skipped silently. Back up the card before any edit, Save, Open or New if you need that copy.
- **Project chosen** means that the working copy uses an older format and its settings differ from a valid, newer-format project. Jam loads the project settings. Both files stay untouched while idle. The older format can still hold recent edits made after a downgrade. **Back up the card on a computer before editing, saving, opening another project or choosing New.** Any of those actions can replace the working copy. Save As exports the active project settings. It cannot recover the rejected copy.
- **Same format or newer working format.** If the settings differ, Jam keeps the working edits live and protects the saved project. Use **Save Project As** with an unused name to keep those edits, then **Open Project** on the original to hear its saved settings.
- **Matching settings.** Editing the saved project works as usual, even when two layouts become identical after conversion.

Jam can compare format generations but cannot determine the save dates. J19 and current Jam share the same format. A copy already converted by an earlier release has lost its old signature. Check the sounds and steps together before performing.

## If you see “Settings unsaved”

[Write protection](jam-a01.en.md) also covers incomplete, empty, unrecognised or unreadable project files. A read error can look like an absent file. Jam may try to create a file only if no file exists at that path. A working copy that cannot be compared to its project retains its format while idle so a later restart can try again.

An older workspace can point to the root of the card. Jam looks for its working settings only in the first 30 seconds. When that copy is missing, unreadable or outside the startup window, Jam still opens the saved settings if it can verify the named project folder. If it cannot verify the folder, the first Save can only create a new settings file. An existing file stays intact. The unsaved default **Project** at the root remains separate from a saved project of that name until you explicitly open or save it.

At startup, **Settings unsaved** can hide **Cache skipped**. If the working copy may contain edits you need, back up the card before any change, including **Save Project As**. Saving a new copy replaces the working copy with the active settings.

Stop playback. Keep the project open, use **Save Project As** with a short, unused name before Open or New, and reopen the new copy to check the settings. Changing only the case is insufficient. The copy contains the live settings. If the warning returns, keep the originals and check the card on a computer.

## Compatibility limits

Opening a project can create a Jam settings file alongside the project folders. Opening or restarting can also upgrade a recognised older file without an edit. For example, if an old working copy and a current project contain the same settings, the values stay the same but the working copy can be rewritten in the current format. Keep a copy of the original card.

The name determines the file path `/Projects/cfwMod.<name>`. Two projects with the same name can share settings. Only the first 31 bytes of the name go into the path and separators become underscores. Jam may update a recognised prefix in place while leaving trailing bytes intact. The workspace is a replaceable cache. No recovery rule guarantees protection from a card failure.

Compatibility was checked **from older formats into Jam**. J19 and earlier versions may ignore recent settings or overwrite a future format. To go back, use your pre-test backup on a separate card.

The [in-memory ARM test](../cfw/tests/test_j44_sets.py) passed on all three profiles for 11 project settings formats and 10 workspace formats. The old two-LFO format loads from the project file only. The [simulated in-memory restart test](../cfw/tests/test_j44_recovery.py) pairs all 11 project formats with all 10 workspace formats and checks a read failure followed by another restart. On the original J44 build, the [factory project test](../cfw/tests/vdev_factory_projects.py) opened 27 demos on virtual Play+ and the 18 shared demos on each virtual Play. Project folders, patterns, variations and samples passed the integrity checks. The firmware updated some workspace copies of `settings`. See [results and limits](jam-campagne.en.md#j44a). Sound and hardware behaviour are unverified.
