# Testing synth variants on Play+

The emulator calls the existing patch setter, Randomize and Undo functions directly. Only the model change uses the menu. Randomize has one Undo record. Undo can also discard changes you made after the draw. Keep a separate copy of a patch you want to retain.

## J78 · Repeat a variation

A host test starts from the same raw parameter values and sets the temporary generator seed in emulator memory. The same seed gave the same raw result after Undo on the default VAP and PERC patches. A second VAP seed produced a different result. Changing from VAP to PERC showed the patch change warning and left all PERC values alone. The parameter counts differ in this case. It does not isolate the name or address checks.

This test offers no pad bank or saved seeds. A name, parameter count and memory address are insufficient to recognise all replacements. A subsequent edit on the same patch was also withdrawn by Undo. Require a stronger identity and an explicit choice of which edits belong to the parent before allowing recall from pads.

## J50 · Existing percussion voices

On the PERC patch the probe changes the Kick pitch and then the Tom body attack. Each change leaves the other voice's nine sound parameters alone. Returning the edited parameter to its raw value restores the whole 84-parameter record in this fixture. A Medium draw also moves the Kick and Tom Level controls. Match levels before listening. The test does not measure output peaks, save to storage or demonstrate a need for a new percussion engine.

## J30 · A single destination

The host checks five phases of the linked triangle oscillator, repeats the first and writes mapped values to VAP Cutoff through the patch setter. It then restores the original Cutoff unconditionally. A separate probe writes a fixed value of 0.23 and compares raw readback on the host before restoring the base. This comparison has no lock. A different intervening write retains its own value. A write equal to the last output remains ambiguous. The setter alone left the slot's modified flag clear in this fixture. Randomize during this preview captured the temporary Cutoff in the Undo record. Undo then returned to the previewed value.

This is a manual bridge in the emulator. It has no connection to the step macro table or to a live clock. Check real macro ownership, equal-value locks, patch switching, controller edits, saves during modulation, synth-only timing and overrun counts before integrating a route.

## Reproduce

Run `cfw/tests/vdev_j78_parent.py IMAGE` in the existing Play+ emulator environment with a fresh virtual boot copy matching that image. This test edits only the blank virtual project. The two original Play profiles have no internal synth patch interface, so only their existing sample modulation checks apply. No firmware, front panel or project layout changes are part of this test.
