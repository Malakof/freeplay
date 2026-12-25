# J5 through J15 checks

[Français](jam-tests.fr.md)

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
| [J12](jam-j12.en.md) | 108 | 108 | 108 | Periodic gates and velocities, seed changes, undo and Randomize regressions |
| [J13](jam-j13.en.md) | 24 | 24 | 24 | Keyboard latch, re-strikes, two-pad unison, chord replacement and stop |
| [J14](jam-j14.en.md) | 39 | 38 | 38 | Simulated 15/16 tracks, five sequencer passes, Play+ synth and allocation with menu open |
| [J15](jam-j15.en.md) | 116 | 102 | 105 | Inversions, overlapping notes, MIDI boundaries, project reload, memory and Perform, menu and VAP LFO checks |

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

Scenarios count functional checks, sometimes grouped. The J11 reading of 50% is simulated. In J14 the 15/16 tracks call the ARM functions directly. A second scenario runs the sequencer for five two-step loops starting with a rest. J15 saves and reloads Inv Down Strum on the virtual card. Both inverted strums also run through the Play+ synth driver. Audible results require hardware verification.

The [upstream unison issue](https://github.com/sloppyjoo/freeplay/issues/11) was reproduced on the Play+ J11 build. Following two identical Note Ons, one Note Off stopped the arp. On all three J15 targets the first release leaves four attacks over the next 160 blocks. The second release stops playback. The test captures the Jack handler before physical transmission.

| Stage | Additional scenarios on each profile |
|---|---|
| J11 | `options`, `jam`, `loop`, `motion` |
| J12 | `random_loop`, `steps`, `grooves`, `thin` |
| J13 | `latch`, `jam` |
| J14 | `cycles`, `random_loop`, `jam` |
| J15 | `voicing`, `chord`, `latch`, `cycles`, `jam_project`, `steps_memory`, `options`, `jam`, `arp_unison` |

To reproduce a stage, use its revision and replace the list after `for test in` in the J10 script with the names from that row. For J15 add `jam_uart` on K66 and `synth_lfo` on Play+.
