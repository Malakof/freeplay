# Timing an accelerating echo

**J51 study.** The current [Echo pads](jam-j7.en.md) use fixed intervals. In Creative Perform, select a MIDI row and hold column 11, row 7. Echo 1/32 gives six repeats. Release the pad to cancel the remaining tail. No pad has been assigned to acceleration.

## What the simulation covers

At 120 BPM the first fixed repeat starts on sample 2,816 after the injected attack. The sixth ends on sample 18,048. With twelve simultaneous pitches, the recorder at the outgoing message function observes 72 attacks and 72 releases. No message reaches Jack or USB in this test. The [test](../cfw/tests/test_j51_intervals.py) checks their order and timing on three profiles. It also checks a single voice cancelled by a pad release or Stop before and during the first repeat.

## Trial off the device

The linked Echo measures from the attack. A separate calculation sets time zero at the end of a single dry note. It uses six gaps of 48, 40, 32, 24, 16 and 12 ticks, with 96 ticks per beat. Every repeat ends before the next one. When another attack interrupts the tail, the calculation puts the outstanding release first. It checks interruption on every audio block. The replacement attack is a marker only. No replacement tail is generated.

This calculation does not reserve a real release slot. A shared channel or a dry note still sounding at the same pitch can cause an early cutoff. The M2 qualification, J42b and J24M must establish available message capacity, timing on Jack and USB under load, and the final audible release on each instrument. The study adds no firmware, screen or project setting.
