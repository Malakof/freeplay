# Vary, Save and Redo

**C22 emulator build.** Press **Save** while Vary is open to write the pitches you hear. If [Vary Run](jam-j60.en.md) is active, the first press freezes it. Release Save and press again to write. A successful write resets the amount and ends [A/B comparison](jam-j79.en.md).

**Back** stops Vary without writing your preview. The amount returns to **0%** and the selection stays in place. Raise the amount again on the same source to get the same draw. At Home, **Save** stores a pattern reference (**Session saved**) and **Shift + Save** recalls it (**Session recalled**). To keep a project on disk, use **Save Project As**.

**If your finger is still on Randomize when you press Back**, lift it before using the session commands. If you see **Release Randomize**, lift your finger, release Save and press Save again at Home. Turning Randomize before you lift your finger reopens Vary. Check which page is showing before you save.

## Try it on a copy

1. Enter a few steps with different pitches. Undo the last step with **Shift + Back**.
2. Select the track and touch Randomize. Use the bottom key and choose **Vary**. Check that the amount reads **0%**.
3. Press **Save**. You should see **Vary 0% - No edit**. Try again on the Amount row. Neither press prints a change.
4. Press **Back** and use **Shift + Perform** to redo the earlier step. Check that the step returns.

Try the same check with three notes left after Undo. Raise the amount to **1%** and press **Save** twice. This small draw leaves every pitch unchanged. Each press should show **Vary no edit**. Return home and redo the earlier step.

The percentage shown on the screen decides whether the amount is zero. A tiny remainder after turning down from 100% still counts as 0%. Raising the amount again lets you hear the same draw while the source and selection stay unchanged.

<p><a href="../screens/jam/j58-undo-step.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-undo-step.png" width="50%" align="top" alt="Undo removes the latest step" title="Undo the last Step On edit with Shift and Back. The note range now ends at E4. The next steps check whether that edit can still be restored."></a><a href="../screens/jam/j58-no-edit-type.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-no-edit-type.png" width="50%" align="top" alt="Vary refuses Save at zero on the Type row" title="With Vary selected on the lower row, a plain Save at 0% leaves the previous Undo history intact. No step should be held or latched."></a></p>
<p><a href="../screens/jam/j58-no-edit-amount.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-no-edit-amount.png" width="50%" align="top" alt="Vary refuses Save at zero on the Amount row" title="The upper row gives the same No edit message. This check covers a small remainder after turning down from a full preview."></a><a href="../screens/jam/j58-redo-step.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@e19b931c879258143deca6ee148c3ea2f280b443/screens/jam/j58-redo-step.png" width="50%" align="top" alt="Redo restores the last Step On edit" title="Return home and use Shift and Perform to redo Step On. The highest pitch is F sharp 4 again. The test compares all sixteen rows with the original pattern."></a></p>

## Boundaries

<p><a href="../screens/jam/c06-applied.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-applied.png" width="50%" align="top" alt="Track 1 · Randomization applied" title="A second Save in the open Vary editor wrote the frozen pitches to the pattern and returned the amount to 0%. Shift and Back from home undo this edit. Save Project As keeps a separate copy."></a><a href="../screens/jam/c06-turn.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@858d8b6961fe00a451cb793fc3d778ba5afd2fb7/screens/jam/c06-turn.png" width="50%" align="top" alt="Track 1 · 1% after a refused Save" title="Save was refused at 0%. The clockwise click then raised the preview to 1% while the old message was still visible. Read the amount above. Return to zero before pressing Save to preserve Redo."></a></p>

The two screens show different outcomes. On the left, **Randomization applied** confirms a write from a positive amount. The amount has returned to zero. On the right, a clockwise click after a refused Save raised the preview to **1%**. The message describes the previous press and can linger briefly. Check the amount before pressing Save again. A high enough amount can produce a real edit and replace a pending Redo.

- The editor checks the published preview first. At **0%**, or when the pitches would stay the same, it refuses the write before opening an Undo entry. A missing preview or a source mismatch detected at the press also leaves history alone.
- The [forced test](../cfw/tests/vdev_j58_return.py) with `--race` changes the selection at the start of the write routine, after Save has passed its first check and the original firmware has opened an Undo entry. The second check reports **Source changed**, resets the amount and leaves every pitch intact. The empty history entry can still cost you Redo. This test injects the change in the emulator. It does not establish that a normal gesture can hit that interval.
- Release held or latched steps before relying on Redo protection. A held step takes priority and bypasses the Vary check. Fill, other Randomize types and visible menus keep their own commands.
- Hold Shift **before** Save for the normal Reset gesture. If the editor has already refused Save at 0%, pressing Shift while Save is still down keeps the row selected, even when Shift is released first. A separate Shift tap after both keys are up still clears the selection.
- A press that wakes the screen only wakes it. Check the current page before pressing Save again.

**If a separate Shift tap stops clearing the selection**, the instrument may have missed the Save release. Release both keys. With no step held or latched, open Vary, check that it reads **0%**, then press and release Save once. A separate Shift tap can clear the selection again. Avoid this recovery at Home, where Save can replace your session reference. This case was reproduced by deliberately dropping the release in a test.

The [ARM test](../cfw/tests/test_j58_save.py) checks both banks, A/B writes, invalidated previews and Run. The [virtual panel checks](../cfw/tests/vdev_j58_return.py) compare the step data before Undo and after Redo. Physical key timing and release reliability still need verification on Play+, Play RT and Play K66.
