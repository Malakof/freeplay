# Beat on an original Play

Beat works with **resident mono samples** on both original Play profiles in emulation. Play+ accepts mono and stereo. Preview leaves the manual cuts and step positions untouched until you apply a proposal. No new setting is saved.

<p><a href="../screens/jam/j35-slices.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a7f4ad63b4911478b454d59e1d66efbb5afe446/screens/jam/j35-slices.png" width="50%" align="top" alt="Original Play · manual Slicer" title="The selected track has a resident mono sample. From SLICES, press the upper left key to analyse the attacks. The existing cuts remain in place while you explore Beat."></a><a href="../screens/jam/j35-beat.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a7f4ad63b4911478b454d59e1d66efbb5afe446/screens/jam/j35-beat.png" width="50%" align="top" alt="Original Play · Beat analysis" title="The pads represent detected attacks in the calibration sample. Turn the encoder to adjust sensitivity and try the pads before applying the cuts. Cancel to leave the manual cuts alone."></a></p>

## Try it

1. Place a sample on a step. Beat uses the sample assigned to the first active step on the track. Release any held steps.
2. Touch Sample Start. Hold Shift, press the upper left key for ENGINE and select Slice with the central encoder. Release Shift and press Back to enter the Slicer.
3. With SLICES selected, press the upper left key. From CUT, press it once for SLICES and again for Beat. On an original Play the hint appears only when the analysis buffer is available.
4. Turn the encoder to adjust sensitivity. The Sample Start knob skips to another distinct set of attacks. Use the illuminated pads to try the proposed slices. A pad retriggers the same sample if it is already playing. A different sample already sounding on that track keeps its voice.
5. The lower left key or Back cancels the proposal. The upper left key applies the cuts once APPLY appears. Shift and Back in the Slicer undo the cut edit. PLACE is a separate operation that can write slices to steps.

Beat needs at least 500 ms after entry and a nonempty result before APPLY is available. If no attacks appear, try a higher sensitivity or keep editing manually.

## Which samples work

The resident payload must be smaller than 262,144 bytes. For a mono sample at 44.1 kHz that means at most 131,071 frames, just under three seconds. Two bars in 4/4 at 170 BPM fit at 44.1 kHz and exceed the limit at 48 kHz. A streamed sample with a short resident prefix is ineligible. A sample rate outside 8 to 192 kHz, a missing channel or identical stereo plane addresses also prevent preview.

An insert or delete in the sample pool cancels a Beat preview, even if a replacement has the same name and reuses the same memory. A pad audition of the affected slot stops before the change. A late press of APPLY cannot transfer old cuts to a new sample. Play and Shift keep working. Wait for loading to finish and start Beat again.

A change of track, slot, length, channels, audio address, name or rate can also cancel the preview. The check relies on the pool operations the firmware sees. Avoid replacing a sample during a preview.

## Checking a preview during playback

<p><a href="../screens/jam/j35-beat-clock.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0213933f81601df7140ff889669f477a263e9b0f/screens/jam/j35-beat-clock.png" width="70%" align="top" alt="Beat Preview during playback on Play RT" title="The sequencer is running at 120 BPM. With sensitivity at 8 of 16, Beat proposes eight slices in this resident mono sample. Apply replaces the cuts. Cancel leaves the original cuts in place."></a></p>

The [panel test](../cfw/tests/vdev_j35_beat.py) with `--clock` runs the sequencer at 120 BPM. It simulates a busy sample pool during analysis, checks that the scan stops, then runs a fresh preview and cancels it. All three profiles kept the step order for at least two bars. After the first partial interval, every step took 43 or 44 audio blocks. The emulator counted zero missed blocks during playback and detected one deliberately missed block after Stop.

The [direct test](../cfw/tests/test_j35_preview.py) uses a loud tail before a softer attack. Beat searches inside the new window and leaves about a millisecond before the attack. The three profiles produced the same cuts for each calibration signal at 8, 44.1, 48, 96 and 192 kHz across all 16 sensitivity levels. Physical loading times and the sound at each cut remain unchecked.

## Engineering checks

Manual slicing still uses 664 bytes on the original Play and 912 on Play+. The two mono players borrow the last 256 bytes of their existing 768 KiB stream reservation. The detector preview uses 248 bytes. The last ring ends 6,840 bytes before this area in the C24 linked test (23,352 in C23). The Slicer never allocates a fallback buffer. Without a live stream reservation the original Play keeps manual slicing and Undo. Play+ retains its inline detector storage.

From the existing emulator environment run the direct check with a build containing both images and all three link maps. The fixture injects the stream reserve and PCM planes. It uses the stock ARM reader with a synthetic gain table and block allocator. Its two-bar mono test uses 32 calibration impulses, checks the last slice before and after a different active voice and compares all saved settings and the 64 steps after Undo. It compares all 31 rendered blocks from the last slice across the three profiles.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j35_preview.py "$BUILD"
```

For the panel test use `cfw/tests/vdev_j35_beat.py IMAGE` on a fresh matching virtual boot for each profile. The test inserts a mono calibration sample into an empty virtual pool and checks the reader before the first Play. It does not import from physical media or establish what listeners hear.

Check peak audio time, missed blocks, stack use under interrupt load, pad timing, onset quality and clicks at slice edges on actual devices before recommending this for performance.

## C10 checks

[Source and package identifiers](jam-campagne.en.md#c10) · [Play+ kit](jam-c10-install.en.md) · [Detector comparison](jam-j35.en.md)

The virtual panel test used a resident mono sample. It checked the entry gesture, sensitivity, cancellation, audition of pad 8 before Play, Apply and Undo. The detector uses 248 bytes in a 256-byte area at the end of the stream reserve on the original Play. The analysis does not allocate another audio buffer.

The [44.1 kHz and 48 kHz tests](../cfw/tests/test_j35_detector.py) compare the detector across profiles. In a separate calibration test, a train of 32 synthetic attacks yielded 32 cuts at 44.1 kHz and 31 cuts at 48 kHz. A matching result on three profiles does not guarantee every transient is found.

**While samples load**, wait for the pool to finish updating before opening the Slicer. In C10 and C11, opening and leaving during a single load can leave a pad marked as held until the next normal exit. C12 clears that state and redraws the pads once loading finishes. Physical checks under audio load are still needed.

C16 tracks which page received a press on either left key, so that the same handler receives the release even if you touch another knob. A Vary press followed by a switch to the Slicer previously lost the release in the Play+ emulator. The [control test](../cfw/tests/test_j35_keys.py) also checks project changes while a key is held.
