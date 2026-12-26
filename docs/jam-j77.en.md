# Can an LFO drive a melody?

Under **Menu → Jam**, choose your **Line** target, **Advance → Hits**
and **Phrase → LFO4 Shape 8** or **LFO4 Shape 16**. Use **Menu → LFO**
to choose the **Shape**, **Depth** and polarity of modulation LFO 4.
Try **Shape 8** with a bipolar sine at full depth on repeated C notes. Over eight attacks in a
chromatic scale, 60 moves through 60, 65, 67, 65, 60, 55, 53 and 55. At the same depth, bipolar Up starts seven degrees below the written note. Down and Square start seven above.

**LFO4 depth shared** means changing Depth affects Sample routes as well.
Set **Phrase → Off** to remove only the melody. The synth patch LFOs are
independent. The project keeps modulation settings. Line is a session control.

Each target reads one offset for the whole attack. Its pitch moves by up to
seven scale degrees. A move beyond the note range or over 36 semitones
keeps the original pitch. Grid counts columns, Hits skips rests and
Hits Mirror reverses the movement during Fill. XY and both Shape options
share a 16-position clock per track. Entering this group starts the path
from the beginning. Switching within it keeps the position.

**Rate, Sync and retrigger do not drive this melody.** The 8 or 16 positions
sample one cycle of the waveform. Random and Drift have four seeded
segments per cycle. The sequencer never reads or resets the audio phase.
This avoids timing changes when Sample voices enter or leave.

## Why the clock is separate

The original design would read one live LFO value at each attack and move the
written pitch by up to seven scale degrees. A note could then change
when a Sample voice starts or stops, even though its step, clock and
LFO settings stayed the same.

The linked ARM test `cfw/tests/test_j77_clock.py` compares a sine wave
at one cycle per beat and 120 BPM. It samples 16 positions at 125 ms
intervals. A simulated foreground tick runs every 7 ms. The mock voice
runs every 3 ms, continuously or only in the middle second. A fourth
case withholds foreground ticks from 375 through 610 ms.

| Timing compared with foreground alone | Largest bipolar difference | Largest unipolar difference |
| --- | ---: | ---: |
| Mock Sample voice throughout | 2 degrees | 0 degrees |
| Mock voice in the middle | 2 degrees | 0 degrees |
| Delayed foreground, no voice | 6 degrees | 4 degrees |

All three profiles produced the same comparison. These are calculated
pitch offsets from the current modulator, with a rounding rule supplied
by the test. The sequencer never sent those pitches.

Depth at zero and at 100 gave the same raw wave and phase in each
schedule. The test applies Depth separately to the melody model.
Changing Depth also affected an existing Sample filter route when the
voice was active. It would be a poor way to disable just a melody.

This experiment explains why the Phrase control uses the shape with
its own clock. Run `test_j77_shape.py` against the release images to
check the linked per-attack reader. Listening, physical controls and
real-time load still need equipment.
