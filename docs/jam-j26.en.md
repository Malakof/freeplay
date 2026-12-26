# J26 · Fixed Sample

[Guide](../README.md) · [Progress](jam-campagne.en.md)

**For Play+ 1.3.0 and Play 1.6.0 (RT and K66).** Fixed Sample replaces the most common sound on a sample track while keeping hits that use other samples. New hits added with a pad can then follow the track’s most common sound. The J19 beta and J24M kit lack this feature.

[![Fixed Sample shortcut · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/fixed-shift.png)](../screens/jam/fixed-shift.png)

[![Fixed Sample · three changes, one exception · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/fixed-preview.png)](../screens/jam/fixed-preview.png)

## Change a snare and keep a clap

1. Load three samples in a project copy. On one track, put the snare from slot 1 on steps 1, 5 and 13 and the clap from slot 2 on step 9.
2. Touch **Sample** to open **SAMPLE / FOLDER** on this track. Hold **Shift**, press **FIXED** at the upper left and release **Shift**. The lower left key with **Shift** opens **BROWSER**.
3. Turn the encoder to the new snare in slot 3. It cycles through loaded samples in either direction and skips empty slots. **The preview is visual only.** It shows the name and waveform. Turning the encoder never auditions the selected sound and leaves the pattern untouched.
4. Check for **SAMPLE 3**, **CHANGE 3** and **KEEP 1**. The first number identifies the selected sample, the second counts hits to replace and the last counts hits already using a different sound.
5. Click the encoder to confirm. **Fixed Sample on** confirms activation and the page shows **FIXED / FOLDER**. Steps 1, 5 and 13 change sound. The clap, levels, pitches, microtiming and slice boundaries stay in place.
6. Return to the grid with **Back**. Tap the empty pad on step 15 without holding any other pad or **Shift**. The stored step uses the snare from slot 3. Check it during playback. The sound heard at the instant of the pad press still needs checking on hardware.

## How does it choose the sound?

The count covers the full track length in the displayed pattern, including pages beyond step 16. The earliest hit breaks a tie. If you choose the current most common sound, **CHANGE 0** lets you enable follow without rewriting steps.

**Matching hits will join** means some exceptions already use the selected sound. They stay untouched during this edit. They will belong to the same group on a later replacement. **Slice cuts stay** means existing cuts are retained. Check their positions on the new sample.

The project stores the on/off setting per track. Each time you create a hit with a pad, Fixed Sample looks for the most common sample among the other hits in the current pattern. The sound can therefore change after edits or a pattern switch. If no reference sample is available, the new hit keeps the instrument’s usual choice.

## Manual sample selection and follow

On the **Sample** page, **FIXED** without **Shift** means follow is active. The **Sample** knob retains its usual function. Hold a step and turn it to set an exception. Simply choosing another sound with the knob does not force the next empty pads to use it. Use **OFF** to return to manual selection for new hits.

- Follow applies only to a single tap on an empty step of the sample grid. Live recording, variations and multi-pad gestures fall outside this workflow.
- Fixed Sample does not process incoming MIDI messages or control MIDI tracks or Play+ synths.
- To copy the clap, hold its pad and press **Copy**. To paste, hold the destination pad and press **Shift + Copy**. Pasting keeps the copied sample and parameters. On an empty pad, the pasted hit stays active. On an occupied pad, the original control can switch the hit off on release even though its parameters remain. Check both pads after the gesture.

## Cancel or switch off

- **CANCEL** at the upper left or **Back** discards the preview and leaves follow as it was. A pad or another knob can close the preview and perform its usual action.
- **OFF** at the lower left in the preview disables follow without applying the choice or restoring previous sounds. To reach **OFF**, open **Sample**, then press **Shift + FIXED**.
- To undo the step replacements, press **Shift + Back** from home before any other edit. **Shift + Perform** redoes them. Follow stays active and picks up the most common sound among the restored steps. Use **OFF** to stop following.
- **Place a trig first** calls for an initial hit with a sample. If **Sample missing** or **Source changed** appears, check the sample and pattern, then reopen **FIXED**.

## Projects that used ERODE

Back up the card before opening an old project. Jam ignores the old ERODE values. They cannot turn on Fixed Sample or LFO trigger links. The first Fixed Sample or TRG edit reuses those eight bytes. CRUSH and the other settings are separate.

**Undo** restores the steps. Follow stays enabled after a replacement, even if you immediately undo it. To keep the restored steps with follow active, choose **File → Save Project As** with an unused name and reopen the copy. The original settings file can also be updated automatically. Keep your backup to recover the old ERODE values.

## Tests

The [ARM test](../cfw/tests/test_j26_fixed.py) covers cancellation, replacement with an exception and a new hit. The [legacy project test](../cfw/tests/vdev_j26_erode.py) constructs a 1,332-byte project settings file with eight populated ERODE values and uses a private virtual card with three silent samples. It checks Cancel, replacement, Undo, Redo and a second Undo, then saves a copy from the panel. Reopening on a clean virtual card checks both tracks over 64 steps each and all 2,376 bytes of Jam settings. The controls, project reload and musical results still need testing on hardware.
