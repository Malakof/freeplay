# Checking the USB return path

**J48 study.** Setting THROUGH to zero removes the direct return in the simulated mix. The reverb and delay sends have independent controls. Set both sends to zero as well when isolating a host return. On the host, leave monitoring back to the device disabled during this check.

## Following a quiet return

<p><a href="../screens/jam/j48-input-quiet.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@bb3c079aced84777e85d7b1ae647da247be14650/screens/jam/j48-input-quiet.png" width="50%" align="top" alt="Quiet stereo return" title="With Through at 100% and the effects sends at zero, a small stereo input lights three segments on each meter. Lower the signal to watch the bars clear."></a><a href="../screens/jam/j48-input-silent.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@bb3c079aced84777e85d7b1ae647da247be14650/screens/jam/j48-input-silent.png" width="50%" align="top" alt="USB return at rest" title="The host is sending silence. Both meters have cleared even though the Through setting is unchanged. Check this before recording a take."></a></p>

<p><a href="../screens/jam/j48-outputs-quiet.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@bb3c079aced84777e85d7b1ae647da247be14650/screens/jam/j48-outputs-quiet.png" width="50%" align="top" alt="Outputs with a quiet return" title="The Outputs view shows the same quiet signal. Follow the left and right indicators and check which output pair carries each effect."></a><a href="../screens/jam/j48-recorder-quiet.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@bb3c079aced84777e85d7b1ae647da247be14650/screens/jam/j48-recorder-quiet.png" width="50%" align="top" alt="Recorder input level" title="Watch both channels before arming a take. The input meter can show a quiet signal even when the louder parts have ended."></a></p>

Open **Menu → USB Audio → Audio In** and send a quiet signal from the computer. Watch the left and right meters as you lower the level to silence. The meters also appear on **Sample from USB** and **Outputs**. The first visible segments now request a refresh, as does the last segment going dark. A low meter reading can remain visible even with THROUGH at zero because it shows the computer input before the direct level control.

On Play+ and Play RT, Outputs also refreshes the Reverb and Delay labels if their order changes. Play K66 shows a stereo output pair. J48b changes the display refresh only. It leaves the signal routing, send levels and recording controls alone.

The [linked meter check](../cfw/tests/test_j48_meters.py) tests quiet input, return to silence and both effect orders on the three profiles. With a synthetic clock, it compares redraw requests against calculated pixel and segment thresholds. The test records the requests in place of the frame scheduler. Physical screen cadence and USB delivery still need device tests.

The [virtual USB test](../cfw/tests/vdev_usbaudio.py) with `--quiet` sends a peak of 511 to both channels and returns to silence on all three pages. It also checks the input level in a short recorded take and checks that the recorder’s overflow counter remains zero. This short take cannot establish gapless recording. The host signal is simulated. The [linked meter test](../cfw/tests/test_j48_meters.py) reproduced a stale display on all three pages on all three C17 profiles with `--legacy`. All nine cases redrew at quiet and zero levels on C18.

## Current signal path

The [linked probe](../cfw/tests/test_j48_return.py) uses synthetic sample values with no USB host. It checks all combinations of a present or silent return, THROUGH at 0% or 100% and each send at 0% or 50%. The test repeats the 16 settings with a silent mix and with an existing value of 511. The recorder is off. At input values 8,192 and 4,096, a 50% send adds 3,072 at that effect's input even with THROUGH at zero.

| Profile | Output layout used by the probe | Measurement |
| --- | --- | --- |
| Play+ | 28 channels | A marker placed in channels 3 and 4 stays in that pair. |
| Play RT | 22 channels | The same marker stays in channels 3 and 4. |
| Play K66 | Stereo | The probe checks the stereo output meter before the direct return is mixed in. |

The marker starts in the output buffer. This test does not route a track through the mixer or establish what reaches a computer. It exercises the linked mix and effect inputs after the point where a host would supply a block. It changes no project settings.

## Required physical check

1. Start with one host and a silent return. Record the device, OS, sample rate, exposed channel count and enumeration behaviour after a cold start.
2. On Play+ and Play RT, send one track and observe each output pair separately. On K66, check the stereo master. Keep host monitoring off. Measure unexpected signal on the other pairs.
3. Isolate the return, then raise THROUGH and the sends one at a time. Check the master, effect returns and the first block after stopping the host stream.
4. Repeat on reconnect and reboot. Test a second initialization without a reboot and verify that the host still sees the right channels. Test Windows file transfer and confirm normal audio recovery. Record dropouts and the interrupt load under J24M.

A new routing control, multiple devices, feedback protection and host compatibility remain unqualified.
