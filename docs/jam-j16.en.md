# J16 · Neighbour conditions and momentary Fill

[Français](jam-j16.fr.md) · [Jam menu](jam-j11.en.md)

Put a kick at 50% probability on track 1 and a snare one step later on track 2. Hold the snare step, hold **Shift** and turn **Chance**. Touch the knob with the same keys held to read the condition.

| Setting | When the step can pass |
|---|---|
| Gate Off | No additional condition |
| NEI | The last decision on the previous track in this bank passed |
| Not NEI | That decision failed |
| Fill held | **Shift + Chance touch** is held on the grid |
| No Fill | The momentary Fill is released |

During playback, hold **Shift** then touch **Chance** without turning or holding a step. You can release Shift. Release Chance to return to normal playing. This gesture writes no steps. Only the Fill choices appear on the first track of each bank. A neighbour condition pasted there is ignored.

Rests retain the last decision. On startup, Stop or pattern change, neither neighbour condition passes until a first decision arrives. Simultaneous steps follow sequencer order. Offset the reply by a step to make the order unambiguous. The test tracks a playback decision, independent of the neighbour’s audible level.

This condition gates the primary Chance. A rejected step skips its normal Chance counter. Random actions may keep the hit. The gate uses the storage for pairs 2 and 3. The editor refuses to overwrite those pairs. Remove the gate before adding those pairs or making a lock-only step. **Shift + Back** undoes the last edit.

**Tip.** To edit a condition after making a step lock-only, first toggle the step back to normal. The condition survives the toggle. Editing an extra pair skips steps that already have a J16 condition. To adjust the secondary Chance setting without starting Fill, touch the knob before pressing Shift.

## Virtual Play+ screens

| NEI | Momentary Fill |
|---|---|
| [![NEI](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png) | [![Momentary Fill](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/fill-held.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/fill-held.png) |
