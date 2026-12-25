# J19 · MIDI Stop, CPU and firmware space

[Français](jam-j19.fr.md) · [Guide](../README.md) · [Play+ preparation](jam-j19-install.en.md) · [J18 measurements](jam-qualification.en.md)

**[Beta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) · Source only.** J19 keeps the same controls, 17 Jam menu rows and project format as J18. These checks cover three virtual devices. The physical updater, recovery, SD access, audio deadlines and audible result still need hardware testing.

## MIDI

A long step can send its original release well after Stop. Playing an octave lower in that interval can cause the old release to cut a repeat or a transposed arpeggio note short. See the [J18 report and trace](https://github.com/Malakof/freeplay/issues/1).

At 120 BPM, enter note 48 on the first step of MIDI track 1 with velocity 95 and length 480 ticks. Set ARP Up to sixteenths and gate to 60%. Stop after 165 ms. Without restarting the transport, hold note 36 on the isometric keyboard for 1,050 ms starting 355 ms from Play on Play+ or 330 ms on Play. Try a single +12 echo after one sixteenth, then a two-octave arpeggio without Echo.

| Destination | Echo start → end | Transposed ARP start → end | Old release at input | J19 output |
|---|---:|---:|---:|---|
| Play+, Synth 1 | 400 → 421 | 399 → 425 | 410 | two releases at 421 or 425 |
| Play RT, Jack 1 | 391 → 412 | 390 → 416 | 403 | two releases at 412 or 416 |
| Play K66, Jack 1 | 391 → 412 | 390 → 416 | 403 | two releases at 412 or 416 |

Times are 128-frame blocks at 44.1 kHz. J19 defers a matching late release to the earliest scheduled end of an active repeat on that output, channel and pitch. If no such repeat is sounding, a currently sounding transposed arp note can take it instead. Lifting the pad, the arp gate ending or a second Stop flushes releases attached to the voice being stopped. A queued attack alone never qualifies. The tests require every release, including unisons. Deferred releases use velocity zero. Synths that respond to release velocity may sound different.

**Limits.** Four groups of eight interrupted arp notes fit in memory for 2,757 blocks, about eight seconds. The oldest group is replaced first. A fresh attack on the original key cancels the match. Beyond those limits, with only Echo enabled at Stop or without a match, releases follow the normal path. Identical attacks on the same channel can remain ambiguous. Use separate channels or let the old gate expire to isolate them.

Both echo slots are checked again with interrupts masked. If either has been taken, the entire new pair is dropped. Drivers are called after restoring the prior interrupt mask. All 32 event slots remain available. MIDI state uses 496 of the 512 bytes reserved on K66, 52 bytes more than J18.

## CPU

[The probe](../cfw/tests/vdev_jam_cost.py) counts Unicorn instruction callbacks on isolated ARM paths. Each cell compares J18 to J19. The counts measure work on that path. They cannot establish actual processor load or hardware cycles.

| Path | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Unassigned LFO update | 4845 → 2765 | 5026 → 2945 | 5017 → 2936 |
| USB mix with meters | 33872 → 26707 | 27257 → 21630 | 5197 → 4687 |
| USB mix without meters | 2984 → 2986 | 2987 → 2991 | 2987 → 2989 |
| MIDI block after first note | 484 → 365 | 506 → 386 | 495 → 375 |
| 32 pending events | 580 → 461 | 602 → 482 | 591 → 471 |
| First repeats | 638 → 545 | 662 → 574 | 651 → 563 |
| Attack with eight repeats | 1982 → 2109 | 2054 → 2150 | 2010 → 2106 |
| CC123 with two sounding notes | 564 → 604 | 572 → 621 | 561 → 610 |

Play+ used 43% fewer callbacks for an unassigned LFO update, 21% fewer for USB with meters and 25% fewer for the MIDI block after the first note. Scheduling and stopping notes take more work. In this measurement, each pair takes 50 callbacks under the interrupt mask, with no driver calls inside. The J18/J19 comparison covers 1,792 LFO combinations and 1,536 USB blocks per profile, checking the mix, state and recording buffer.

**J19 · Do not rely on Audio CPU on Play+ or Play RT.** In emulation the engine counter adds block start timestamps. The header may show `CPU --` or a misleading percentage. On K66 the average hides peaks. At 10,000 ms a simulated 1 ms block adds 10,000,000 to the sum on both M7 boards and 1,000 on K66. The J11 test injected counters directly. It checked the percentage calculation without testing how the counters were produced. These checks do not measure physical timing.

## Space

The Jam menu uses a constant table. Play display files use the same frame-pointer omission option as Play+. Compressed fonts now use a 1 KiB window. Before writing the image, the linked ARM decoder must reproduce all five original fonts and Inter byte for byte, even with `--no-verify`. Two negative tests per profile cover a back-reference that reaches too far and a truncated Inter stream.

| Bytes | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Saved by the [three size changes alone on J18](jam-size.en.md) | 614 | 2515 | 2515 |
| Net savings after MIDI fix, CPU changes and placement | −306 | +1571 | +1568 |
| Free appended block, J18 → J19 | 7756 → 6836 | 6200 → 5864 | 9588 → 10476 |
| Main code space free | 3599 | 2912 | in appended block |
| Auto Name free | 261 | 3199 | 1421 |
| Logo space free | 1331 | 5514 | 1805 |
| Font space free across all gaps | 151966 | 132885 | 85354 |

Net savings include alignment in flash. Each section must fit in a single gap. Free areas cannot be exchanged freely. The complete Play+ build uses 306 more bytes. The MIDI state budget in RAM is separate.

## Memory

Both beta builds reproduce the hashes below. Recompiling the 146 object files with Apple Clang 17 in release mode and `-fstack-usage` left them byte-identical. Stack figures cover one frame at a time. Nested calls and interrupts add to them.

| Bytes | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Jam state within its reservation | 4,072 / 4,120 | 4,072 / 4,120 | 4,072 / 4,120 |
| Largest contiguous font gap | 92,232 | 92,232 | 68,740 |
| `cfw_mod_tick` stack | 2,696 | 2,704 | 2,704 |
| `cfw_mfx_msg` stack | 120 | 128 | 128 |
| `cfw_mod_block` stack | 88 | 96 | 96 |
| `cfw_jam_audio` stack | 56 | 56 | 56 |

The 9,504-byte modulation structure includes the Jam reservation. K66 has 16 bytes left in the MIDI FX region and 28 in the USB region. All three profiles have just two bytes left in the dedicated reverb code region. These limits are independent. Peak stack use and audio load still need measuring on hardware.

## Tests

| | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| ARM | 7/7 | 7/7 | 9/9 |
| Pairs in one simulated hour | 31 003 | 31 003 | 31 003 |
| Pairs across 3 × 24 s | 4608 | 4632 | 4608 |
| 300 actions, duration in ms | 78970 | 78970 | 78970 |
| Peak display list out of 8192 bytes | 4824 | 4852 | 4796 |
| Echo | 17/17 | 17/17 | 17/17 |
| Perform Echo | 21/21 | 21/21 | 21/21 |
| Motion | 56/56 | 56/56 | 56/56 |
| Pulses | 18/18 | 18/18 | 18/18 |
| Firmware | 11/11 | 11/11 | 11/11 |
| USB Audio | 38/38 | 38/38 | 35/35 |
| Boot without extension | 2/2 | 2/2 | 2/2 |

- **MIDI endurance.** Each profile ran 1,938 cycles and 1,240,320 blocks, equivalent to 3,600.02 s. Coverage includes seven ARP orders, 90, 120, 144 and 174 BPM, a full queue, zero velocity, CC74, CC123 and a forced 32-bit clock wrap. The engine produced 15,502 pairs on Jack, 15,501 on USB and 11,628 CCs. Calls return at driver entry.
- **Transport and panel.** Three 24-second runs played eight tracks with interrupts enabled, sharing channel numbers across Jack and USB, plus one synth on Play+. A step at the Stop boundary can change the total. Separate runs interrupt long notes at 165, 285 and 530 ms and monitor the next two seconds. Panel stress used two samples and seed 1802. No hang or reboot observed. A saved step was also reopened on a virtual card.
- **Regressions.** Both octave traces fail on J18 and pass on J19. On K66 the emulated UART4 driver drained 48 releases, 144 bytes at gate end or 147 with a second CC123. Fifteen Play+ interrupt tests include a slot taken between search and publication. Four Play+ synth LFO checks passed. Ten toolchain tests, two watchdog tests and native Beat checks with AddressSanitizer and UndefinedBehaviorSanitizer passed.
- **Play+ packs.** 33 packs and 4,504 WAV files loaded individually by pack on a virtual card with the [Kick_14.wav placement correction](jam-tests.en.md#play-factory-packs) on a working copy. This check excludes sustained audio playback and physical card performance.
- **Fable high review.** Static review of the engine and build changes led to additional tests for the channel arp’s second octave and competing echo slot writes. No blocking correction identified in the final build. Receivers may interpret overlapping repeats at the same pitch differently. A [separate Step ARP case during playback](https://github.com/Malakof/freeplay/issues/2) can shorten a transposed note when two chords overlap. Shorten the first chord or separate the channels to avoid it.

## Reproduce the checks

[Firmware source](https://github.com/Malakof/freeplay/commit/696d8cd23979957e7d3e17d7a6e7082b322306eb) · [Build environment](DEVELOPING.md). Apple Clang 17.0.0 (1700.6.4.2), Python 3.13.17 and Unicorn 2.1.4. Rebuilding the source archive and applying locally generated patches both reproduced the two images byte for byte. No changes were reported outside expected areas. The device may truncate the version string.

| | SHA-256 |
|---|---|
| Play+ 1.3.0 | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |
| Play+ J19 | `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94` |
| Play 1.6.0 | `e32ce373f67de3cdec531756f2c627f53624b83e11f3f80d5a350ddfcf65a163` |
| Play J19 RT + K66 | `ca34784b56cf98a1836ea4555f5f3c35d02bc5742dce4da324245fba01c1fa03` |

Activate the Python environment at the repository root and keep symbol maps beside each image. The optional audio comparison also needs the two J18 build directories. Use fresh virtual cards for each suite.

```sh
set -eu
export CC=clang CFW_RELEASE=1
plus=cfw/build/j19-plus
play=cfw/build/j19-play
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$plus"
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out "$play"
python3 cfw/tests/test_tools.py
python3 cfw/tests/test_stress_watchdog.py
python3 cfw/tests/check_jam_fonts.py "$plus" "$play"
python3 cfw/tests/midi_interrupt.py "$plus/PlayPlus_FreePlay.ppf"
work=$(mktemp -d)
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66
do
  image="$play/PolyendPlay_FreePlay.ppf"
  if [ "$profile" = playplus-1.3.0 ]; then image="$plus/PlayPlus_FreePlay.ppf"; fi
  export VPLAY_PROFILE="$profile"
  for suite in midi_overlap echo octave midi_soak midi_live midi_stop jam_cost \
               arp_unison echo_styles scene_echo motion steps_dense pulses fwpage \
               usbaudio safestart jam_project stress
  do
    export VPLAY_DIR="$work/$profile/$suite"
    mkdir -p "$VPLAY_DIR"
    case "$suite" in
      echo) ARP_OCTAVE=0 python3 cfw/tests/trace_midi_collision.py "$image" ;;
      octave) ARP_OCTAVE=1 python3 cfw/tests/trace_midi_collision.py "$image" ;;
      midi_soak) SOAK_SECONDS=3600 python3 cfw/tests/vdev_midi_soak.py "$image" ;;
      stress) python3 cfw/tests/vdev_stress.py "$image" --steps 300 --seed 1802 ;;
      *) python3 "cfw/tests/vdev_$suite.py" "$image" ;;
    esac
  done
  case "$profile" in
    playplus-1.3.0) VPLAY_DIR=$(mktemp -d) python3 cfw/tests/vdev_synth_lfo.py "$image" ;;
    play-1.6.0-k66) VPLAY_DIR=$(mktemp -d) python3 cfw/tests/test_j19_midi_uart.py "$image" ;;
  esac
done
```

J18 → J19

```sh
python3 cfw/tests/compare_jam_audio.py cfw/build/j18-plus cfw/build/j18-play cfw/build/j19-plus cfw/build/j19-play
```

For the private local kit, run `python3 cfw/tools/jam_kit.py cfw/build/j19-plus`. The script checks the two image digests and report and refuses to replace an existing kit. Keep `cfw/build/PlayPlus-J19` and its ZIP private. Never extract the archive onto a card. See the [Play+ test and recovery precautions](jam-j19-install.en.md).
