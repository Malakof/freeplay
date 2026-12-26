# HAND in the Sample Matrix

HAND previews a relative change on one Sample track. At 0% HAND adds nothing. Other modulation continues. At 100% you get the signed amounts you prepared on one silent LFO. No project field stores the position.

<p><a href="../screens/jam/j55-hand-47.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@9104b5abfdf12efe9c0827cf80d8207332d05737/screens/jam/j55-hand-47.png" width="50%" align="top" alt="HAND at 47% on Sample track 3" title="The highlighted source controls Note +50, Attack +35 and Decay −25. Turn the encoder to vary their contribution. The envelope values take effect at the next attack."></a></p>

## Prepare a route

1. Select one Sample track. On its home screen press the upper left key to open LFO. Choose a spare LFO. **Depth belongs to all tracks using that source.** Setting it to zero also silences its existing routes elsewhere.
2. Select Depth with the central encoder. Click, turn down to 0 and click again to release the field. Tap the lower left key for MAP.
3. Set Note, Attack or Decay with the Matrix knobs. For example, Note +50 gives up to six semitones of upward correction. Try Attack +35 and Decay −25 for two envelope changes on subsequent attacks.
4. Release held pads and any grabbed cell. Hold Shift first, then press the upper left key. Release both in either order. The top bar shows HAND 0% and the selected track. Turning the encoder changes HAND only after Shift is up.

Use one source with Depth 0, at least one route and no rate connections to or from that LFO. Keep the chosen destinations exclusive on this track. A route from another LFO to the same destination prevents entry even if its Depth is zero. Other destination types on this row also prevent entry. Pressing the upper left key **before** Shift can leave Shift as an ordinary selection-clearing tap.

<p><a href="../screens/jam/j55-hand-depth.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@9104b5abfdf12efe9c0827cf80d8207332d05737/screens/jam/j55-hand-depth.png" width="50%" align="top" alt="HAND cannot start with the current source" title="On the Matrix page, check the selected source. Set Depth to zero, map Note, Attack or Decay, and remove conflicting routes before pressing Shift and the upper left key together."></a><a href="../screens/jam/j55-hand-wait.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@9104b5abfdf12efe9c0827cf80d8207332d05737/screens/jam/j55-hand-wait.png" width="50%" align="top" alt="HAND waiting for the previous voice" title="The instrument is waiting for the Sample voice it was adjusting. This emulator message test supplies a pending voice. Opening another project or choosing New clears the wait."></a></p>

## Play and return

Note offsets the sounding pitch without editing the step. Attack and Decay are sampled at the next note. Withdrawal leaves the envelope of an already sounding note alone. Existing parameter limits still apply. The selected LFO continues advancing in the background.

Press the upper left key or Back to stop the preview. The next foreground update restores the pitch on a matching active voice. Back a second time returns from MAP to the LFO page when entered as above. Leaving the page, stopping playback or losing the target also cancels HAND. Re-enter explicitly for another sweep. A Matrix knob, touch or pad ends HAND before its ordinary action. A route edit remains an ordinary project edit. A click on the central encoder during HAND has no effect while **Wander Home** is Off.

If a voice disappears with a pitch change still in effect, HAND waits until that Sample voice returns. A new attempt displays **Waiting for prior voice**. When the voice returns, HAND restores its previous pitch offset only if it still matches HAND's last output. A new, different value wins. If the voice never returns, open another project, choose New or restart to clear the wait. Save As keeps the current session. A pending pitch is never applied to a newly opened project. A reused address or a write equal to the last output can be ambiguous. Withdraw before changing patterns, instruments or projects.

For a bounded envelope movement and timed return, see [Wander and Home](jam-j45.en.md#j68--wander-and-home). This control applies to Attack and Decay in the Sample Matrix. Leave Note off for automatic movement.

## Verification

Run `cfw/tests/test_j55_hand.py BUILD` in the emulator environment. For panel checks use `cfw/tests/vdev_j55_hand.py IMAGE` in a fresh virtual boot copy with the matching profile. Run [the two message checks](../cfw/tests/vdev_j55_messages.py) in a separate emulator session. The waiting case uses a synthetic pending voice. No physical card is needed.

The original C09 prototype used two alignment bytes in the panel and added eight bytes to the temporary modulation state. C09 used RAM layout 25 and a 9,900-byte modulation allocation. The saved settings remain 2,376 bytes. Physical control feel, pitch and envelope listening, CPU deadlines, real storage and voice replacement during playback still need hardware checks.

### C09 results

[Combined checks](jam-campagne.en.md#c09) · [Play+ kit identification](jam-c09-install.en.md)

The ARM test covered 202 positions per profile and changed a voice twice while the page was open. The original pitch returned from +477 to −123 even when a modulation block ran between the return of that voice and the foreground update. A separate edit of +245 remained at +245. These values come from a simulated Note target. The panel test covers control order, withdrawal, changing a route and unchanged project settings during the sweep.

HAND adds no saved settings. The amount is temporary. The source depth and routes you set up are ordinary settings. Check the effect of those edits on other tracks before saving a project.

## Opening Map or Matrix with a track selected

Select the Sample track you intend to change before opening the LFO page. The panel uses that selection from the first touch. An immediate press of Map used to get lost or change a previous track. With two Sample tracks selected a turn affects both. With no Sample track selected, check the active track before editing, as the page can retain the previous focus.

Release Map before leaving the page. A late release after reopening does not open Matrix. [Control checks](../cfw/tests/test_j35_keys.py) compare the entire saved settings area before and after the edit.
