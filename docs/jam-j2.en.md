# J2 · Melodic and rhythmic variations

[Français](jam-j2.fr.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.en.md)

[Revision J2](https://github.com/Malakof/freeplay/tree/2be8c758aca6957e501f587a70bf29f9824b8ec2) brings six features from [envyu](https://github.com/envyuu/play-envyu/tree/f82b95f) to **Play+ 1.3.0 and Play 1.6.0** (RT1062 and K66). It includes [Call & Response and the J1 MIDI fixes](jam-j1.en.md). Beat Slicer remains exclusive to the Play+. Testing used emulated firmware. There is no J2 installer release.

## Try it on a phrase

Enter a few notes with gaps between them, reselect the track and start playback. In **Randomize**, choose the type on the bottom row and adjust the amount on the top row. Turn the amount back to zero to hear the original phrase. Press **Save** to keep the preview. To undo, press **Back** to leave the page, then press **Shift + Back** once.

| In Scale | Note Length |
|---|---|
| [![Pitch variations in the track’s scale](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/in-scale.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/in-scale.png) | [![Note length variations on MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length.png) |

- **In Scale** works on sample and MIDI tracks. The percentage sets the chance that each pitch will change to a different scale note within an octave of the original. Each track can have its own scale and root. With Chromatic, all twelve semitones are available. FreePlay keeps the chromatic setting. In this case, envyu uses the major scale.
- **Note Length** varies the duration of MIDI notes. At 100%, the random adjustment ranges from −1 to +8 steps. The resulting duration stays between 1 tick and 64 steps. At 50%, each adjustment is halved. At normal speed, a step lasts 60 ticks and a quarter note lasts 240. On sample tracks, the same parameter slot controls pan. FreePlay hides Note Length on those tracks and prevents the engine from writing to that slot.
- **Call & Response** repeats the first half of a phrase with a twist at the end. Press **Save** before switching to another type if you want to keep the result.

All three types leave empty steps, **No Note** steps and lock-only trigs untouched. If your MIDI drum machine maps a different drum to each pitch, start with **Note Length** to keep the same instruments.

## Play the arpeggios

On a MIDI track, open **Repeat**, hold **Shift** and press the upper key to the left of the screen. Turn on ARP. Turn the encoder to the Mode row and click to edit it. On the Rate row, choose **1/2** to play one note every two quarter notes. The six existing rates keep their original numbers in saved settings.

| Mode | Hold four notes, numbered from low to high |
|---|---|
| Converge | 1 → 4 → 2 → 3, from the outside in |
| Diverge | 2 → 3 → 1 → 4, from the center out |
| Pinky | 1 → 4 → 2 → 4 → 3 → 4, returning to the highest note |

| Converge at half-note speed | Diverge | Pinky |
|---|---|---|
| [![Converge at a rate of 1/2](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/half-note.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/half-note.png) | [![Diverge](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/diverge.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/diverge.png) | [![Pinky](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/pinky.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/pinky.png) |

The editor shortens Converge to “Conver.” Hold Shift on the Repeat page to see the summaries.

| Conv | Div | Pinky |
|---|---|---|
| [![Converge over four octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-conv.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-conv.png) | [![Diverge over four octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-div.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-div.png) | [![Pinky over four octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-pinky.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-pinky.png) |

### Going back to older firmware

J2 reads settings saved by older versions. The new modes use a previously unused bit (bit 29). If an older version changes the mode without clearing this bit, you may hear a different arpeggio the next time you load the project in J2. **Keep a copy of your J2 project before changing versions.** In the copy you plan to use with the older firmware, set each affected channel to Up at 1/4 or faster, then save it in J2.

## Reliability

The [MIDI Home screen](https://github.com/sloppyjoo/freeplay/issues/10) used to show 1.00 for a note lasting 4.00 steps. It now uses the same units and rounding as the editor. Saved data and MIDI events stay unchanged. The 16-segment gauge still spans 64 steps.

| Note on the Home screen | Same note in the editor |
|---|---|
| [![LENGTH reads 7.63](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-home.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-home.png) | [![NOTE LENGTH reads 7.63](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-page.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-page.png) |

- [Octave Jump](https://github.com/sloppyjoo/freeplay/issues/9) could put a note on a silent step, remove another note or shift a pitch by four semitones instead of an octave. The fix preserves rests and locks. At the edge of the pitch range, it tries the opposite octave. Playback through the virtual MIDI Jack confirmed that notes stay on the right steps.
- Mirror now searches at most 64 positions for the second step, even if the selection changes. This is a precaution. No freeze was observed in this case.
- J2 defers **Thin Out with a pad preview**, moving whole steps and live drum synthesis until later revisions. Thin Out needs to keep the audible preview, pad LEDs and Undo in sync without changing pattern data during playback.

## Tests and capacity

The FreePlay virtual test bench ran the ARM code from all three firmware profiles. The six screenshots of the new settings were identical before and after the note length display fix.

| Check | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Tests run during the build | 7/7 | 7/7 | 9/9 |
| MIDI FX, including note release and Stop | 33/33 | 20/20 | 20/20 |
| Audio comparison with official firmware | 2/2 | 2/2 | 2/2 |
| ARP editor, autosave and restart | 3/3 | 3/3 | 3/3 |
| Randomize on the sample bank | 28/28 | 28/28 | 28/28 |
| In Scale, Note Length, Octave Jump and the ARP panel | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Home screen and editor, lengths from 1 to 3,840 ticks | 9/9 | 9/9 | 9/9 |
| Note duration at the MIDI Jack in audio blocks, original / preview / after Apply | 172 / 328 / 329 | 172 / 328 / 328 | 172 / 328 / 328 |
| FreePlay extension block, bytes | 143,360 | 65,536 | 71,936 |
| Free before padding, bytes | **10,260** | **8,624** | **11,128** |

The restart test uses the editor’s input handler to set up seven channels covering the four original modes and three new ones. It reads `/workspace/cfwMod` from the virtual SD card, restarts the firmware on that card and compares all seven settings bit for bit. This checks MIDI channel autosave. Reopening older projects and testing the internal synths’ own settings remain to be done.

The two reference sequences, with and without per-step parameter locks, produced the same audio samples as each board’s official firmware throughout the comparison. Both used the original engine with no variations active.

Play+ also passed Beat Slicer (24/24), MIDI views (12/12), the Firmware page (11/11), startup without the extension (2/2) and MIDI comparison with the official firmware (2/2). All 24 note messages matched and arrived in the same audio blocks. The 16 messages that end notes on Stop began one block later, within the test’s two-block tolerance.

Each board has a different limit for the block FreePlay adds. RAM and the rest of flash are measured separately. After [moving the icons](jam-j1.en.md#available-space), Play+ has 8,452 more bytes free than the Beat-only build. Each J2 profile also fit a 36 KiB test block in space reclaimed from the fonts. This establishes that constant data fits. Real-time processing capacity still needs testing.

The duration test ran at 120 BPM with blocks of 128 samples at 44.1 kHz. A 240-tick note became 458 ticks. The two extra Call & Response checks on RT and Play+ verify fallback behavior when the extension is missing. Nine additional Play+ ARM tests cover interrupts, older settings, all seven rates, note release and 343 combinations of mode changes and rates. Testing on hardware still needs to cover note length preview on the internal synths, latency with several MIDI devices, long sessions and the update procedure.

SHA-256 hashes of the test images built in release mode with Apple Clang 17.

- Play+ 1.3.0 · `aaf583be48bd387e32d0a5a21b11f1335a101791b4c0e227c044cdbdc1e70c47`
- Play 1.6.0, both board revisions in one file · `6cd43453061f24ff7074487295714744b12171cbfccb72ee72522195b2847389`

To reproduce the checks, run the [build commands](jam-j1.en.md#tests-on-emulated-firmware) on this revision and choose a fresh output directory. Use a new virtual device directory for each image and profile. Look in `cfw/tests` for `vdev_generative.py`, `vdev_arp_restart.py`, `vdev_length.py`, `vdev_note_display.py`, `vdev_rnd.py`, `vdev_response.py`, `vdev_midifx.py` and, for Play+, `midi_interrupt.py`.
