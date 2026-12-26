# FreePlay Jam · A01

[Guide](../README.md) · [Screenshots](screenshots.md) · [Results and limits in French](jam-campagne.fr.md#a01)

A01 groups the Jam controls, corrects note releases during chord inversions and protects project settings. Look for **FreePlay Jam A01** in **Settings → Firmware**. This [wave A](jam-roadmap.en.md) development build still needs hardware and listening tests.

<p>
<a href="../screens/jam/a01-version.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-version.png" width="49%" align="top" alt="Play+ · FreePlay Jam A01 in Settings" title="Play+ · FreePlay Jam A01 in Settings"></a><a href="../screens/jam/a01-jam.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-jam.png" width="49%" align="top" alt="A01 · Jam menu on Play+" title="A01 · Jam menu on Play+"></a>
</p>

## Find the playing track

1. In a copy of a project, place a short note on the first step of MIDI track 1. Choose Jack channel 1.
2. In **Jam**, set **Cycles** to **MIDI 1** and **Cycle 2** to **Soft**. Start playback. The note plays more softly the second time the playhead reaches step one.
3. Open **Jam** during playback and change **Cycle 2**. A short message shows the track, current pass and last observed output. For example, `M1 Turn 3 Jack 1` means MIDI track 1 is on its third pass. This can differ from the setting you just changed.
4. Press **Back** to return to the grid. Set **Cycles** to **Off** to hear the original. Set the edited passes back to **Base** to clear your choices.

The message is a snapshot taken when you turn the encoder. `--` means no output has been observed for this track. After changing the routing, wait for a new attack. **All MIDI** shows one track’s phase when exactly one MIDI track is selected. Otherwise each track keeps its own phase.

In **Line**, **Grid** follows the physical steps. In **Hits** or **Hits Mirror**, `Hit` shows the next attack in a counter of 210 positions. A chord counts as one attack. **Restart** indicates a pending reset, **Wait** means the first step has yet to play and **No effect** means all styles are **Base** or both **Groove** and **Phrase** are off. Set **Line** to **Off** to cancel. None of these settings rewrite steps.

<p>
<a href="../screens/jam/a01-turn.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-turn.png" width="49%" align="top" alt="Cycles · MIDI 1 on turn 3, Jack channel 1" title="Cycles · MIDI 1 on turn 3, Jack channel 1"></a><a href="../screens/jam/a01-hit.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-hit.png" width="49%" align="top" alt="Line · next hit 4 on MIDI 1, Jack channel 1" title="Line · next hit 4 on MIDI 1, Jack channel 1"></a>
</p>

## Release a pad during an inversion

An inversion can move a C up an octave while an earlier high C on that track still has a release pending. That release could cut the new note short. All four inversion styles defer that release only if the sequencer identifies the same row, output, channel and pitch. A live pad keeps its immediate release and release velocity. A different track also keeps its own release. **Stop** drains deferred releases.

The limit is three extra releases per moved voice. A full eight-input chord or an uncertain origin lets the release through. This includes chords with exactly eight notes. With Pulses, protection depends on the source step reported by the sequencer. An address outside the playing row also lets the release through and can cut a note short. On receivers that end every identical note on the first release, another track or a pad can still cut a note short. With Echo alone, the original note keeps its own release. For two overlapping identical echoes after Stop, the earlier ending carries the extra release. Use separate channels for independent lengths. [Step ARP limits](jam-j42.en.md)

## Recover settings

[Factory sets and older projects](jam-j44.en.md) use neutral defaults for missing settings. A01 keeps the existing format. A set that uses Jam features may require Jam to play back.

When the firmware cannot read a settings file, A01 avoids replacing an existing file with defaults. After a restart a different working copy remains available without overwriting recognised project settings.

- **To keep edits**, stop playback and use **Save Project As** with an unused name. Check the copy before leaving the project.
- **To recover saved settings**, explicitly reopen the original project. This can discard edits that exist only in the working copy.

**Settings unsaved** warns that the project settings file is protected. Saving to the same name does not unlock a rejected file. Power loss during a write can leave an incomplete file. Keep a separate backup of your originals. The working copy is replaceable and Undo cannot restore files on the card.

If the card fills up, an incomplete file can remain protected. Free some space and save under another name.

If **Save failed** appears, three consecutive writes have failed. Leave playback stopped. Jam retries every 1.5 seconds and issues the message once per series of failures. Reopen the copy to verify changes before relying on them.

**Use an unused name even after a read error.** If you choose an existing project, the stock firmware may replace its contents while Jam preserves its old settings. Once the recovered copy has been saved successfully, explicitly saving to a valid existing target may update it again.

[Prepare the private Play+ kit](jam-a01-install.en.md) · [Remaining hardware checks](TESTING.md)
