# Checking the USB return path

**J48 study.** Setting THROUGH to zero removes the direct return in the simulated mix. The reverb and delay sends have independent controls. Set both sends to zero as well when isolating a host return. On the host, leave monitoring back to the device disabled during this check.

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
