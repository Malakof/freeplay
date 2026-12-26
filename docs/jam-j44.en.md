# J44a · Open an older project or factory set

[Français](jam-j44.fr.md) · [Guide](../README.md) · [Step ARP and Slicer](jam-j42.en.md) · [Progress in French](jam-campagne.fr.md)

**Prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** The version string ends in **J44**, but the narrow **Settings → Firmware** row clips the suffix. Verify the kit digest on your computer. This candidate includes the J42a changes. The [public J19 beta](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) is unchanged.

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

## If you see “Settings unsaved”

**[Additional protection in A01](jam-a01.en.md).** The warning can also indicate that an existing file could not be opened, creation failed or the working copy differed from the saved project on restart. Empty files have the same protection as incomplete files. To keep the working copy, choose an unused name. Changing only the case is insufficient. To recover the saved settings, reopen the original project.

In J44a the warning means that Jam opened the project settings file but could not validate it. It may be incomplete, contain an invalid value or use an unknown format. J44a avoids overwriting this file even after an edit. **New settings are therefore not saved under that name.**

- Stop playback and keep the project open. Use **Save Project As** with a short, unused name. Check the settings you want to keep. The copy uses the values in memory. It cannot repair the rejected file.
- Let the save finish while stopped, then reopen the copy to verify its settings. If the warning returns, keep the originals and check the card on a computer.
- At startup a valid workspace copy with the same name may load from `/workspace/cfwMod`. That copy can be overwritten. Restarting cannot guarantee recovery.

## Compatibility limits

Opening a project can create a Jam settings file alongside the project folders or upgrade a recognised older file, even without editing. Keep a copy of the original card.

The name determines the file path `/Projects/cfwMod.<name>`. Two projects with the same name can share settings. Only the first 31 bytes of the name go into the path and separators become underscores. The original J44a protection applies to files that Jam opens and rejects. It does not cover every card error or an unknown extension after a recognised section.

Compatibility was checked **from older formats into Jam**. J19 and earlier versions may ignore recent settings or overwrite a future format. To go back, use your pre-test backup on a separate card.

The [in-memory ARM test](../cfw/tests/test_j44_sets.py) passed on all three profiles for 11 project settings formats and 10 workspace formats. The old two-LFO format loads from the project file only. The [factory project test](../cfw/tests/vdev_factory_projects.py) opened 27 demos on virtual Play+ and the 18 shared demos on each virtual Play. Project folders, patterns, variations and samples passed the integrity checks. The firmware updated some workspace copies of `settings`. See [results and limits in French](jam-campagne.fr.md#j44a). Sound and hardware behaviour are unverified.
