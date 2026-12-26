# Mirror pitches in place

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

An explicit MIDI **No Note** value moves with its pair. If a hit has no
Note parameter at all, its pair stays unchanged. For example, on a row
with 66, 64, 67 and a fourth hit missing its Note parameter, you hear
66, 67, 64 in the preview and after Save. This distinction matters when
a step carries other data.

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

[The missing-Note test](../cfw/tests/test_j80_presence.py) checks 448 probes per profile. No missing value changed. This fix applies to Mirror. In a separate Play RT emulator check with one missing Note, Melodic Walk preview sent four attacks and playback after Save sent three. Check the preview against playback before relying on other modes.
