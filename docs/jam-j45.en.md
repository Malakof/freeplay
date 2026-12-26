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

A second isolated build supplied a temporary override to one local retrigger. The first Start read used a different depth until the next Start read on that track. The fixture does not distinguish an accepted note from a discarded trigger. A separate immediate return to zero contribution let Drift advance in the background. The neighbouring track, phases and saved settings stayed identical in this two-voice fixture. The private implementation clears the override for all tracks at once. Its block cost rises even while idle. No timed return or persisted accent is offered.

A separate probe reproduced an existing ambiguity. If a target is clipped at 1,000 and an external write sets exactly 1,000 again, the engine can still restore the prior base of 500 after unmapping. A level comparison cannot identify the writer. Resolve ownership before adding more ways to move a live target. The experiment alone cannot establish what happens with every stock parameter lock.

No additional LFO bank, filter type, accent or Home control is enabled by these tests.
