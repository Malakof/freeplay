# J27 · Restart an LFO on each hit

[Guide](../README.md) · [Polarity](jam-j23.en.md) · [Audio CPU](jam-audio-cpu.en.md) · [Progress](jam-campagne.en.md)

**Tested in emulation on Play+ 1.3.0 and Play 1.6.0 (RT and K66).** With **TRG**, a kick filter can restart at the same point on each hit while a bass follows the same LFO uninterrupted. Choose this separately for each LFO and sample track. The J19 beta and J24M kit lack this feature.

[![LFO TRG on track 1 · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/lfo-trg.png)](../screens/jam/lfo-trg.png)

## Try it with two tracks

1. In a project copy, put a kick with a long tail on steps 1, 6 and 12 of track 1. Put a sustained bass sample on track 2. Set both low-pass filters halfway.
2. Open **Menu → LFO** and choose **LFO 1** with the upper key. Set **Sine**, a slow rate, **DEPTH 100%**, **POL Uni** and **RETRG Off**. To edit a box, click the encoder, turn it and click again.
3. Hold the rightmost pad of track 1 and tap the one on track 2. Release the pads. Hold **MAP**, touch **Filter** and release the knob. A new mapping starts at +50. Release **MAP**. Both filters now follow the same cycle.
4. Tap the select pad for track 1 alone. In the **LFO** view, move to **RETRG**, the fifth box. Hold **Shift** and click the encoder. The box reads **TRG**. In **Matrix**, the same gesture clears a mapping.
5. Start playback. On each hit, the kick filter should restart at the bottom of the unipolar curve. The bass should continue its sweep. The dot on the waveform shows the shared cycle. To hear the tracks in sync again, repeat **Shift + click** on **RETRG** for track 1.

## Read RETRG

A regular click opens the shared **Off / Play** setting. Click again to close the box and see the state of the selected tracks.

| Display | Behaviour |
|---|---|
| **Off** | The shared cycle runs freely. |
| **Play** | The shared cycle restarts when playback starts. |
| **TRG** | Each selected track restarts on its own hits. The shared cycle runs freely. |
| **P+T** | **Play** restarts the shared cycle. Each track with an active local phase keeps it until its next hit. |
| **Mix** | Some selected tracks use TRG. **Shift + click** enables it for the entire selection. Repeat to disable it on all selected tracks. |

**Shift + select pad** selects all eight sample tracks. The project stores TRG assignments. To restore the original settings, disable TRG on the affected tracks and restore **Off** or **Play**. To remove a mapping created for this test, hold **MAP**, touch the knob and release it without turning.

## What restarts on each hit?

- TRG restarts all continuous destinations of that LFO on the affected track. These include Volume, Pan, Note, Microtune, Filter, Resonance, Overdrive, Bit Depth, Delay and Reverb. Rate, shape, depth and polarity remain shared.
- **Sample Start**, **Sample End**, **Attack** and **Decay** read the shared source at note onset. Rate modulation between LFOs remains shared. With no continuous mapping, TRG can appear without an audible effect. MIDI tracks and Play+ patch LFOs remain independent.
- The restart takes effect at the next modulation update. Multiple hits on the same track before that update produce one restart. With **Rand** or **Drift**, the starting value can change on each hit.

## Emulation results

On J27-c, the [ARM test](../cfw/tests/test_j27_trg.py) compared two voices over 490 blocks per profile with seven shapes and both polarities. The [virtual panel](../cfw/tests/vdev_trg.py) covered enabling and disabling TRG on Play+ and RT. On all three profiles, a separate J27-b test found that **Drift** could retain the previous project’s cycle count when creating a fresh project. J27-c starts at cycle 1 after New and Open, with independent seeds per track and LFO. The test also covers Play during a local cycle and gaps of at least 100 ms.

On J27-c, **Drift** could jump after 65,535 cycles without a new hit, about 23 minutes at rate 79. J27-d uses a 32-bit counter. The test crosses the 16-bit and 32-bit boundaries. Tracks use different starting points in the same pseudo-random sequence.

On C18 P1, the [32-pair ARM test](../cfw/tests/test_j27_matrix.py) checked all three profiles with four **Drift** LFOs and eight simulated sample voices. Each pair changed its filter. Staggered hits restarted only the intended phases. The test set the phase and counter on track 8 just before each boundary, then checked the neighbouring voices throughout. This exercises the two transitions without waiting for the entire cycle. With one source left on two tracks, only the track using **TRG** restarted.

The [continuous Drift test](../cfw/tests/test_j27_steady.py) ran 480,910 blocks per profile on C18 P1 after one hit on track 2, using LFO 2 at rate 79 and Filter +50. The test advanced only the clock, at 128 frames per block and 44.1 kHz. Phase, cycle, Drift output and filter matched the reference on every block. The filter read 614, 609 and 612 across the transition to cycle 65,536. To repeat with a matching private build, run `python3 cfw/tests/test_j27_steady.py <build-root>` from the repository root.

The table counts ARM instructions observed by Unicorn for four target reads per hit for eight simultaneous hits followed by gain and modulation for all eight sample readers. This excludes the rest of the audio processing and DMA. Each of four unipolar **Drift** LFOs modulates the eight filters at +10. Only the number of LFO/track pairs with TRG enabled changes between J27-d columns.

| Profile | J26-c | J27-d without TRG | J27-d with 1 TRG | J27-d with 32 TRG |
|---|---:|---:|---:|---:|
| Play+ | 14,708 | 16,600 | 16,862 | 21,480 |
| Play RT | 15,231 | 17,097 | 17,374 | 22,265 |
| Play K66 | 15,239 | 17,105 | 17,382 | 22,273 |

In the historical comparison, the modulation structure grew from 9,508 to 9,844 bytes, an increase of 336 bytes. The harness covers isolated routines. Actual CPU load, stack headroom and audio deadlines still need measuring.

## Hardware test plan

1. For each profile, record the board, exact version, image hash, project, tempo and active outputs. Keep a project copy. Record the two tracks from the example, panned apart.
2. Compare **Off**, **TRG**, **Play** and **P+T**. Try a hit rejected by Chance, two simultaneous hits and a restart after Stop with the first kick delayed until step 6. Check that the bass does not restart with the kick. Inspect the first block of each attack and listen for clicks.
3. Test **Mix**, switch patterns, save and reopen the project. Check each track separately. Create a blank project, restore the same Drift settings and compare its first hit with a cold start.
4. Reproduce the three J27 loads from the table for one minute each. Before each run, set [Audio CPU](jam-audio-cpu.en.md) to **Off**, then **Average**. Record **Average**, **Peak** and **Overruns** without returning to **Off**. A block of 128 frames at 44.1 kHz has about 2.90 ms available. Use an external probe to measure the full audio interrupt duration and the longest gap between blocks.
5. Repeat the heaviest run with Jack and USB MIDI traffic, then with streaming from the card. Record rejected echoes and missing note releases separately. If audio drops out, a block misses its deadline or a note hangs, stop the test and document the first gesture that reproduces the problem.
