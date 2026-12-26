# J5 through J18 checks

> Historical reference. See [C23 results](jam-campagne.en.md#c23), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c23-install.en.md).

> These results and proposals refer to J18. See [J19 MIDI fixes, measurements and tests](jam-j19.en.md).

> **Historical results.** See the [final checks](jam-qualification.en.md) for J18-labelled files, extended MIDI tests and hardware limitations. Earlier digests below identify the images used at each stage.

Each row represents a separate build and Fable high design and code review. Counts are assertions from scenarios run against emulated ARM firmware. Regression checks may repeat across rows.

| Stage | Play+ 1.3.0 | Play 1.6.0 RT | Play 1.6.0 K66 | Checks |
|---|---:|---:|---:|---|
| [J5](jam-j5.en.md) | 78 | 78 | 78 | Three variants, preview, apply, undo and J4 regressions |
| [J6](jam-j6.en.md) | 11 | 11 | 11 | Both bank transitions, lights and independent tracks on a shared channel |
| [J7](jam-j7.en.md) | 32 | 32 | 32 | Sixteen echoes, twelve occupied voices and mid-note cancellation |
| [J8](jam-j8.en.md) | 56 | 56 | 56 | Sixteen CC motions, shared tracks, pad changes and restoration |
| [J9](jam-j9.en.md) | 32 | 29 | 29 | Plain chord, Strum, arpeggio, overlapping gates, foreign data and Play+ synth |
| [J10](jam-j10.en.md) | 179 | 176 | 179 | Forward and reverse loops, resizing, Stop, project reload, J5–J9 regressions and memory |
| [J11](jam-j11.en.md) | 101 | 101 | 101 | Jam menu, stock controls, injected audio average and Perform tests |
| [J12](jam-j12.en.md) | 108 | 108 | 108 | Periodic gates and velocities, pattern letter and seed changes, undo and Randomize regressions |
| [J13](jam-j13.en.md) | 24 | 24 | 24 | Keyboard latch, re-strikes, two-pad unison, chord replacement and stop |
| [J14](jam-j14.en.md) | 39 | 38 | 38 | Cycles on simulated 15- and 16-step tracks, five sequencer passes, Play+ synth and allocation with menu open |
| [J15](jam-j15.en.md) | 116 | 102 | 105 | Inversions, overlapping notes, MIDI boundaries, project reload, memory and Perform, menu and VAP LFO checks |
| [J16](jam-j16.en.md) | 74 | 70 | 70 | NEI, Not NEI, Fill, No Fill, touch without deletion, lock-only steps, Chance, chords and cycles |
| [J17](jam-j17.en.md) | 70 | 67 | 67 | Grid and Hits, velocity and pitch, matched Note On and Off, restart, Play+ internal synth and loops |
| [J18](jam-j18.en.md) | 199 | 192 | 195 | Distribution, rotation, pins, rejection while playing or on occupied targets, write, undo and boot without the extension |

Every stage also includes build verification, 7 integrated checks for Play+, 7 for RT, 9 for K66 and 12 Play+ MIDI interrupt checks. RT and K66 share a universal image containing two executables.

## Remaining space and tested builds

Free bytes in the appended firmware block. Other code regions and RAM have independent limits. The last two columns give the first twelve characters of each SHA-256 digest.

| | Play+ | RT | K66 | Play+ SHA-256 | Play SHA-256 |
|---|---:|---:|---:|---|---|
| J5 | 9204 | 7624 | 9920 | `421573d78cc6` | `d6613e33c0cd` |
| J6 | 9108 | 7544 | 9848 | `87d076cc7dd1` | `5067c0c5d3b3` |
| J7 | 8988 | 7424 | 9832 | `27ef198c4b69` | `07b15f981080` |
| J8 | 8924 | 7360 | 9832 | `1a7a1af64bc4` | `bf19f132a076` |
| J9 | 8916 | 7344 | 9808 | `e147ced8cb75` | `e0e9b493dcf0` |
| J10 | 8892 | 7320 | 9808 | `4a78974b740c` | `e4566eccbf20` |
| J11 | 8900 | 7320 | 9808 | `3d6c244f6915` | `7f4da4efd68c` |
| J12 | 8900 | 7320 | 9604 | `23884a4ee0c0` | `8a8bc09b48cd` |
| J13 | 8100 | 6560 | 9556 | `be2cbaa12372` | `8bde451156ae` |
| J14 | 8100 | 6560 | 9548 | `94ee2149505f` | `d760ddd78a77` |
| J15 | 8076 | 6528 | 9548 | `1a189810e7c0` | `f7ab3fe86b9d` |
| J16 | 8020 | 6488 | 9548 | `30212cf17740` | `cec4029afcc4` |
| J17 | 7940 | 6392 | 9532 | `fd0b31769c67` | `fd0d5d598bf5` |
| J18 | 7756 | 6200 | 9588 | `8d56ae667477` | `06f4bb0e796d` |

After the J10 boot the FreePlay state arena has 51,392 bytes left on Play+ and 51,480 on RT. On K66 the allocator accepts an extra 4,096-byte request. This last measurement is a lower bound.

## Scope

- **Virtual SD project.** Reopening a project in J9 cleared MIDI parameter 11. J10 corrects its load range. Save Project, an in-memory change and Open Project restore Strum and the chord on all three profiles.
- **Panel and MIDI.** Tests drive virtual buttons and encoders and observe messages at the driver inputs. Accelerated bursts replace the Jack output with a recorder after the normal sequence. A separate K66 probe sent all 831 bytes of 277 messages through the emulated driver while servicing UART interrupts between bursts.
- **Verified fixes.** Perform selects tracks independently on a shared channel. Notes played during CC Motion no longer read the echo table. Per-step arpeggios pass incoming note releases through even on shared pitches.
- **Arpeggios.** Tests cover an arpeggio followed by a different plain note and another arpeggio. On identical pitches, a plain chord followed by an arpeggio and the sequence arp, plain, arp both preserve the last four arpeggio attacks in the MIDI trace. Different tracks or live inputs sharing the same channel and pitch can still be ambiguous.
- **Limits.** The buffer change test forces a transition inside the emulator. It does not cover every SD load operation. Sustained physical MIDI traffic, latency, musical results, project reload on reboot and firmware installation still need hardware testing. No experimental image is distributed.

## Reproducing J10

Follow the [J1 build instructions](jam-j1.en.md) on the experimental branch at revision J10. Each scenario uses its own virtual card.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
        python3 cfw/tests/midi_interrupt.py "$image"
    fi
    if [ "$profile" = play-1.6.0-k66 ]; then
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_jam_uart.py "$image"
    fi
    for test in grooves jam scene_echo motion chord loop steps_memory jam_project; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

## J11–J15

Scenarios count functional checks, sometimes grouped. The J11 reading of 50% is simulated. In J14 the tests for 15- and 16-step tracks call the ARM functions directly. A second scenario runs the sequencer for five two-step loops starting with a rest. J15 saves and reloads Inv Down Strum on the virtual card. Both inverted strums also run through the Play+ synth driver. Audible results require hardware verification.

The [upstream unison issue](https://github.com/sloppyjoo/freeplay/issues/11) was reproduced on the Play+ J11 build. Following two identical Note Ons, one Note Off stopped the arp. On all three J15 targets the first release leaves four attacks over the next 160 blocks. The second release stops playback. The test captures the Jack handler before physical transmission.

| Stage | Additional scenarios on each profile |
|---|---|
| J11 | `options`, `jam`, `loop`, `motion` |
| J12 | `random_loop`, `steps`, `grooves`, `thin` |
| J13 | `latch`, `jam` |
| J14 | `cycles`, `random_loop`, `jam` |
| J15 | `voicing`, `chord`, `latch`, `cycles`, `jam_project`, `steps_memory`, `options`, `jam`, `arp_unison` |

To reproduce a stage, use its revision and replace the list after `for test in` in the J10 script with the names from that row. For J15 add `jam_uart` on K66 and `synth_lfo` on Play+.

## J16–J18

Each version received a Fable high review and a second pass over the fixes. The J16 lock-only test calls the ARM Chance read and write functions. J17 intercepts MIDI messages before Jack output and at the Play+ synth driver. J18 checks four hits and releases, pinning the first hit and following rest, copying to an empty variation and returning to the original. The boot test omits the extension in the emulator and checks for a single warning. It simulates neither the physical updater nor Reset.

| Stage | Additional scenarios on each profile |
|---|---|
| J16 | `gates`, `gate_lock`, `chance`, `chord`, `cycles` |
| J17 | `line`, `gates`, `cycles`, `loop` |
| J18 | `pulses`, `gates`, `gate_lock`, `line`, `cycles`, `loop`, `steps_memory`, `jam_project`, `safestart`, `steps`, `thin`, `grooves` |

Use the stage revision and names above in the J10 script. For J18 add `jam_uart` on K66 and `synth_lfo` on Play+. Synth pad colours, timing offsets, audio peaks, physical connections and recovery still require hardware checks.

## Checks after J18

Both firmware files rebuilt from a [J18](https://github.com/Malakof/freeplay/commit/d112a3b91a256642e048c37dd7d39f4eb8893437) source archive matched the tested files byte for byte. All changes to existing firmware bytes were confined to the intended regions. The following checks are **additional** to the table.

- **89 checks per profile.** Arpeggiator unison (2), echo with voice exhaustion and Stop (21), CC motion (56) and dense sequences (10). The 12 Play+ MIDI interrupt tests also passed on the kit copy. After rotation the masked first step was silent and four attacks had four matching releases.
- **Stability.** One sequence of 64 actions per profile (about 15 seconds of simulated time) with two samples loaded. No detected hang, fault, reboot or display list overflow. To reproduce, run `vdev_stress.py` with `--seed 18 --steps 64` on each target in separate directories. Place the matching symbol map beside the firmware as `link.map`. A single sequence cannot cover a long studio session.
- **Tools.** Ten passes, including a byte comparison of the two linkers’ output for `slice.o` on each target. The [isolated test fix](https://github.com/sloppyjoo/freeplay/issues/14) uses a second object so that both linkers resolve external references. Native transient detector tests passed under AddressSanitizer and UndefinedBehaviorSanitizer. See also the [Randomize report](https://github.com/sloppyjoo/freeplay/issues/12).

## Play+ factory packs

Each pack was loaded separately on a clean virtual card. **33 of 33 packs and 4,504 of 4,504 WAV files** loaded after moving one file. In **Stereo 90s Mom Pack**, move `Kick_14.wav` from the pack root into its `Kick` subfolder if still at the root and the destination is free. The preview counted 91 files but stock 1.3.0 and the fork loaded 90. After the move J18 loaded 91. [Report and proposed fix](https://github.com/sloppyjoo/freeplay/issues/13).

The [test](../cfw/tests/vdev_factory_pack.py) compares frame and channel counts for all WAV files against pool entries and project copies, including duplicates. It does not check individual PCM values or sound quality. With more than 255 folders the emulated browser stops at 255 on both firmware versions. The names shown can depend on directory order on the card.

[![Jungle Kit preview before loading](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/jungle-pack.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/jungle-pack.png)
