# J3 · Echo and Thin Out

[Français](jam-j3.fr.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.en.md)

This [experimental revision](https://github.com/Malakof/freeplay/tree/357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e) brings two echoes and a rhythm generator from [play-envyu](https://github.com/envyuu/play-envyu/tree/f82b95f) to **Play+ 1.3.0** and **Play 1.6.0** (RT and K66). The screenshots come from the virtual Play+ panel. The features still need testing on hardware.

## Alternate octaves or build a crescendo

1. On a MIDI track, touch **Repeat**. Hold **Shift** and press the lower key to the left of the screen to open **Echo**.
2. At the first position, click the encoder to switch Echo **ON** if needed. Turn the encoder five steps from ON, past **Pitch**, to highlight the preset name in the header.
3. Click and turn to browse the presets. The graphic and four settings show the preset you’re considering. When “Click to load” appears, click to load it or press **Back** to cancel. The previous settings stay in effect until you confirm.
4. Try a single note, then an arpeggio. You can still edit all four parameters. The name changes to **Custom** when the settings no longer match a preset.

| Before you confirm | Oct PingPong | Swell |
|---|---|---|
| [![Click to load the highlighted preset](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/echo-load.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/echo-load.png) | [![Four repeats alternating between octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/oct-pingpong.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/oct-pingpong.png) | [![Four repeats with rising velocity](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/swell.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/swell.png) |

| Preset | What you hear | Settings |
|---|---|---|
| **Oct PingPong** | The repeats alternate between the octave above and the original note. Each keeps 80% of the previous velocity. | 4 repeats, Time 1/16, Fade 20%, Pitch Oct PP |
| **Swell** | The repeats stay at the same pitch and gain 25% in velocity each time, up to 127. Play softly to hear the rise. | 4 repeats, Time 2/16, Fade Swell, Pitch 0 |
| **Default** | FreePlay’s original echo. | 4 repeats, Time 3/16, Fade 30%, Pitch 0 |

Each repeat lasts half the time between repeats. If a transposition would go above MIDI note 127, the repeats stop. That means **Oct PingPong** gives you no repeats on notes 116 and above. The octave changes while the pan stays put.

To change just one setting, turn **Pitch** one step past +12 for **Oct PP**, or **Fade** one step below 0% for **Swell**. You can combine the two. Loading a preset replaces all four Echo settings on that MIDI channel. It leaves the on/off switches and arpeggiator settings alone. Tracks on the same channel share the effect.

## Thin out a phrase as it plays

Enter eight consecutive steps on a MIDI or sample track, then reselect the track. In **Randomize**, select **Thin Out** on the **Type** row, between **Action Dice** and **In Scale**. Return to the top row and slowly turn up the amount.

| Type | Preview |
|---|---|
| [![Thin Out in the Randomize Type list](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-out.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-out.png) | [![Preview at 50%](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-preview.png) |

- Up to 74%, steps 1, 5, 9 and 13 on each page stay protected. At 50% in the eight-step example, three of the other six steps drop out. Five remain.
- At 75% and above, all eligible trigs enter the draw. You may hear a different pattern as you cross that threshold. Even at 100%, each track that started with at least one eligible trig keeps at least one.
- The pads dim for steps that drop out. Turn the amount back to 0% to restore the phrase, or press **Save** to disable those trigs and reset the amount to zero. To undo after saving, press **Back** to leave the page, then **Shift + Back**.

Thin Out works on selected steps within the track length. It skips gaps, lock-only trigs and MIDI **No Note** steps. If a step contains both a note and controller messages, those messages can drop out with the note. A protected trig can still be silent on some passes if it has a playback condition.

FreePlay uses envyu’s density rules with its own random draw. With the same selection and seed, the preview matches what you get after Apply. The main loop calculates which steps to skip. The sequencer reads the resulting mask.

## Projects and earlier firmware

The project file format stays the same. Thin Out uses 288 bytes of RAM for its temporary state. The new Echo settings use two previously unused values. J2 reads **Swell** as 90% attenuation and **Oct PP** as a +12 semitone shift on every repeat. Before returning to J2, keep a copy of the project and switch the affected channels to **Default** or numeric settings. Changes you’ve already applied to the pattern stay in the pattern.

## Tests on all three profiles

FreePlay’s virtual test bench runs the ARM firmware. Each suite uses a separate virtual SD card. All tests for a given profile use the same firmware image.

| Check | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Tests run during the build | 7/7 | 7/7 | 9/9 |
| Echo presets, controls and MIDI Jack output | 17/17 | 17/17 | 17/17 |
| Thin Out playback, LEDs, Apply and Undo | 31/31 | 31/31 | 31/31 |
| Thin Out with 1,024 active steps | 4/4 | 4/4 | 4/4 |
| Switching patterns with the pads during preview | 4/4 | 4/4 | 4/4 |
| Other MIDI effects, Stop and note release | 33/33 | 20/20 | 20/20 |
| Saving ARP and Echo settings and restarting | 3/3 | 3/3 | 3/3 |
| Randomize on samples | 31/31 | 31/31 | 31/31 |
| Scale, note length and arpeggio variations | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Note duration at the MIDI Jack | 1/1 | 1/1 | 1/1 |
| Audio comparison with official firmware | 2/2 | 2/2 | 2/2 |

The five J3 screens were identical down to the pixel on all three profiles. The virtual MIDI Jack sent pitches 60, 72, 60, 72, 60 with Oct PingPong and velocities 64, 80, 100, 125, 127 with Swell. All seven MIDI channels kept their settings after a restart. Two used an extended ARP mode and a new Echo preset together.

All 12 extra ARM checks on Play+ passed. They covered pitch and velocity limits, custom settings, confirming a preset without changing it, a full message queue, Stop and restart. In the two audio tests per profile, the samples compared with each board’s official firmware matched bit for bit. Both tests ran with effects off, one with parameter locks and one without.

### Load and limits

One test filled all 64 steps on all 16 tracks. At 100%, the 1,008 trigs disabled by Apply matched the preview exactly.

Another test used the pads to switch to pattern 2 and back to pattern 1 with the transport stopped. A new hit in the same column of pattern 2 stayed active, unaffected by the first pattern’s mask. Pattern 1 kept all four original steps.

A further test read the mask between passes through the main loop. In the first prototype, notes could slip back in while the amount changed. The fix keeps the last mask active until the next is ready and disables it immediately at zero.

| ARM instructions counted in emulation | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Initial calculation including pad refresh | 579,516 | 601,017 | 588,149 |
| Reading the mask for one step on the last track, without an edit lock | 175 | 187 | 177 |
| Applying the change across all 16 tracks | 200,360 | 214,361 | 210,666 |
| Apply, from the start of the lock function to the start of the unlock function | 18,616 | 17,587 | 17,583 |

These numbers count the instructions executed in this scenario. They cannot establish latency or audio processing headroom on real hardware. A long session with an external clock, held notes, pattern changes and a busy SD card still needs testing on the devices, especially K66.

| FreePlay extension block, bytes | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Block capacity | 143,360 | 65,536 | 71,936 |
| Free before padding | 9,324 | 7,744 | 10,916 |

All three features fit on all three profiles. The free space shown here covers only the extension block. Available RAM and other usable flash regions are separate.

### Reproduce the tests

Use the [J1 build commands](jam-j1.en.md#tests-on-emulated-firmware) on this revision. For the panel and MIDI Jack tests, give each suite and firmware image a fresh temporary directory.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
    fi
    for test in echo_styles thin thin_dense thin_pattern midifx arp_restart rnd generative response length; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

SHA-256 hashes of the local test images built in release mode with Apple Clang.

- Play+ 1.3.0 · `f4c16fc02006bfe5ed1ade0365ee879b679b75a869a93bd79a93fde7e80f3e06`
- Play 1.6.0, RT and K66 · `19fd807f76a7137325a5847a80d3c3e87e0489f51ae643886ccd6c76beb5ca67`
