# Testing four fully routed LFOs

Use the existing four sources in the Sample Matrix. An LFO can have a different signed amount for each track and target. Depth belongs to the whole source. A connection to another source's Rate can affect every track using that destination source.

## J45 · Saturated routes

The ARM test enables all 448 destination amounts, twelve cross-rate links and 32 local retriggers. It compares all ten live and four note-on destinations on each of eight synthetic Sample tracks with integer scaling and clipping. Each profile runs both Square and Drift at 2, 3, 99 and 100 ms between test calls. Each series runs twice. The fixture reads Start before the first block and again after the fourth. It checks all 32 local phases against the firmware's rate increments, including the 100 ms hold, and applies an independent full-depth scaling and clipping rule to the firmware's waveform outputs. It compares waveform outputs with cross-rate links enabled between builds without independently predicting those signals.

From the repository root in the existing emulator environment, set BUILD to the directory containing the patched Play+ and universal Play images and all three link maps.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j45_motion.py "$BUILD"
```

Append another build directory to compare its results and local phases against the first. The test calls note-on targets separately from the block callback. Start is omitted between retriggers. The printed pairs are instruction counts and the largest observed stack pointer drop in the block callback. The target vtables and external services are synthetic. Use a hardware meter for interrupt load, peak block duration and overruns before adding another bank.

## J47 · Notch experiment

An isolated build tested a 12 dB state-variable filter kernel with the band-pass contribution subtracted from the dry input. Eight independent mono states rejected a tone at the test frequency across Q values of 0.7, 1, 2 and 5. The other seven states matched the reference when the test mode ran on only one. This direct kernel test covers no saved filter type or front panel. Check gain, clicks and resonance on real voices. Do not assign new type bits in old projects.

## J54 and J68 · One attack and return to base

### J54 · Half depth on one step

1. Set a Sample filter halfway and map a slow square wave at +50. Set Depth to 100. On the LFO page, select that track. Hold Shift and click **RETRG** to enable [local TRG](jam-j27.en.md). Check the TRG indicator.
2. Place two long sounds on steps 1 and 3 of that track. Open **Menu → Jam → TRG Half** and choose **1**. The first attack now restarts the local wave at half its usual amount. The third step restores the full amount. A silent step leaves the last attack alone.
3. For comparison, give another Sample track the same mapping with TRG off. It follows the shared waveform. Choose **TRG Half → Off** to restore normal behaviour on every track.

The selected column repeats on every 16-step page. Step 1 includes 17, 33 and 49 in a 64-step track. The visited column controls the effect even if Pulse or Swap supplied the step. The setting affects every enabled Sample TRG pair at that column. It halves the local wave for continuous targets at the next modulation update. Start, End, Attack and Decay still use the shared waveform. The project keeps its original Depth and TRG settings.

The firmware requires the matching Sample Start read during a sequenced trigger. A manual attack has normal depth. The last Start on a track wins if several arrive in one modulation interval. After Stop a ringing sample keeps its depth until the next attack. Changing TRG Half clears the temporary reduction. Opening a project starts this setting at Off. A Start read alone cannot establish that the sound reached the outputs. The two-track panel check uses ordinary attacks. Check swing, repeats, probability and mutes separately. Any repeat without the selected grid context gets normal depth.

### J68 · Wander and Home

1. Set **Menu → Jam → Wander Home** to **1 bar**. Set up [Matrix HAND](jam-j55.en.md) on one Sample track with Depth 0. Use only **Attack** and **Decay**. Try amounts +35 and −25. Leave Note unmapped on the chosen source.
2. Start playback. In Matrix, hold Shift, tap the upper left key, release both keys, then turn the encoder to **HAND 80%**. Click the encoder once. **WANDER** moves from 80% to 0% and back over one bar, repeating until interrupted.
3. Click again to see **HOME**. The current amount falls to zero over the selected time. Click during Home to withdraw immediately. Turn the encoder during either motion to take control from the current amount. A change to Attack or Decay takes effect on the next note.
4. Back, the upper left key or Stop ends the override. To return to manual operation with clicks ignored, set **Wander Home → Off**.

Choose **Now** for a one-bar cycle and an immediate return, or **1, 2, 4 or 8 bars** for that cycle length and return time. A bar is four beats at the project tempo sampled when each gesture begins. The movement follows foreground time, with an 8 ms clock. It does not align to a pattern boundary or follow subsequent tempo edits. The project never stores the position or the timing choice.

The automatic path operates on read-only envelope destinations. A live Note route remains available in manual HAND. It prevents Wander because a clipped live output can match a later manual edit. A comparison of the two values cannot identify the writer. Envelope amounts only affect subsequent reads, so Home never restores an old target over an edit.

### Repeating the checks

Run `cfw/tests/test_j54_half.py BUILD` for the grid columns and target reads. Use `cfw/tests/test_j68_wander.py BUILD` for the envelope, clock wrap, transport and manual takeover. The linked ARM tests supply synthetic targets. They also cover a blocked Fill step, a substituted step on track 8 and manual takeover. The Wander clock test covers LFO 4 on Sample track 8 at 10.5 and 999.5 BPM as synthetic boundary cases. Run `vdev_j54_start.py` and `vdev_j68_wander.py` separately on fresh matching virtual boots. The first uses a resident calibration sample. The second uses the panel to control Matrix. Physical controls, listening and interrupt deadlines remain separate checks.
