# Comparing synth variants on Play+

## J78 · Compare a draw with its original

Choose **Menu → Synths → your synth → Randomize**. Draw **Subtle**, **Medium** or **Wild**. Stop playback and release held notes. Select **Compare A-B** to return to **A / Original**. Select it again for **B / Variation**. Each selection edits the actual patch. Play each version, then stop before switching again. Save only the version you want. **Undo** restores A and ends the comparison.

Only the latest draw has a pair, shared across slots. Another draw, Init, Undo or a project reset retires it. There are no saved seeds or extra project files. If the second snapshot cannot fit in the reserved arena or the parameter list cannot be safely represented, Compare shows **No A/B pair**. Regular Randomize and Undo remain available.

**Patch changed / A/B off** means the current slot, patch identity or parameter values no longer match the expected version. Compare leaves the current values alone and drops the stale Undo record. **Check patch / A/B off** means the patch did not read back exactly after a switch. The pair and Undo are discarded in that case. Check the current sound before saving. Keep a separate copy of important patches. Ordinary Undo used directly after edits can still discard those edits.

The check compares the slot, patch and owner pointers, instrument, name hash, parameter metadata and every raw value. A replacement with identical identifiers and values, or an edit changed back, may be indistinguishable. Each setter takes its own edit lock. Switching the whole patch is not atomic. Avoid concurrent edits and automation. Hardware listening and timing checks are pending.

### Earlier repeatability probe

A host test starts from the same raw parameter values and sets the temporary generator seed in emulator memory. The same seed gave the same raw result after Undo on the default VAP and PERC patches. A second VAP seed produced a different result. Changing from VAP to PERC showed the patch change warning and left all PERC values alone. The parameter counts differ in this case. It does not isolate the name or address checks.

## J50 · Existing percussion voices

On the PERC patch the probe changes the Kick pitch and then the Tom body attack. Each change leaves the other voice's nine sound parameters alone. Returning the edited parameter to its raw value restores the whole 84-parameter record in this fixture. A Medium draw also moves the Kick and Tom Level controls. Match levels before listening. The test does not measure output peaks, save to storage or demonstrate a need for a new percussion engine.

## J30 · A single destination

Set Synth 1 to VAP. Choose **Menu → Synths → Synth 1 → LFO1 Filter Locks** while stopped. **LFO1 until Stop** arms one run. Choose the same action again to disarm early. This Play+ route is off in every newly opened project. It needs no new file settings.

1. Set LFO 1 to Square and its Depth to 50%. Choose a slow rate. Turn down the monitoring level.
2. On a bank 2 row routed to Synth 1, play a long note. Add several **Lock only** steps with knob 11’s top filter control set near the middle.
3. Arm the route and start playback. Each filter lock samples the current global LFO 1 and adds up to 12 controller units at half depth, 24 at full depth. Values stay within 0–127. Other steps, other controllers, other synths and external MIDI pass through. The filter holds between messages. Change the waveform and rate for a different pattern.

The stored lock stays intact. A new ordinary Synth 1 filter message takes over, even if it matches the last output. Stop or disarm returns the last affected lock to its written value only while it still owns the controller and the patch still matches. Opening Edit patch and Randomize edits end the route. Switching to a step patch ends the route and returns the last lock before the switch when its binding is still valid. LFO 1 itself remains shared. Changing its rate or depth also affects other existing routes. Avoid loading patches or changing models while armed. A replacement with identical slot identifiers and name may be indistinguishable.

The linked test `cfw/tests/test_j30_locks.py BUILD` exercises the action and message hook with simulated devices. Run `cfw/tests/vdev_plock_ports.py IMAGE --synth --lfo --menu` in a fresh Play+ emulator to trace the live lock packets. Hardware timing, manual controls outside the message path, and the musical result remain to be checked.

### Earlier direct setter experiment

The host checks five phases of the linked triangle oscillator, repeats the first and writes mapped values to VAP Cutoff through the patch setter. It then restores the original Cutoff unconditionally. A separate probe writes a fixed value of 0.23 and compares raw readback on the host before restoring the base. This comparison has no lock. A different intervening write retains its own value. A write equal to the last output remains ambiguous. The setter alone left the slot's modified flag clear in this fixture. Randomize during this preview captured the temporary Cutoff in the Undo record. Undo then returned to the previewed value.

That experiment explains why the route above uses internal controller messages and leaves the patch setter alone.

## Reproduce

Run `cfw/tests/vdev_j78_compare.py IMAGE` in the Play+ emulator with a fresh virtual boot copy matching that image. It drives Compare from the menu and checks raw parameter values and refusal messages. Use another clean copy for the earlier direct-call probes in `cfw/tests/vdev_j78_parent.py IMAGE`. The two original Play profiles have no internal synth patch interface.
