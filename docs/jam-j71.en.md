# Randomize one field at a time

Select the steps you want to change. Touch **Randomize**, choose **Type** and turn past the factory types. Pick a type, return to **Amount** and turn up the amount to preview the edit. Save writes it to the selection. Check the original pattern on a copy before performing.

For example, to vary MIDI note duration without moving a note or changing its velocity, choose **Note Length**. To change only velocity, try **Accent**. Humanize changes two fields together.

| Choose | Fields the type can edit | Bank |
|---|---|---|
| Melodic Walk, Octave Jump, Mirror, Scale Walk, In Scale+, In Scale, Invert, Call & Response | Note | Sample and MIDI |
| Accent, Beat Accent | Volume or MIDI velocity | Sample and MIDI |
| Loose Timing | Micro Move | Sample and MIDI |
| Ratchet | Repeat type | Sample and MIDI |
| Chance Dice | Chance | Sample and MIDI |
| Action Dice | Action | Sample and MIDI |
| Humanize | Micro Move and volume or velocity | Sample and MIDI |
| Loop Velocity | Velocity | MIDI |
| Note Length, Loop Gate | Note duration | MIDI |
| Start Scatter | Start and end | Sample |

A field may keep its original value. For example, Note Length skips a controller-only step. A stored **No Note** value and a missing Note are [different cases](jam-j80.en.md#missing-pitches-in-c12). C14 skips a missing volume, velocity or duration in the preview just as Save does. Some other fields can be added by Save.

## What was checked

The [field test](../cfw/tests/test_j71_fields.py) uses the linked firmware with synthetic step methods. Across three profiles it checks 1,296 saves covering eight Sample and ten MIDI types, three amounts and eight seeds. It includes a disabled step and a step outside the selection. The [pitch test](../cfw/tests/test_j80_presence.py) covers the seven pitch types with `--all-notes`. The [panel test](../cfw/tests/vdev_j71_fields.py) exercises Accent and Note Length using the actual step methods, comparing the preview callback with saved values on four MIDI steps.

The callback test feeds in the same starting value for comparison. It does not measure a receiving instrument or how an absent lock sounds. The tests do not cover the factory types, step rearrangement, Vary or slides. A residual amount below half a percent can round to zero for Save while a preview remains active. Check the result after Save.
