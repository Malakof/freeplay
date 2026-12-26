# FreePlay Jam · B2L · Change a sound without retriggering the note

[Français](jam-b2l.fr.md) · [Guide](../README.md) · [Screenshots](screenshots.md) · [Vary](jam-b02.en.md) · [Measurements in French](jam-campagne.fr.md#b2l)

**Prototype p3 withheld from test kits.** With Rnd Repeat, the filter can stay at the wrong value after a locked step. [Evidence on all three profiles, in French](jam-campagne.fr.md#b2l).

**Emulator trial.** B2L includes Vary, Cycles and Auto Fill from B02. Look up the build in **Settings → Firmware**. Scale degrees in Cycles and pins in the Slicer are separate prototypes. Keep your original projects and work on a copy. Hardware and listening checks are pending.

## Move the filter on a held note

1. On MIDI 1, select **Jack** and your receiver’s channel. Use a sound that responds to CC 74. Extend the first step’s note to reach step four.
2. Hold the third pad on the track and adjust filter cutoff. Click the encoder, check for **P-Lock added** and release the pad.
3. Start playback. The first step plays the note. The third sends the setting without another attack. For a fixed value, use **Always** with **Play Step** and leave the other pairs empty.
4. To play notes on step three again, hold its pad and click the encoder. Check for **P-Lock off**. To undo the latest edit, return home and use **Shift + Back**. **Shift + Perform** restores it if you have made no further edits.

<!-- LOCK SHOTS -->
<p><a href="../screens/jam/b2l-random.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-random.png" width="50%" align="top" alt="Action 1 · Rnd Note" title="Step three on MIDI 1 uses Always. Rnd Note affects the pitch of an ordinary note. The B2L prototype suppresses the attack when this step is a P-Lock."></a><a href="../screens/jam/b2l-added.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-added.png" width="50%" align="top" alt="Lock confirmed" title="P-Lock added confirms the encoder click. The home screen reads Project and No trigs. It does not identify the MIDI track or the value sent."></a></p>

<p><a href="../screens/jam/b2l-fixed.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-fixed.png" width="50%" align="top" alt="Action 1 · Play Step" title="On this locked step, Always and Play Step send filter cutoff without another attack. For an exact value, keep Rnd Repeat off this track."></a><a href="../screens/jam/b2l-off.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-off.png" width="50%" align="top" alt="Removing the lock" title="P-Lock off confirms that the lock was removed. Hold the step again and touch Chance to check the track and its Action setting."></a></p>
<!-- END LOCK -->

## Choose what Chance controls

Hold the step and touch **Chance**. The lower left button selects **Action 1**. Turn the Chance knob to choose an action. Listen to a P-Lock **during playback**. Auditioning a pad while editing can send a note before you press Play.

| Choice | Play 1 then Skip 1 on a single pair |
|---|---|
| Play Step | One pass sends the value. The next leaves the filter where it is. |
| Rnd Cutoff CC | One pass draws a value. The next sends the stored value. A draw can pick the original value. |
| Rnd Note | The lock keeps the note silent. Remove the lock to hear the pitch action again. |

Random CCs apply to second-bank tracks with the corresponding controller. On Sample tracks, locks apply stored values to available parameters of the current voice. They do not restart the sample. On Play+ internal synths, the target depends on the assigned macro.

**Limits.** Avoid **Rnd Repeat** on any track that needs exact controller values. Tests showed unexpected CC values. Check the other pairs for random actions too. Coverage is for normally entered steps with explicit Chance and Action. A partial step imported by an external tool without a Chance field may still sound.

## Find your starting pattern after Vary

**Before varying**, touch **Note** without turning, press **Back**, then **Save**. Check for **Session saved**. Choose Vary in Randomize. At 0% you hear the original. To reroll, hold **Shift before Save**. To write the proposed pitches, press **Save** alone. The scale filter acts later during playback. A stored C sharp can therefore sound as D on a C major track.

**Back alone** closes the page and can leave Save assigned to Vary. At home, touch **Note** without turning, then press **Back** to leave that context. Press **Shift + Save** and check for **Session recalled** to recover your reference. Otherwise you may only see **Randomization reset**. To keep a proposal, write it before Live Rec. Recording a new step can show **Source changed** and reset Vary to zero.

**When recording from the keyboard**, turn Cycles off to hear the same dynamics on replay. A Loud accent on an empty step can sound without being written. In the test with MIDI 2 empty and a step occupied on MIDI 1, the MIDI 1 key can borrow an accent from MIDI 2 without changing channels. A unison with the grid can end and retrigger the held note.

| Display | What to do |
|---|---|
| Vary 0% - No Redo | Save targeted Vary at zero. No variation was written. To bookmark the pattern, touch Note, press Back, then Save. |
| Vary no edit - No Redo | The draw changes no pitches. Increase the amount or reroll. |
| Source changed | The source moved. Check your track, selection and grid before increasing the amount again. |

<!-- VARY SHOTS -->
<p><a href="../screens/jam/b2l-playing.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-playing.png" width="50%" align="top" alt="Vary · MIDI 1 playing" title="The green triangle shows playback at 120 BPM. Vary is set to 100% on MIDI 1. Turn the amount down to zero to hear the stored pitches."></a><a href="../screens/jam/b2l-source.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-source.png" width="50%" align="top" alt="Vary · stale source" title="The selection changed just before Save. The exclamation mark warns that the edit was rejected. Vary resets to zero to avoid replacing notes on the wrong source."></a></p>

<p><a href="../screens/jam/b2l-idle.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-idle.png" width="50%" align="top" alt="Vary · Save at zero" title="A second Save after a refusal changes no pitches. The warning tells you Redo is gone. Increase the amount to hear the draw again on the same source."></a><a href="../screens/jam/b2l-empty.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-empty.png" width="50%" align="top" alt="Vary · 1% amount" title="At 1% on Track 1, this draw changes no notes. The red Vary no edit - No Redo message warns that Redo can no longer restore the previous edit."></a></p>

<p><a href="../screens/jam/b2l-home.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-home.png" width="50%" align="top" alt="Home · Save still targets Vary" title="After Back, the message confirms that Save still targets Vary at zero. To bookmark the pattern, touch Note without turning, press Back, then Save. Check for Session saved."></a><a href="../screens/jam/b2l-written.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-written.png" width="50%" align="top" alt="Home · variation written" title="After Back with an active amount, Save wrote the Vary pitches. Randomization applied confirms the edit. Press Shift and Back together to restore the previous pattern."></a></p>

<p><a href="../screens/jam/b2l-saved.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-saved.png" width="50%" align="top" alt="Session saved · pattern bookmarked" title="At home, Session saved confirms a pattern bookmark before Vary. The Sample track has no sound loaded here. This test checks the pitches of the steps."></a><a href="../screens/jam/b2l-recalled.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-recalled.png" width="50%" align="top" alt="Session recalled · back to the bookmark" title="Touch Note without turning, press Back, then hold Shift and press Save. Session recalled confirms the return to the bookmark on Track 1."></a></p>
<!-- END VARY -->

**Redo any edit you want to keep first.** Even when Save writes no notes, it can clear Redo and add an empty Undo entry. Check the notes after each Undo. Check Undo after a refusal as well. A rejected edit can still add an empty entry. No new project fields are required. Older sets keep recognized settings and absent options start neutral. Sets that use Jam features may require this firmware.
