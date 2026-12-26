# Mirror and Invert

[Invert intervals](#invert-intervals) · [Missing pitches](#missing-pitches-in-c12)

## Mirror pitches in place

Select the steps you want to hear on one or more tracks. Open Randomize,
choose **Mirror** under Type, then return to Amount. Turn up the amount
to exchange notes from the outside in, separately on each track.

For four selected hits with notes 60, 62, 67, 64, try these settings.

| Amount | Notes in step order |
| --- | --- |
| 0% | 60, 62, 67, 64 |
| 50% | 64, 62, 67, 60 |
| 100% | 64, 67, 62, 60 |

The rhythm, rests and velocities stay in place. The centre of an odd
number of hits keeps its pitch. The first pair can change as soon as the
amount rises above zero. Scale Filter can still affect the notes you hear.

<p><a href="../screens/jam/j80-mirror-sample.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@ab18b7f2f4ee35a0d55e2c783cbb7490658d2c40/screens/jam/j80-mirror-sample.png" width="50%" align="top" alt="Mirror at 100% on four Sample tracks" title="The four selected Sample tracks preview their pitch sequences in reverse order. Each track keeps its own rhythm and velocities. Return to zero to cancel the preview or press Save to write the pitches."></a></p>

Return to 0% to cancel the preview. Press Save to keep the result. Save
resets Amount. To reverse it again, leave the same hits selected, turn
back to 100% and press Save. With both passes at 100%, the original
pitch order returns.

**From C24**, Mirror pairs only the selected hits that carry a pitch.
MIDI **No Note**, lock-only steps and hits with a missing Note parameter
stay in place and do not count towards a pair. For example, a row with
66, 64, 67 and a fourth hit missing its Note parameter becomes 67, 64, 66
and the unchanged fourth hit at 100%. The preview and Save use the same
pairs. On a Sample track, zero is a valid pitch and takes part.

**Mirror** reverses pitch order. It does not reflect intervals around
a chosen pitch. [Hits Mirror](jam-j21.en.md) changes offsets during Fill.

## Test coverage

The linked-image test is `cfw/tests/test_j80_presence.py`.
`vdev_j80_absent.py` compares the emulated MIDI Jack output before,
during and after the edit, including a deliberately incomplete step.
`vdev_j80_mirror.py` checks the panel, two Saves, Undo and Redo on
MIDI or Sample. The Sample case checks stored values and preview data.
Hardware listening remains open.

## C07 checks

[The missing-Note test](../cfw/tests/test_j80_presence.py) checks 448 probes per profile. No missing value changed. This C07 change applied to Mirror. [C12 extends it to all seven pitch types](#missing-pitches-in-c12). In a separate Play RT emulator check with one missing Note, Melodic Walk preview sent four attacks and playback after Save sent three. Check the preview against playback before relying on other modes.

## Missing pitches in C12

Select four active steps. Give the first three pitches and leave the last one without a Note parameter. In **Melodic Walk**, listen for three attacks on this row. Press **Save** and replay it. Before C12 the preview could add a fourth note that Save would skip.

C12 through C23 could treat an explicit MIDI **No Note** as a pitch. C24 skips it in Melodic Walk, Mirror and Octave Jump. Melodic Walk starts at the first sounding pitch and keeps MIDI notes in range. Octave Jump tries the other direction at a boundary so an octave stays twelve semitones.

The [linked tests](../cfw/tests/test_j80_presence.py) with `--all-notes` cover 21,504 combinations across both banks and the three profiles. They check Melodic Walk, Octave Jump, Mirror, Scale Walk, In Scale+, In Scale and Call & Response. A missing Note stays missing. The [virtual Jack test](../cfw/tests/vdev_j80_absent.py) checks Mirror and, with `--walk`, Melodic Walk. It exercises MIDI playback only.

## Invert intervals

Choose **Randomize → Type → Invert**. Return to **Amount** and turn it up. Each selected track uses its own scale and the earliest selected, sounding note in that scale as its centre.

<p><a href="../screens/jam/j80-single-type.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@b79bb6a5ad65ef629a4e869b2fa48b845989411b/screens/jam/j80-single-type.png" width="50%" align="top" alt="Invert on MIDI 1" title="With only MIDI 1 selected, the header and active control use the track colour. The amount is still zero, so the four notes keep their written pitches."></a><a href="../screens/jam/j80-single-full.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@b79bb6a5ad65ef629a4e869b2fa48b845989411b/screens/jam/j80-single-full.png" width="50%" align="top" alt="Invert on MIDI 1 at full amount" title="The first in-scale note anchors the contour. At 100% the next three pitches reflect around that note. Turn back to zero to cancel the preview."></a></p>

With one track selected, the header and active control use its colour. Select several tracks and they turn grey. The number of selected tracks appears at the top.

<p><a href="../screens/jam/j80-invert-type.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@2188048a82690595094fd7588b9e9622fd172fd3/screens/jam/j80-invert-type.png" width="50%" align="top" alt="Invert in Randomize" title="Invert reflects scale degrees around the first selected pitch that belongs to the scale. In C major the second above C becomes the B just below it. Off-scale notes keep their original pitch."></a><a href="../screens/jam/j80-invert.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@2188048a82690595094fd7588b9e9622fd172fd3/screens/jam/j80-invert.png" width="50%" align="top" alt="Invert at full amount" title="At 100% the selected pitches follow the opposite contour. Press Save, keep the same scale and selection, then apply Invert at 100% a second time to restore the original phrase."></a></p>

Try four notes in C major. Start with C, D, G and E. At 50% the result is C, B below, F below and the original E. At 100% the last E also moves, to A below the starting C. The order and timing of the hits stay in place. Mirror would instead play E, G, D and C.

Amount chooses a prefix of the eligible hits after the centre, rounding up. A note that would go out of range stays put and counts towards that prefix. An off-scale note, missing pitch, controller-only step or MIDI No Note stays unchanged and does not count. Invert edits the saved pitch. It does not invert the intervals inside a chord.

Turn Amount back to zero to cancel. Press Save to keep the result. To undo the pitch change with Invert itself, keep the selection and scale unchanged, return to the same amount and save again.

[Linked checks](../cfw/tests/test_j80_invert.py) cover sparse rows and two Saves with a different seed. Use `--all-scales` for all 39 scales and 12 roots. The [panel test](../cfw/tests/vdev_j80_mirror.py) accepts `--invert` and `--invert --sample`. The Sample run checks the stored pattern and preview values. The MIDI run also observes Jack output.
