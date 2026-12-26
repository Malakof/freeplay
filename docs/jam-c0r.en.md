# Vary at 0% and Redo

**C06 emulator build.** [C05](jam-j61.en.md) can still discard Redo on Save. On C06, a plain Save at 0% in the open Vary editor leaves your previous Redo available. This covers both the Amount and Type rows on the sample and MIDI banks.

## Try it on a copy

1. Enter a few steps with different pitches. Undo the last step with **Shift + Back**.
2. Select the track and touch Randomize. Use the bottom key and choose **Vary**. Check that the amount reads **0%**.
3. Press **Save**. You should see **Vary 0% - No edit**. Try again on the Amount row. Neither press prints a change.
4. Press **Back** and use **Shift + Perform** to redo the earlier step. Check that the step returns.

The percentage shown on the screen decides whether the amount is zero. A tiny remainder after turning down from 100% still counts as 0%. Raising the amount again lets you hear the same draw while the source and selection stay unchanged.

<p><a href="../screens/jam/j58-undo-step.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-undo-step.png" width="50%" align="top" alt="Undo removes the latest step" title="Undo the last Step On edit with Shift and Back. The note range now ends at E4. The next steps check whether that edit can still be restored."></a><a href="../screens/jam/j58-no-edit-type.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-no-edit-type.png" width="50%" align="top" alt="Vary refuses Save at zero on the Type row" title="With Vary selected on the lower row, a plain Save at 0% leaves the previous Undo history intact. No step should be held or latched."></a></p>
<p><a href="../screens/jam/j58-no-edit-amount.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-no-edit-amount.png" width="50%" align="top" alt="Vary refuses Save at zero on the Amount row" title="The upper row gives the same No edit message. This check covers a small remainder after turning down from a full preview."></a><a href="../screens/jam/j58-redo-step.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-redo-step.png" width="50%" align="top" alt="Redo restores the last Step On edit" title="Return home and use Shift and Perform to redo Step On. The highest pitch is F sharp 4 again. The test compares all sixteen rows with the original pattern."></a></p>

## Boundaries

<p><a href="../screens/jam/c06-applied.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-applied.png" width="50%" align="top" alt="Track 1 · Randomization applied" title="A second Save in the open Vary editor wrote the frozen pitches to the pattern and returned the amount to 0%. Shift and Back from home undo this edit. Save Project As keeps a separate copy."></a><a href="../screens/jam/c06-turn.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-turn.png" width="50%" align="top" alt="Track 1 · 1% after a refused Save" title="Save was refused at 0%. The clockwise click then raised the preview to 1% while the old message was still visible. Read the amount above. Return to zero before pressing Save to preserve Redo."></a></p>

The two screens show different outcomes. On the left, **Randomization applied** confirms a write from a positive amount. The amount has returned to zero. On the right, a clockwise click after a refused Save raised the preview to **1%**. The message describes the previous press and can linger briefly. Check the amount before pressing Save again. A new press at 1% can cost you Redo.

- Keep the Vary editor open for this check. **Back can leave Randomize active.** Save at home can still reach Randomize and clear Redo. To change to a session command, touch Note without turning it, go Back and check the confirmation. See [Save and Reset](jam-gestures.en.md).
- Holding an active step or latching one with Shift gives that selection priority. Fill, other Randomize types, positive amounts and a visible menu keep their usual commands. A positive amount that produces no edit can still consume history, including a refusal that says **Source changed**.
- Hold Shift **before** Save for the normal Reset gesture. If the editor has already refused Save at 0%, pressing Shift while Save is still down keeps the row selected, even when Shift is released first. A separate Shift tap after both keys are up still clears the selection.
- A press that wakes the screen only wakes it. Check the current page before pressing Save again.

**If a separate Shift tap stops clearing the selection**, the instrument may have missed the Save release. Release both keys. With no step held or latched, open Vary, check that it reads **0%**, then press and release Save once. A separate Shift tap can clear the selection again. Avoid this recovery from home, where Save can discard Redo or save the session. This case was reproduced by deliberately dropping the release in a test.

The [virtual panel checks](../cfw/tests/vdev_j58_return.py) compare the step data before Undo and after Redo. Physical key timing and release reliability still need verification on Play+, Play RT and Play K66.
