# Can an LFO drive a melody?

This timing experiment concerns modulation LFO 4, separate from the
LFOs in a synth patch. It adds no Phrase option. Use the existing Line
contours for a repeating melody.

## Calculated shift

A proposed mode would read one LFO value at each attack and move the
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
schedule. The test applies Depth separately to the proposed melody.
Changing Depth also affected an existing Sample filter route when the
voice was active. It would be a poor way to disable just a melody.

Before adding a control, check a common clock through Play, Stop and
retrigger, verify the timing at actual note output with Sample voices
entering and leaving, and decide how to protect existing routes. No
hardware listening or timing qualification has been performed.
