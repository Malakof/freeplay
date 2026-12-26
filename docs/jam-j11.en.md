# J11 · Jam options and audio load

> **J19 · Do not rely on Audio CPU on Play+ or Play RT.** In emulation the engine counter adds block start timestamps. The header may show `CPU --` or a misleading percentage. On K66 the average hides peaks. [J19](jam-j19.en.md#cpu)

[Français](jam-j11.fr.md) · [Roadmap](jam-roadmap.en.md)

Open **Menu → Jam**. Click a row, turn the encoder and click again. Settings last for the session and return to defaults at startup.

- **Perform FX → Creative** keeps MIDI Echo, CC Motion and Loop. **Classic** returns those three pad groups to Polyend effects. Release the pads before switching. Leaving Perform cancels the active scene.
- **Keep Selection → On** carries whole tracks between the grid and Perform. **Off** leaves selection to the original firmware.
- In **J19**, **Audio CPU → On** replaces the pattern number in the header with the average fraction of the audio processing budget used. It reads engine counters over roughly one second, with 128 samples per block. A reliable reading of 50% corresponds to about 1.45 ms out of 2.90 ms. Two dashes indicate an unavailable reading. The display defaults to off.

This meter excludes individual peaks and display or card activity outside audio processing. Even a low average can hide a dropout. Emulator timing is artificial. The test injects a known average to check the calculation.

In **A01 (J43a)**, [Audio CPU](jam-audio-cpu.en.md) sits between **Pulse Tools** and **LED palette**. Choose **Average** for mean load, **Peak** for peak load, **Overruns** for late blocks or **Echo Loss** for rejected MIDI repeats. **Off** restores the pattern number.

## Where are the LFOs?

The four **Menu → LFO / Matrix** sources target the eight sample tracks. For a Play+ synth, select its track, return home and press **PATCH** with the bottom key.

**Try this on VAP**

1. Turn the encoder to **SHAPE**. Set LFO 1 rate and waveform.
2. Press **MATRIX** with the bottom key. Turn **Source** (fourth knob on the bottom row) to **LFO 1**.
3. Turn **Cutoff**, the first knob of the middle row. This assignment takes one of the patch’s six slots.
4. Select **LFO 2** to add another modulation. To remove the assignment for the current source only, hold **Shift** and touch **Cutoff**.

WTFM also offers two LFOs and a matrix. For FAT and ACD see **MOD**, for DIRT see **SHAPE**. Destinations depend on the engine. PERC groups its pages by drum voice. For an external synth see [CC Motion](jam-j8.en.md).

The envyu palettes increase LED distinction for red/green or blue/yellow colour vision differences. [Norns](https://github.com/envyuu/play-envyu/tree/f82b95f/fw/norns) mode turns the grid and knobs into a controller for a separate monome norns. In A01, [Jam palettes](jam-j24.en.md) apply to Jam indicators. Norns mode remains a proposal.

| VAP · SHAPE | LFO 1 → Cutoff | LFO 2 → Cutoff |
|---|---|---|
| [![VAP SHAPE](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-shape.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-shape.png) | [![LFO 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo1.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo1.png) | [![LFO 2](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo2.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo2.png) |

Simulated audio load in the header test

[![CPU 50%](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/cpu-sim.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/cpu-sim.png)
