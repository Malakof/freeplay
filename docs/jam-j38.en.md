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

## Can I reach a second set of controls?

**Send CC** adds a live bank on the same Jack or USB channel. A click sends one value without changing the project's eight controller assignments. Start with the receiver's volume down and check its MIDI chart. CC80–83 and CC102–105 can mean different things on different instruments.

1. Play a note on the intended port first so FreePlay can identify its driver. Stop if you want to hear the result in isolation.
2. Open **Menu → MIDI → CC Mapping → channel → Send CC**. Click **Control**, turn to a number, then click to leave the selector. No controller message goes out while browsing.
3. Click one of **Send 0**, **Send 16**, **Send 32**, **Send 48**, **Send 64**, **Send 80**, **Send 96**, **Send 112** or **Send 127**. The message names the port, channel, controller and queued value. Check the receiver for the actual result.
4. To restore an earlier value, send it again if available or adjust the receiver. **Back** leaves the page. Check the controller each time. A different channel starts at CC80.

**In CC Mapping** means the chosen number already belongs to one of this channel's eight slots. Pick another number. **Busy or port unseen** means no new message was accepted. Wait for the next audio block or play a note on that port before retrying. Opening a project clears a pending message. Send CC creates no step locks, sends no audition note and does not change saved presets. It does not record, read back or restore the receiver's previous value.

The [linked test](../cfw/tests/test_j38_live.py) exercises the menu callbacks and records calls at stubbed Jack and USB drivers in both discovery orders. Check actual controller reception on the instrument.

### Using the mapped knobs

Each MIDI channel on each port has eight slots. **Load Preset** replaces assignments on that channel. Swapping two different numbers redirects both locked values. Leaving a slot blank in a preset keeps its current assignment. Assigning two slots to the same number can send two different values to the same controller. Use **Preview CC** to compare without applying the change.

If your receiver can route two channels to the same sound, prepare one track per channel and set up each mapping before adding locks. On the stopped MIDI grid, tap the rightmost pad of the selected track to deselect it. Then tap the rightmost pad of the other track. Check that only the intended track is selected before turning a knob. Tapping the new track first can leave both selected and edit both sets of locks.

**A knob edit can send a note while stopped.** In a virtual test, selecting a track was silent. Adding a lock on a held pad triggered an audition. Turning Filter on one selected track with a lock-only step sent every locked CC twice, followed by Note On and Note Off. With no track selected and the keyboard at its default, the same turn sent CC74 at 0 and a note on Play RT and K66. That value can close the receiver’s filter. We saw no Jack or USB message for that turn on Play+. Other device settings can change this result. For silent editing, stop playback and let notes end before disconnecting the receiver. Internal synths can still sound.

The [bank test](../cfw/tests/vdev_j38_banks.py) compares messages at the Jack and USB drivers with the stored lock values. It sets up the mappings and first-step locks in virtual memory and flips the trigger bit there to reactivate a step. The [audition test](../cfw/tests/vdev_j38_audition.py) starts on an empty step and checks stopped edits separately from playback. Both use the firmware’s input handlers and audio blocks directly. Physical controls, timing and synth response still need checking.

## C11 checks

[Source and package identifiers](jam-campagne.en.md#c11) · [Play+ kit](jam-c11-install.en.md)

The [linked preview test](../cfw/tests/test_j38_preview.py) checked 52 choices on 32 channels per profile. The [panel test](../cfw/tests/vdev_j38_preview.py) checked a failed Save, a successful retry and a return to Preview. The [file tests](../cfw/tests/vdev_j38_store.py) use virtual storage. Include `--write-faults` for the two write-failure cases.

Check the message before it disappears. It can cover the bottom entry in the list. When listening through an instrument, stop playback before loading the mapping. Muting the virtual track did not suppress the tested controller messages.
