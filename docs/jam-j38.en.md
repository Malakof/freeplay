# Check the controller numbers before loading a preset

<p><a href="../screens/jam/j38-menu.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-menu.png" width="25%" align="top" alt="CC Mapping · Preview CC" title="Select a MIDI channel and open Preview CC below Load Preset and Save Preset. This extra menu lets you check the controller numbers without sending MIDI."></a><a href="../screens/jam/j38-current.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-current.png" width="25%" align="top" alt="Preview CC · Current" title="Current lists the eight controller numbers assigned to this channel. The test deliberately sets all eight to 127 to show the longest possible message."></a><a href="../screens/jam/j38-user.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-user.png" width="25%" align="top" alt="Preview CC · saved user preset" title="A test user slot contains the numbers 56 through 63. Preview reads them without changing the mapping. Press Back to return and use Load Preset separately to change it."></a><a href="../screens/jam/j38-preset.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@5329de59e03391d1177b67b53478f9c371df3bd5/screens/jam/j38-preset.png" width="25%" align="top" alt="Preview CC · factory preset" title="A factory preset shows the eight controller numbers that would apply if loaded. A locked step keeps its slot and can send to a different controller after a remap."></a></p>

**Preview CC** lets you compare the eight MIDI controllers assigned to a channel with the numbers a preset would use.

1. Open **Menu → MIDI → CC Mapping**. Select a Jack or USB channel.
2. Scroll past **Load Preset** and **Save Preset** to **Preview CC**.
3. Click **Current** to see the channel's eight CC numbers. Click a saved user preset or a factory model to see the result of loading it. You stay in the list. Click again to repeat the message. On the last row, wait for the message to clear to see the model name again.
4. Press **Back** to leave the list. Use **Load Preset** separately if you want to make the change.

Read the numbers from left to right in the following slot order.

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| Cutoff | Resonance | Sample Attack | Sample Decay | Reverb Send | Delay Send | Overdrive | Bit Depth |

Each number identifies a controller from 0 to 127. Where a preset skips a slot, the preview shows the channel's current assignment. A dash means that slot would still have no valid number.

Previewing sends no MIDI and writes nothing to the project or card. If an expected user preset is missing, check the card before saving. A failed read can leave the user list empty. See [Saving a CC preset](jam-j38-save.en.md) for advice on card errors.

**Stop playback before loading a different mapping.** A step with locked values still uses the same eight slots. The new numbers can redirect those values to other controllers. The C05 virtual player sent those messages even with the track muted.

This trial keeps eight assignments per channel. A shortcut for switching banks while keeping existing locks on their original controller numbers remains under study.

## C11 checks

[Source and package identifiers](jam-campagne.en.md#c11) · [Play+ kit](jam-c11-install.en.md)

The [linked preview test](../cfw/tests/test_j38_preview.py) checked 52 choices on 32 channels per profile. The [panel test](../cfw/tests/vdev_j38_preview.py) checked a failed Save, a successful retry and a return to Preview. The [file tests](../cfw/tests/vdev_j38_store.py) use virtual storage. Include `--write-faults` for the two write-failure cases.

Check the message before it disappears. It can cover the bottom entry in the list. When listening through an instrument, stop playback before loading the mapping. Muting the virtual track did not suppress the tested controller messages.
