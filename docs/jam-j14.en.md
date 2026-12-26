# J14 · Cycles

[Français](jam-j14.fr.md) · [Jam menu](jam-j11.en.md)

To vary a bass line without copying steps, open **Menu → Jam → Cycles** and select **MIDI 1** to **MIDI 8** or **All MIDI**. Set **Cycle 1** through **Cycle 4**. Try **Base → Short → Base → Long Loud**. The fourth pass accents and extends each note. The fifth returns to the starting phrase.

| Setting | Playback |
| --- | --- |
| Base | Step values after variations |
| Short / Long | Half or double the gate, within 1–3,840 ticks for regular lengths |
| Soft / Loud | Subtract or add 24 velocity units, within 1–127 |
| Short Soft / Long Loud / Short Loud / Long Soft | Both changes together |

Each track advances when it reaches its first step, even a rest. Tracks of 15 and 16 steps drift apart naturally. Stop, pattern and target changes reset the phase. With random playback, every visit to the first step counts. **Off** at startup. Settings last for the session and leave steps intact. CC modulation is outside this version.

**[B02 trial](jam-b02.en.md).** Each visit to step one counts once, even if Live Rec suppresses the programmed hit. Repeat keeps the group’s style. A live key does not advance the count. A mode that revisits step one can change styles several times before the end of the track. This test covers gates and velocities. The degree styles proposed in J52 are still under study.

**J14 limitation in A01 and B01.** Repeat on the first step advances Cycles on every repeat. Gate or velocity can change within the group. To keep one style per pass, put Repeat on a different step. B01 counts automatic Fill separately. [Measurements in French](jam-campagne.fr.md#sortie-de-la-vague-a).

**A01 (J43a).** When you change a Cycles setting, `Turn 2` means the track is on its second pass. `Restart` signals a pending reset, for example after changing the target. `Wait` means the track is waiting for its first step. With all four styles set to **Base**, the message reads `No effect`. With the target set to **Off**, it reads `Cycles Off`. [Read the track and output](jam-j43.en.md)

On Play+, the eight MIDI bank tracks include internal synths. During a live pattern change, if the first step has already played when the new pattern is detected, the track stays in Base until the next first step.

On repeated notes, **Long** can put a release on the next attack. Shorten the original gate if the note is cut off. With a chain of single-pass patterns, each pattern change can prevent the next cycle from starting.

Separate design and test notes in French · [J52](slices/j52.fr.md)


**When recording from the keyboard**, turn Cycles off to hear the same dynamics on replay. A Loud accent on an empty step can sound without being written. On an occupied step the MIDI 1 key can borrow an accent from MIDI 2 without changing channels. A unison with the grid can end and retrigger the held note. [Keyboard observations in French](jam-campagne.fr.md#b2l)
