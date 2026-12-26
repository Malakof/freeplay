# J18 · Checks before hardware testing

> Historical reference. See [C23 results](jam-campagne.en.md#c23), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c23-install.en.md).

> These results and proposals refer to J18. See [J19 MIDI fixes, measurements and tests](jam-j19.en.md).

[Guide](../README.md) · [Earlier tests](jam-tests.en.md) · [CPU](jam-performance.en.md) · [Code size](jam-size.en.md) · [Play+ recovery](jam-j18-install.en.md)

**Emulation only.** No freeze was observed during these runs. One release timing issue is reproducible. Audio deadlines, physical MIDI ports, the actual SD card, installation and recovery still require hardware testing. These checks do not establish that flashing is safe.

[Fork issue and block-level trace](https://github.com/Malakof/freeplay/issues/1)

## Results by profile

| | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Embedded ARM checks | 7/7 | 7/7 | 9/9 |
| Free space in appended block (bytes) | 7 756 | 6 200 | 9 588 |
| Pulses and Rotate | 18/18 | 18/18 | 18/18 |
| Firmware page | 11/11 | 11/11 | 11/11 |
| MIDI engine, pairs in one simulated hour | 31 003 | 31 003 | 31 003 |
| Transport, pairs across three 24 s runs | 4608 | 4632 | 4608 |
| 300 actions, device time (ms) | 78970 | 78970 | 78970 |
| Peak display list out of 8,192 bytes | 4824 | 4812 | 4796 |
| Echo after Stop, first Off arrives early by | 11 blocks | 9 | 9 |

### A release can shorten a live echo

At 120 BPM play MIDI note 48 for 480 ticks with Up ARP at 1/16, 60% gate and one 1/16 echo an octave up. Stop 165 ms after Play. Keep transport stopped and hold note 36 at 355 ms from Play on Play+ or 330 ms on Play. The original release arrives during the new echo at pitch 48. It precedes the intended release by about 32 ms on the Play+ synth and 26 ms on Play Jack. The audible result depends on the receiver. No stuck note was observed in this test.

**To avoid the overlap**, wait for the original gate to expire before playing the lower octave on that destination, or use another channel. Restarting the sequencer at the same pitch worked. Blanket suppression of the next release could leave a voice sounding. The [upstream discussion](https://github.com/sloppyjoo/freeplay/issues/7#issuecomment-8073618975) outlines a possible fix that still requires testing.

## What was measured

- **Accelerated MIDI engine.** ARM code ran for 1,240,320 blocks of 128 frames at 44.1 kHz, equivalent to 3,600.02 seconds. The 1,938 cycles cover 90, 120, 144 and 174 BPM, seven arpeggio orders, two or eight repeats, a full 32-event queue, Note Off, zero velocity, CC74 and CC123. The 32-bit sample clock was deliberately wrapped. Each board recorded 15,502 pairs on Jack, 15,501 on USB and 11,628 CC messages. Calls return at driver entry. This hour excludes transport interrupts and real audio playback.
- **Transport with interrupts.** Eight tracks play sixteenths on Jack and USB with overlapping channel numbers. On Play+, one USB track is replaced with Synth 1. Checks cover order, duplicate attacks, releases, main-loop progress and Stop at the driver inputs. A step at the transport boundary accounts for small count differences. The three 24-second runs use short gates. A separate three-by-two-second run also checks CC123 on the synth.
- **Long gates.** ARP and Echo on each destination, Stop at 165, 285 and 530 ms, then two seconds of monitoring after each stop. Generated notes end before CC123. Only one subsequent Off at the original sequencer pitch and gate deadline is allowed. Restart at 290 ms, once with effects and once dry. Live pad input after Stop is covered by the separate diagnostic above.
- **Panel.** Two samples loaded, seed 1802, 300 actions including 14 Play presses and 27 knob turns while holding pads. Monitor main-loop progress during short intervals, fault handler, reboot and display lists. The watchdog threshold is one second without observed progress. The allocation failure hook applies to Play+ and RT. [Watchdog correction](https://github.com/sloppyjoo/freeplay/issues/15).
- **Other checks.** Twelve Play+ interrupt tests, ten toolchain tests, two monitor regressions and native Beat tests with AddressSanitizer and UndefinedBehaviorSanitizer. On virtual Play+, [33 factory packs and 4,504 WAV files](jam-tests.en.md#play-factory-packs) loaded one pack at a time after moving `Kick_14.wav` into `Kick` on a working copy.

## Identify the files

Both outputs were reproduced from [the firmware source revision](https://github.com/Malakof/freeplay/commit/f1f97d3d6e17164773a110a05784b58ec4a06272) using Apple Clang 17.0.0 (1700.6.4.2), Python 3.13.17 and Unicorn 2.1.4. Local patch application matched the builds byte for byte. The reports found no changes outside expected areas. The version row may truncate the J18 suffix. Use the digests to identify this test campaign.

| | SHA-256 |
|---|---|
| Play+ 1.3.0 | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |
| Play+ J18 | `7fab5b7065316323c1fd18ca109befa8e8a25d3f0264bcc572550107f3772a19` |
| Play 1.6.0 | `e32ce373f67de3cdec531756f2c627f53624b83e11f3f80d5a350ddfcf65a163` |
| Play J18 RT + K66 | `372a67ed393fe9a757c92411b8696537bc3acfaf8862fc93a2b11cfeeff5a077` |

## Reproduce the checks

Prepare [the environment and both official inputs](DEVELOPING.md#setting-up). Keep the link maps next to the files and use a fresh temporary directory per board and suite. Cold boots can take several minutes each.

```sh
set -e
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/j18-plus
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/j18-play
plus=cfw/build/j18-plus/PlayPlus_FreePlay.ppf
play=cfw/build/j18-play/PolyendPlay_FreePlay.ppf
python3 cfw/tests/test_stress_watchdog.py
python3 cfw/tests/midi_interrupt.py "$plus"
work=$(mktemp -d)
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66
do
  image=$play
  if [ "$profile" = playplus-1.3.0 ]; then image=$plus; fi
  export VPLAY_PROFILE="$profile"
  for suite in midi_soak midi_live midi_stop pulses fwpage stress
  do
    export VPLAY_DIR="$work/$profile/$suite"
    mkdir -p "$VPLAY_DIR"
    case "$suite" in
      stress) python3 cfw/tests/vdev_stress.py "$image" --steps 300 --seed 1802 ;;
      midi_soak) SOAK_SECONDS=3600 python3 cfw/tests/vdev_midi_soak.py "$image" ;;
      *) python3 "cfw/tests/vdev_$suite.py" "$image" ;;
    esac
  done
done
```

Run the following separately in a fresh directory to examine the known limitation. Exit code 1 with `EARLY RELEASE` indicates an early release. Code 0 indicates none at this offset, 2 an inconclusive trace and 3 a test or emulator error.

```sh
VPLAY_PROFILE=playplus-1.3.0 VPLAY_DIR=$(mktemp -d) python3 cfw/tests/trace_midi_collision.py "$plus"
```

To build **only the local reference kit**, run `python3 cfw/tools/jam_kit.py cfw/build/j18-plus --version J18`. It rejects any other digest, including a different compiler’s output. It creates `cfw/build/PlayPlus-J18` and its ZIP, leaving any existing kit intact. Use `--name` for a new name. Keep the files on your computer. Read the [recovery precautions](jam-j18-install.en.md) before considering hardware.
