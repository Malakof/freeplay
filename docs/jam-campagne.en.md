# FreePlay Jam · Tracking after J19

[C25 Test 1](https://github.com/Malakof/freeplay/releases/tag/jam-c25-test.1) · [Play+ first test](jam-c25-install.en.md) · [Roadmap](jam-roadmap.en.md) · [J19 reference](jam-j19.en.md) · [Beta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1)

For the current combined build, see [combined build checks](#combined-build-checks). Previous checks include [C06 Vary Run checks](jam-j60.en.md#c06-checks), [C05 Pulse Avoid checks](jam-j61.en.md#c05-measurements), [C04 MIDI gate checks](jam-j28.en.md#c04-measurements), [C03 Stack checks](jam-j62.en.md#c03-measurements), [C02 integration checks](jam-c02.en.md) and [progress towards the beta](jam-roadmap.en.md#beta-progress).

The development branch starts from `ed6a426`, with the galleries corrected after the publication of `f2da5de`. The J19 beta keeps the same code as `723df04`. Each lot remains experimental until the trials on the corresponding board. The musical verdict is recorded separately.

The [integration review](jam-integration.en.md) specifies the gestures to keep, the dependencies and the first useful adaptation for each module. The [prioritisation](jam-roadmap.en.md#priorities-by-lot) covers the 62 lines J20 to J80 with J24M. The priorities apply to the next slice or its validation. The broader checks describe the eventual target. The [ergonomic design notes](jam-ergonomie-live.en.md#tranches) distinguish isolated trials from planned developments.

**Scope of beta 1.0.** The 62 lots of the [complete roadmap](jam-roadmap.en.md#criteria-for-the-10-beta) cover J20 to J80 and J24M. J19 serves as the reference. The 21 ergonomic studies are a subset. The existence of a design note or a prototype is not enough to validate a lot.

Possible states — Absorbed · Under study · Design validated · Prototype · Implemented · Tested on all three profiles · Hardware validation required · Validated on hardware · Blocked with justification.

| Lot | Priority | Function | State | Deciding check |
|---|---|---|---|---|
| J19 | — | Reference | Tested on all three profiles | Two images matching the published hashes, 23 ARM checks and 31003 MIDI pairs per profile in one simulated hour and 300 front-panel gestures per profile (seed 1802) |
| J24M | P0 | Audio CPU, MIDI saturation, RAM and stack | Hardware validation required | Synthetic timing on all three profiles. Measure the complete interrupt, the stack and the drift on the board |
| J20 | P0 | Pulses On Fill | Implemented | One hit, five hits during Fill, return at the next step. Keep Rotate and the protections |
| J21 | P0 | Hits Mirror | Implemented | Reversal without losing the phase after a chord or a rest. Check every note end |
| J22 | P0 | Repeat and Follow | Implemented | One touch, one write. Previous source playable, even if its hit has been moved |
| J23 | P0 | Unipolar LFO and signed depth | Implemented | Sine, Drift, MAP and Retrig. Reread the old assignments |
| J24 | P2 | Accessible palettes | Tested on all three emulated profiles | [J24 design note](slices/j24.en.md) · Implemented for the Jam markers. Legibility on the device remains to be checked. |
| J31 | P0 | Preview and placement, prerequisite for J25 | Tested on all three emulated profiles | Initialise the pads before Play and after reloading. Cancel PLACE, then check Undo |
| J25 | P0 | Slice Shuffle | Tested on all three emulated profiles | Stable preview and a single Undo of the assignments, without changing the steps or the cuts |
| J26 | P0 | [Fixed Sample](jam-j26.en.md) | Tested on all three emulated profiles | [Older projects](jam-j26.en.md#projects-that-used-erode) passed Cancel, replacement, history and a fresh reopen after Save As. |
| J27 | P0 | [LFO TRG](jam-j27.en.md) | Tested on all three emulated profiles | C18 checked [all 32 filter contributions](../cfw/tests/test_j27_matrix.py) and the neighbouring track. A separate [single-hit Drift run](../cfw/tests/test_j27_steady.py) checked 480,910 consecutive blocks on each profile. |
| J28 | P1 | Temporary MIDI gate | Tested on all three emulated profiles | [Design](slices/j28.en.md) · [C04](jam-j28.en.md) shortens upcoming sequenced notes while the lower left key is held on the empty Perform preset. Check release timing on hardware. |
| J29 | P2 | LFO to CC | Under study | [Motion](jam-j29.en.md) stays silent after a refusal, even if a route becomes available. Check continuous control on both ports. |
| J30 | P3 | LFO to internal Play+ macros | Implemented in C23 | [LFO1 Filter Locks](jam-j78.en.md#j30--a-single-destination). Play+ VAP Synth 1 only. Modulate CC105 locks for one run and restore the base at Stop. |
| J32 | P0 | Undo for cuts and APPLY | Tested on all three emulated profiles | Restore the boundaries and the associated steps together |
| J33 | P0 | Distinct Beat sensitivities | Tested on all three emulated profiles | Travel in both directions without rereading the PCM, keep the 16 levels and the 500 ms guard |
| J34 | P2 | Progressive Beat beyond 256 KiB | Implemented in C23 | [BeatRAM](jam-j34.en.md#two-seconds-of-stereo-on-play). Play+ only. Opt in to a whole stereo loop below 131,072 frames. A pool edit cancels the scan. |
| J35 | P3 | Beat on Play RT and K66 | Tested on all three emulated profiles | [Beat](jam-j35b.en.md#checking-a-preview-during-playback) matched the Play+ cuts at five rates. Check physical timing and audition the boundaries. |
| J36 | P3 | Transposed streaming | Under study | Compare the missed reads above note 105 on several boards |
| J37 | P3 | Loop Start, Loop End and fade | Implemented in C23 | [Short loops](jam-j36.en.md#j37--resident-sample-boundaries). Repeat a resident forward region. Check the joins by ear. A tagged mask recalls eligible rows. |
| J38 | P4 | Additional CC banks | Implemented in C23 | [Send CC](jam-j38.en.md). Send one of eight additional controllers over a known Jack or USB route. No additional lock bank. |
| J39 | P2 | Selection on the Loop take | Tested on all three emulated profiles | [Select MIDI rows before capture](jam-j39.en.md). Overlapping releases and the shortest cut remain limited. |
| J40 | P3 | Extended MIDI history | Under study | [Check 32 shared slots](jam-j40.en.md). A late release from an evicted note can shorten a newer note of the same pitch and channel. |
| J41 | P2 | Perform combinations | Under study | [Echo hands over to Loop](jam-j41.en.md) without a late Echo release. Playing both effects together remains open. |
| J42 | P0 | Note ends and J19 limits | Tested on all three emulated profiles | [Echo after Stop](jam-j42.en.md#keep-an-echo-ringing-after-stop), full queue, held inputs and restart passed. Check physical MIDI receivers and unisons. |
| J43 | P0 | Menu ergonomics | Tested on all three emulated profiles | [Identification](#j43), control groups and contextual messages [A01](#a01). |
| J44 | P0 | Compatibility then preferences | Tested on all three emulated profiles | [Project recovery](jam-j44.en.md#what-happens-at-restart) passed paired layouts, file errors and slow starts. Preserve backups across downgrades. |
| J45 | P3 | Eight LFOs and Multi LFO | Under study | Two banks, store the source per track and check the four original LFOs |
| J46 | P4 | Granular | Under study | One resident track, bounded grains. Density, position, spread, direction, length, envelope and modulation |
| J47 | P3 | Notch, Ladder, MS-20, Vowel | Under study | Measure the resonance, levels and peaks of each filter separately on eight tracks |
| J48 | P4 | USB routing and Windows | Under study | [Quiet USB levels](jam-j48.en.md#following-a-quiet-return) request a redraw at visible boundaries. Separate output channels remain under study. |
| J49 | P4 | Norns Mode | Implemented in C23 | [USB Grid](jam-j49.en.md). Dedicated receiver and channel 16. Outgoing pads and relative knobs only. Test cable loss separately. |
| J50 | P4 | On-board DS | Under study | Compare Kick and Snare with PERC before Kick 2, Snare 2, Hat, Clap, Cowbell and Tom. Mutation, Undo, saving and library |
| J51 | P3 | Time, Pace, Repeats, Ramp | Under study | Six bounces that speed up or slow down independently of velocity. Cut the tail at the next step or on Stop |
| J52 | P1 | Cycles per scale degree | Tested on all three emulated profiles | [Design](slices/j52.en.md) · [C02](jam-c02.en.md) includes [four styles by degree](jam-j52.en.md). Check sustained unisons and scale transitions. |
| J53 | P4 | Incoming MIDI transformation | Under study | Pulses without a feedback loop, stop on clock loss |
| J54 | P3 | Per-step LFO | Implemented in C23 | [TRG Half](jam-j45.en.md#j54--half-depth-on-one-step). Halve local modulation on a selected Sample attack. Check repeats, swing and mutes. |
| J55 | P2 | A/B scenes | Tested on all three emulated profiles | [HAND](jam-j55.en.md) uses a zero-depth Matrix source on one Sample track. Verify physical control feel, pitch and envelope response. |
| J56 | P3 | Follow Actions | Implemented in C23 | [Chain](jam-j56.en.md). Alternate two visited nonempty variations on one open row every one or four passes. |
| J57 | P1 | [Periodic Fill](jam-b01.en.md) | Tested on all three emulated profiles | [J57 design note](slices/j57.en.md) · [Processing order and limits](#j57a). Manual Fill remains available on the fourth pass. |
| J58 | P1 | Vary in Randomize | Tested on all three emulated profiles | [Save and Redo](jam-c0r.en.md) checks both banks. Back cancels the preview and restores the Home actions. |
| J59 | P1 | Déjà Vu in Line with J72 | Implemented in C23 | [Déjà Vu](jam-j59.en.md). Eight repeatable five- and seven-hit contours. No learned phrase memory. |
| J60 | P1 | Step Evolve in Vary | Tested on all three emulated profiles | [Design](slices/j60.en.md) · [Vary Run](jam-j60.en.md) changes the draw every four loops on C06. Check timing and releases on hardware. |
| J61 | P2 | Rhythmic links in Pulses | Tested on all three emulated profiles | [Design](slices/j61.en.md) · [C05](jam-j61.en.md) previews one track in the gaps of another. Recheck the preview after indirect edits. |
| J62 | P2 | Stack and Fill Stack | Tested on all three emulated profiles | [Design](slices/j62.en.md) · [C03](jam-j62.en.md) preserves existing hits when adding others. Test dense patterns and pinned sources on the panel. |
| J63 | P4 | XY rhythm map | Implemented in C23 | [Groove XY and Fill XY](jam-j63.en.md). Blend four rhythmic weightings in nine positions on one row. |
| J64 | P3 | Markov · note transitions | Tested on all three emulated profiles | [Vary Links](jam-j64-links.en.md) works with Previous and Run. Compare the results with ordinary Vary on hardware. |
| J65 | P1 | Shuffle per slice role | Tested on all three emulated profiles | [Design](slices/j65.en.md) · [C02](jam-c02.en.md) includes [PLACE pins](jam-j65.en.md) for all occurrences of an original slice. Check pad feedback on the board. |
| J66 | P2 | Melodic response between tracks | Implemented in C23 | [Same Above and Contra Above](jam-j66.en.md). Use a monophonic external MIDI lead and a separate channel for the answer. |
| J67 | P2 | Energy · gradual entry of tracks | Implemented in C23 | [Energy](jam-j67.en.md). Admit the first one to eight rows in both banks. Mute and Solo stay independent. |
| J68 | P3 | Wander · scene movement | Implemented in C23 | [Wander Home](jam-j45.en.md#j68--wander-and-home). Bring temporary Attack or Decay movement back to its base immediately or over one to eight bars. |
| J69 | P2 | Retrospective MIDI capture | Under study | [J69 design note](slices/j69.en.md) · Study postponed. Save the parameters of a complete pass to an empty variation. |
| J70 | P4 | Form and tension · Follow Actions | Implemented in C23 | [Weighted Chain](jam-j70.en.md). Draw between two variations every four turns with 3 to 1 or 1 to 3 odds. |
| J71 | P4 | Acid per parameter | Absorbed | [Randomize by field](jam-j71.en.md) lists single and paired edits. Verify playback and controls on a board. |
| J72 | P1 | Cycles of independent lengths | Tested on all three profiles | [J72 design note](slices/j72.en.md) · [Arch 7 and Skip 5 in Line](#j72a) realign every 35 onsets. The creation of free lengths remains to be studied. |
| J73 | P4 | Response to an incoming MIDI phrase | Implemented in C23 | [Key Reply](jam-j73.en.md). One answer after the final isometric key release while stopped. External input still depends on J53. |
| J74 | P4 | 4 × 4 Cartesian path | Implemented in C23 | [XY 4×4](jam-j59.en.md). Run through sixteen pitch offsets on a fixed path with separate clocks per track. |
| J75 | P4 | Rhythmic cellular automaton | Implemented in C23 | [Mutate and Fill Mutate](jam-j63.en.md). Move one eligible hit with a 1–128 seed. Pins and protected rests stay put. |
| J76 | P3 | Ripple · response to an accent | Implemented in C23 | [Accent Reply](jam-j76.en.md). One octave reply on reserved channel 16 for a strong attack. Keep the receiver separate. |
| J77 | P2 | Melody derived from an LFO | Implemented in C23 | [LFO4 Shape](jam-j77.en.md). Use shape, polarity and depth over eight or sixteen positions. The clock comes from the grid or hits. |
| J78 | P3 | Timbre variants on pads | Implemented in C23 | [Patch comparison](jam-j78.en.md). Play+ only. Switch between a synth patch and a draw. Test the result by ear. |
| J79 | P1 | Previous in Vary | Tested on all three emulated profiles | [Vary A/B](jam-j79.en.md) with held notes, change of source and Save on the chosen draw. |
| J80 | P3 | Phrase transformations | Tested on all three emulated profiles | [Invert](jam-j80.en.md#invert-intervals) reflects degrees in the track scale. Mirror reverses pitch order. |

## Reviews and trials

- **J20 to J22.** Fable high design review before the code. Keep the grid calculation outside audio, store the direction at the onset and re-arm Repeat on each touch. The first opinion on J20 asked for the protections restored by Undo to be taken into account. The fix compares the length and type of the steps before Fill and the copy. Touches that start on the grid stay with the grid, even above Matrix.
- **J21.** Favourable opinion subject to trials in both modes. The direction fits in one byte and the phase is shared by both Hits variants. The temporary menu provides three values. A mode change during a note, the range limits and non-chromatic scales remain to be tested on the machine.
- **J23 and J24.** Fable high recommends keeping the project format and the signed depths per assignment. For the palettes, reserve the alternative colours for Jam indications, keep the original intensities by default and check the contrast on real LEDs.
- **Slicer.** Prior Fable high review. Before Shuffle, check the complete player, the slices outside memory, the cancellation of PLACE and the consistency between Undo and the cuts. An analysis on the emulator does not allow any conclusion about the timings of the board.

## Working images

Release builds use Clang and the official images verified by the local builder. Each pair covers Play+ 1.3.0 and both Play 1.6.0 boards. The time columns give wall-clock durations under load, in seconds. The free bytes concern only the added block of each target, in the order Play+, RT1062, K66. A function placed at a fixed address can run out of room long before this block is exhausted.

| Lot | Code | Play+ / Play build (s) | Free bytes | SHA-256 Play+ then universal Play |
|---|---|---|---|---|
| J19 | `723df04` | — / — | 6836 / 5864 / 10476 | `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94`<br>`ca34784b56cf98a1836ea4555f5f3c35d02bc5742dce4da324245fba01c1fa03` |
| J20 | `422d1b8` | 32.8 / 74.0 | 6836 / 5864 / 10452 | `52d3c740bcc5bdf03c8aa890c8f7e5f33142d1ea7557a4b14ae6b00138a4d158`<br>`d96589b8c9ab77306c9a8f15fe8c5d84521a85e9aa2fa0719032e992756c333a` |
| J21 | `902bb8b` | 33.0 / 72.1 | 6836 / 5864 / 10452 | `a6d03cace47ff898b17ccaca75c0b922d21b754776cba97204a57600de6f3ded`<br>`ea90d231ff7f235c7600cb1434dd267f22cfb635981ec4d079cdbe919ff7d648` |
| J22 | `e643c5a` | 31.5 / 71.6 | 6836 / 5864 / 10396 | `24b2c4d83b5e89f138c36f5764a5f7f5b8daffcc55ab3c9742bd3389b93f1d41`<br>`20b32e76889763fcd7233891f11ad7e8bcb1d20b42de5341442fdec5d458d285` |
| J23 | `9f0f404` | 30.8 / 72.8 | 6700 / 5728 / 10332 | `633c1ae1d054b0fd78448b767463849f961d2a0a11bc1f3435ac2f2d82105e16`<br>`4be5cedc6cd34b9840f16f5ec180d69929be2ab2d6974fa89bd7b8bd58b228d3` |
| J24 | `d17e16f` | 40.5 / 93.0 | 6708 / 5744 / 10332 | `424bd27d288b2e28f571f5ab6b000376af1c1a93003379d8b671ddcfe6504120`<br>`7ac8eeb0beb51d0d71aa5affa8cbe40aea5c58cf4470dde005f6826ed339089c` |
| J24M | `3280afd` | 42.1 / 86.5 | 6676 / 5712 / 10244 | `8f082854adfde5318068b09431c4faf6d9700e02604cd93e84a13f545ba2d447`<br>`d7ebd984172488b368b8956a12cecee5c436a78f1aea14fb6e6a84d2218e20c9` |
| J25 | `fa12e67` | 26.6 / 63.6 | 4072 / 3428 / 10212 | `ccf881daed6811117dec85bdc503ad018baa9b29d22f5eb5ffbbc0952e943ce9`<br>`df908eca2a3ed34fd6a67ee46ad79d9c1e94ddd8adacec0eed10315e5c031529` |
| J25 | `23f4a24` | 24.0 / 54.7 | 3384 / 2980 / 9580 | `eca1c2eee6aa4cc997249003941ce6d66b343756fdf488c1b9ae5859a6e65e0c`<br>`5ff74d365a89bbb1aff992687f55aa55fc87cc4659f970bb54707fc28a8ffb67` |
| J26 | `29ef868` | 26.6 / 59.6 | 3616 / 3276 / 9836 | `dc9ca08deec49f23824b0eb054414a392d8b37156358f131d0b255de94cc2cc1`<br>`3331db85ffa66f7992f492569e105c373c4fec6a4883b55bfe6752ddd1657eb1` |
| J26 | `2dc1a01` | 26.5 / 64.9 | 3048 / 2980 / 9132 | `30c2c503f6e27d5909226fab583565750825298e1cc1530871b44e3f0b3b91b1`<br>`0626da2aec4437f91d6526115a4cc9e292be0e4f3fd294a39b1c7430af7b4c50` |
| J27 | `d71642b` | 26.3 / 58.5 | 2880 / 2532 / 9228 | `de81f4b1ae096a5448c7c3f3b9c1661350660128a572f643d7321c78002c1672`<br>`dd00caf53b9194bc0e8b3c3f55fd30032372df8ac4b72176e8ccf9c7859a2e85` |
| J27 | `10b0009` | 31.0 / 71.6 | 2264 / 2148 / 8468 | `e07578c6e03a47694a51b44b795f3811b9dd8c1938ed3d0bfe10235c7734fc03`<br>`08bb2acfc3d1ac1af24a2031fdfdd1db730ddc3d9277993430758a51a75b5b51` |
| J25 | `fe81192` | 35.7 / 79.1 | 3576 / 3036 / 9596 | `dd0cd056f0b54b4bd7e9ca327a42736cf03dcaa5c0cb1923d2dc38bf93c9d6c9`<br>`fb12be335b9c60c7141a4cf4a262d96cb8fc0b89615510f6f6d8a88f9d2d3f8f` |
| J27 | `b8fa81b` | 35.7 / 90.1 | 2568 / 2196 / 8668 | `c23359ad04cb99ba45dc6e0bf8d13d3695f7c1a8d361444b56e201191d11a024`<br>`b7fb1c4d31ab4ed2aded48b0f37de6769e987a16192f9b39ebdf83983f5d87fe` |
| J42A | `9abeaf5` | 23.5 / 53.6 | 2456 / 2052 / 8620 | `3913ff3920c28472a6d632ce596f8a5f0b5b186d50d3dfb661c4f20a7c260983`<br>`619f866a902c4f5eed8bd6a82055c4672cd7db68d81f6a865ce3da9bb41d4ee5` |
| J44 | `55b0a03` | 16.6 / 36.5 | 2312 / 1636 / 8396 | `884cf0c29e72ed120ddef14560ef9e1480420547bc130ffd0e8b55efc95bda97`<br>`d32a60345826ac21318e6aef269e56f9d93d79a6d4dad0911eb466f9fb544421` |
| J43 | `ca37ea0` | 32.0 / 69.4 | 2312 / 1636 / 8372 | `0f10512fea9f83069fa55a55d644889e4ab92a5db190b9ae5f72f6a5ca109ff7`<br>`4f294654325369dc26f7b0d2dec200038778d7a0a588798b8e433425c5182648` |
| A01 | `9ae180b` | 24.4 / 83.1 | 1904 / 1404 / 8092 | `c1e0cedfe35bfeb2bd986bb6e39d0f9a0fbe3bcf0658b68e47dd739445193582`<br>`87b35c47667bcebe219a5e96eb3c6876d3953bdaa09fae52d56ce9ed7d027fd4` |
| B01 | `603202f` | 35.4 / 80.9 | 1888 / 1388 / 8084 | `f17aca69cff0a071a02913d4d4a31a01c5267f452309dff6bd8df8b485af6f3f`<br>`7a0da01dfa5497df180862d7884b1a2958133d0b41d6136499a053067339f013` |

For each pair J20 to J27, the report gives zero bytes modified outside the authorised areas and 7 + 7 + 9 successful ARM checks. Each profile also passes the comparison with J19 on 1792 existing LFO configurations and 1536 USB blocks. These comparisons measure neither physical load nor musicality. The front-panel checks, the endurance trials and the restarts have their own verdict.

- **J20.** The `--stale` test fails on the first Play+ image and passes on the second for the lock and the invalid note. After a second reading, Fable high lifted its main reservation. A protection change during a Fill that is already held is still taken into account at the next gesture. The check runs outside the interrupt.
- **J21.** The second Fable high review confirms the phase shared by both Hits variants. The front-panel test pairs each emitted note with its end, even if Fill is released between the two.
- **J22.** The `--repeat` test reproduces on J19 the reopening of the preview at the second detent. Favourable Fable high review after checking the 10 to 14 range of identifiers, the shared routing of the two Fill modes and the handling of touches in the foreground. If all the sources are protected, the number of hits returns to the number of protected active positions. Unpinning does not automatically restore the previous density.
- **J23.** [ARM bench](../cfw/tests/test_j23_lfo.py) on all three profiles, 13440 comparisons per profile, 11 project formats and 10 session formats. MAP, removal, retrigger, filter depth at ±50 and the J23 → J19 → J23 round trip verified. The files, the voice and the transport are simulated. Fable high flagged the risk of a jump when switching during playing. The format stays at 2376 bytes and the LFOs start at byte 20.
- **J24.** All three profiles pass the [RGB check](../cfw/tests/test_j24_palette.py). Fable high recommends comparing the blue selection and the hit tints on LEDs, in particular the green of Blue-Yellow. The 5 to 1 ratio is that of the numeric commands. The temporary setting and the synth-specific colours still need work.

- **J24M.** The first Fable high review found an unfinished RT measurement without a USB left channel and the reuse of a stale window. The tests reproduce both cases on the first candidate and pass after the fix. The second review authorises the trials. On the integrated image, the [callback bench](../cfw/tests/jam_meter.py) covers the synthetic M7 clocks at 528, 600 and 720 MHz, K66 at 180 MHz, counter overflows and interrupts from the strip refresh. The [label check](../cfw/tests/test_j23_boxes.py) also verifies the fix for the truncated “100 %” in the six LFO cells, reviewed by Fable high.

## Cost of the isolated diagnostic

Measurements of code `e687656` on the J19 base, before integration of the other lots. The 146 objects recompiled to measure the stack are identical to the release objects. The diagnostic uses 64 additional bytes in `cfw_state`, which brings it to 232 of 256, with the last four bytes reserved on K66. The project format stays at 2376 bytes.

| Measurement | Play+ | RT | K66 |
|---|---:|---:|---:|
| Static stack of the end of measurement, bytes | 16 | 24 | 0 |
| Static stack of the banner, bytes | 40 | 48 | 48 |
| Static stack of `cfw_mod_tick`, bytes | 2696 | 2704 | 2704 |
| Unicorn passes added per block when Off | 7 | 7 | 7 |
| Passes added on a simulated block of 1451 µs | 91 | 94 | 71 |

The stack values concern one function at a time. The maximum across nested calls still has to be measured on the board. The [diagnostic](jam-audio-cpu.en.md) excludes the latency before entry and the final DMA copy. On K66, several masked ticks could reduce the displayed duration. The refusal counters cover only Echo pairs. Passes through Unicorn give no percentage of physical load.

## Validation caveats

Repeat ignores additional detents within the same touch. On RT, two traces with and without a new grip confirm a single Pulses entry. The first Back closed the DEVICE panel and the following Shift + Back undid the copy. The revised test distinguishes navigation from the Undo stack. It requires a single undo gesture from the home screen. The J22 replay passes on all three profiles, as do Follow and Fill Follow. All nine J24M front panel runs (polarity, palettes and options) also pass. The cold preview tests and the cut undo tests are isolated from the J24M images. [Private J24M kit](jam-j24m-install.en.md) reserved for offline checking.

<a id="intégration-du-slicer"></a>

## Slicer integration

The first J25 candidate brings together prerequisites J31 to J33. The following checks concern the images of the J25 line. The readings below distinguish the first prototypes from the later fixes.

- **[J25](jam-j25.en.md).** A first layout overflowed by 191 bytes on K66. Moving `slicer.c` into the font region was enough without pushing back the limits. A draw of three hits containing two identical slices could repeat indefinitely. After the fix, the [ARM test](../cfw/tests/test_j25_shuffle.py) passes 18 groups out of 18. Fable high confirmed the alternation of the only two permutations allowed in this case. The preview remains provisional.
- **[J31](jam-j31.en.md).** The pad before Play stayed silent on J19. After review, the player is initialised only for short samples held entirely in memory, including when a voice was already assigned. The [six direct checks](../cfw/tests/slicer_audition.py) pass. The level of the first trigger differs by 0.15 dB at most in the simulation. The next note gives the same data after Stop and after the natural end. The maximum observed between interrupt switches is 371, 374 and 376 emulated instructions. The disassembly of the called functions and their sixteen direct targets shows no loop, no allocation and no wait.
- **[J32](jam-j32.en.md).** The [cut bench](../cfw/tests/test_j32_cuts.py) passes 34 groups out of 34. The first variants revealed a missing lock, an empty placement and an error on clock overflow. The fix review checks the source change and the held steps. Local restore and global Redo use two different histories.
- **[J33](jam-j33.en.md).** The review favours the bounded traversal of the sensitivities. On the isolated prototype `22aa2f0`, the virtual Play+ passes 26 stereo checks and 18 mono checks. The setting keeps its 16 positions. The combined tests are separate.

**Initial J31 defect, fixed on the bench.** After the sample of the active voice is deleted on the reference virtual front panel, the player stays active and still reads the old PCM layout during the three observed blocks. The bench counts 768 reads on each profile. This observation does not demonstrate a read outside physical memory. It rules out any installation recommendation. The review also asked for a visible indication for files that are too long and for PLACE to close if its source disappears.

### Rework and second campaign

- **J25 and J31, `23f4a24`.** The preview player is now stopped before its PCM area is moved. Deletion no longer causes residual reading on the bench. A stock note keeps its voice. The three profiles pass 28 audio callbacks on the front panel before Back. The voice removal tests and the 15 pool modification sites are checked separately. After the Fable high review, an insertion at reduced capacity was tested on the three profiles. The refusal and then the success leave the bytes of the lower sample intact during playback. The progress function is simulated. Files of at least 256 KiB are flagged. The key tests show that Shift can recall the last panel on the home screen. The routing of Back to Undo has been fixed. A page change while Back is held needs a further check.
- **J26-b, `29ef868`, then J26-c, `2dc1a01`.** After the two Fable high reviews, the direct bench passes on the three profiles of both versions. The [J26-b front panel](../cfw/tests/vdev_fixed.py) confirms three replacements, one exception, Cancel, Undo, Redo, the tracking of new pads and pasting onto an empty pad. The SAMPLE page keeps the stock selection. The preview is graphical. The marker uses three bytes formerly reserved for ERODE. Projects that predate its removal remain to be tested.
- **J27-b, `d71642b`, then J27-c, `10b0009`.** Fable high asked for the global restart to be distinguished from the local phase. The tests cover a Play edge, a 100 ms interruption and the disappearance of the marker. In J27-b, New carried over the Drift counter of the previous project. After the fix review, New and Open restore cycle 1 and a filter value of 521 on the three profiles. The reset covers 272 bytes. Each track and each LFO has a distinct seed. [Emulation measurements and hardware protocol](jam-j27.en.md).
- **J26-c and J27-c.** Each pair of images passes the 23 build checks, the 15 interrupt tests and the comparison with J19 across 1792 LFO combinations and 1536 USB blocks per profile. The full front panel and stress campaign remains partial. No hardware results.

## Pause point of PR No. 6

**Experimental sources, with no validation on a device.** The [89 screenshots](screenshots.md) cover the beta and the prototypes. The [J25 kit](jam-j25-install.en.md) and the [J27 kit](jam-j27-install.en.md) remain local, reserved for examination on a computer. The public beta keeps its own set of 73 screenshots.

- **Slicer.** With `23f4a24`, the three virtual front panels confirm one entry per placement, one entry per shuffle, Undo from the home screen and Redo of the same draw. Shift + Back in the Slicer undoes a cut. The complete runs pass in 1155 s on Play+, 883 s on RT and 1029 s on K66. The Beat scenario on Play+ restores the cuts from before APPLY. An additional probe then reproduced the loss of the Back release during a page change. The fix `fe81192` keeps the owner of the key until release and passes the 24 Shuffle checks as well as the 34 cut checks. The playback check across the DMA callbacks also passes on the three profiles with this fix. The full rerun of this run was interrupted for the pause. Fable high gave a favourable opinion on merging the prototype. Reentrancy during a pool modification and preview interruptions remain to be tested on a device.
- **Drift.** A 16-bit counter caused a jump without a new attack. On K66, at speed 79, the filter went from 614 to 989 then 983. After review, `b8fa81b` uses a 32-bit addition. The continuous replay of 480910 blocks with a single attack gives 614, 609 then 612, in line with the reference. The 24 accelerated crossings and the six New and Open checks pass. The final Fable high review confirms the fix and asks for the memory headroom to be monitored.
- **J27-d integrated.** The three profiles pass the 23 build checks in total, the 15 interrupt checks on the Play+ image, the font check and the audio comparisons. The direct benches also pass for cuts (34), Shuffle (24), the lifetime of the player and its calls (18), the audio counter (10), Fixed Sample and LFO TRG. After a fresh virtual boot, the three J27-d front panels pass the TRG run in 37.5 s, 36.8 s and 42.7 s. The 149 objects recompiled to measure the stack match the build objects. The modulation state occupies 9844 bytes, of which 4076 are for Jam. The saved structure stays at 2376 bytes. The static stack of `cfw_mod_tick` reaches 2696, 2704 and 2704 bytes. These sizes do not give the maximum depth under nested interrupts.
- **To resume.** Finish the front panel runs, then replay on the final images the full endurance campaign, the 300 gestures, the boot protections and the simultaneous MIDI stress. The results of earlier candidates do not hold for J27-d. Check latency, levels, clicks, audio delays and note ends on a device. At this pause point the Step ARP overlap remained open. See [J42a](#j42a) for the follow-up.

## J42a

**Candidate [J42a](jam-j42.en.md) derived from `de660d9`.** Two working images for three profiles, with no change to project or format. The following tests concern the J42A release build. No tests on a device. The [J19 beta](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) and the GitHub status of [issue No. 2](https://github.com/Malakof/freeplay/issues/2) are unchanged.

### Step ARP and Slicer

At 120 BPM on Jack 1, chord 72 for 270 ticks then 60 in Up 2 Oct for 480 ticks, without Stop. The 128-sample blocks are observed at the driver input. On J27-d, the high note from 370 to 396 receives a foreign end at 389 on Play+ and 387 on the two Play boards. On J42a, both ends arrive at 396. When the second chord is moved to another track on the same channel, the first end does go out before the generated end. An external receiver may handle unisons differently.

| Profile | Stock expiry return | Measured base and step | Two tracks, blocks of high On then two Off |
|---|---|---|---|
| Play+ | `0x6010d7f2` | `0x20029e68` → `0x2002fd4c` | 829, 849, 855 |
| RT | `0x60070e56` | `0x2001a5cc` → `0x20020444` | 828, 845, 854 |
| K66 | `0x4b244` | `0x2000e060` → `0x20013ed8` | 828, 845, 854 |

- **Provenance.** The stock dispatcher passes an eight-byte message in a 24-byte record. Check the exact return of the indirect call before reading the device and the step. The search for direct calls to the insertion finds two sites per profile, one for notes with a step pointer and one for CCs with a null origin. Alignment within the 64 steps of the same row of the current buffer is checked without dereferencing the source. An unknown return keeps the previous handling. Any new stock image requires a new check.
- **Scope.** Only an upper pitch that has actually been moved and is absent from the inputs, including one-note arpeggios. Let it through if the eight chord slots are taken, if the pitch is folded, if the step is outside the row or if the provenance is unknown. Keep the inversions and the priority of the channel ARP. At most three additional deferred ends per voice, flushed on extinction, replacement or Stop. The fourth surplus end passes through. The Loop history, its saturation and its freeze play no part. The release velocity of the deferred ends stays at zero.
- **Evidence.** [vdev_step_octave.py](../cfw/tests/vdev_step_octave.py) compares the site bytes and the table entries of each image, injects expiries into the stock dispatcher then plays the reproduction on the virtual front panel. Coverage of zero velocity, the wrapping counter, unison, the ninth entry, Stop and replacement. The direct inputs also imitate a pad held before or during the gate, on Jack, USB and Play+ synths depending on availability. The full-transport evidence for this new scenario covers Jack. On MIDI 2 at steps 2 and 3, the high note from 1332 receives both ends at 1358 on Play+, and the one from 1329 receives them at 1355 on the Play boards. On two tracks sharing the channel, the independent end can still cut short the note of the other track. Separate the channels if necessary. Still to be tested are Pulses step substitutions, stock eviction, pattern changes and hardware. The row address alone does not give a generation number for the pattern.
- **Slicer.** J25 and J32 show “Release steps” while a step is held. J32 also distinguishes “No cut undo” and “Source changed”. Preparation remains available after release if the source is unchanged. Shuffle could already report a stale signature. Editing a step during Pulses already displays “Pulses off”. These last two paths are kept.

### Budget by region

**Free** bytes according to the compiler and linker reports. The order is Play+, RT, K66. The added block and the reclaimed regions are not interchangeable. The fonts are counted after relocation of the stock data.

| Region | Play+ J27-d → J42a | RT J27-d → J42a | K66 J27-d → J42a |
|---|---:|---:|---:|
| Added block | 2568 → 2456 | 2196 → 2052 | 8668 → 8620 |
| Resident code area shown in the report | 3599 → 3599 | 2244 → 2204 | not shown |
| Automatic names | 261 → 261 | 3199 → 3199 | 1421 → 1420 |
| Logo and associated resources | 715 → 671 | 5146 → 5146 | 8207 → 8207 |
| Fonts 1 and 2 | 0 and 1 | 0 and 0 | 0 and 1 |
| Font 3 | 39643 → 39543 | 20431 → 20323 | 1 → 1 |
| Font 4 | 92232 | 92232 | 55976 → 55712 |
| Font 5 | 16612 | 16612 | 16612 |
| Increase in usage across these regions | **256** | **292** | **313** |

Font 4 is already in use on K66. Keep the resident entries and fallback paths, the K66 guards and the branch limits. For each new lot, compare the linked sections by region before moving foreground computation or the interface into an available region. Check the fonts, the three profiles, the paths without the added block and the latency. Watch the RT added block as a priority. No budget for future features is secured.

- **RAM.** The 149 object files recompiled for the measurements are identical to the release objects. On K66, 901 of the 967 code sections are paired with stack frames. The other 66 belong to the guards, 65 in `k66_g_k66_guard_stubs.o` and one in `k66_w_guard.o`. An unpaired section does not prove a zero stack. Modulation state 9844 bytes, Jam 4076 of 4120, global state 232 of 256, saved structure 2376. No permanent byte added by J42a. The streaming reserve and the heap do not amount to a free extension of Jam.
- **Static stack.** `cfw_mfx_msg` 128 / 136 / 136, `cfw_art_defer` 32 everywhere, `cfw_art_tick` 64 everywhere. `cfw_mod_tick` keeps 2696 / 2704 / 2704 bytes. Isolated trial of the Fable recommendation to move `load` and `load_ws` out of the body of this function. The ordinary frame drops to 304 / 312 / 312, but the call to `load` adds 2576, which gives 2880 / 2888 / 2888 before its own calls. The RT added block loses 328 bytes in this comparison with otherwise identical code. Trial discarded. The maximum stack with interrupts remains unknown.
- **Audio.** 23 ARM build checks, 15 interrupt checks on Play+, fonts and, per profile, 1792 LFO combinations and 1536 USB blocks compared with J19. Direct benches for Shuffle (24) and cuts (34), Fixed Sample, TRG, LFO, palette, audition and counter. These comparisons verify the numerical results. Time the peaks and the masked section on the board when eight rows emit the same pitch.
- **MIDI.** One simulated hour per profile, 1938 cycles and 1240320 blocks. 15502 Jack pairs and 15501 USB pairs, 5814 CCs per output. The K66-specific UART4 test observes 144 bytes for 48 ends and 147 with CC123. The other two boards do not have this UART4 bench. These counts measure neither latency nor sustained throughput over a cable.

### Supplementary review and J42b

The 21 targeted tests pass, including the two J19 traces after Stop and the unison and inversion checks. `vdev_midifx` also passes on all three profiles, including the Play+ internal synths. The replay of the combined Echo and Step ARP scenario after Stop distinguishes a note end coming from the same row (deferred until the high octave) from a lone message or one from another row (end of the echo). The two images contain Play+ and the two Play profiles respectively. RT and K66 therefore share the same container hash.

The [J42b bench](../cfw/tests/vdev_j42_limits.py) reproduces the limits of J19. With four interrupted groups of eight notes, the fifth evicts the oldest. A note end at 8.36 s passes. In Echo alone, an old note end still passes through the echo. Two identical echoes can lose the last eight blocks of the second depending on the receiver, which is about 23 ms. In inversion (styles 29 to 32), a pad Off at the same pitch stays deferred and loses its release velocity. The 73 checks characterise the current behaviour and its limits. They do not validate a fix for these three situations.

Across 1536 origins per profile, the masked section of `cfw_art_defer` without a collision rises from 59 to 69 ARM instructions. The maximum observed with eight notes at the same pitch and a misaligned origin is 185 / 193 / 193. A full expiry with a collision on the last track rises from 1200 / 1224 / 1209 to 1346 / 1386 / 1371 instructions, excluding drivers. The separate `cfw_art_msg` window reaches 1389 / 1391 / 1391 with seven entries and eight earlier note ends per track, which is unchanged. These are emulated instructions with no conversion to CPU load.

**J42b decision.** Fix the note-end confusion in Echo alone and the ownership confusion in inversions before adding emitters. For two echoes at the same pitch on the same route, no voice identifier travels on the wire. Compare merging and independent release on receivers that count notes and on receivers that cut immediately. In the meantime, keep the documented behaviour and do not increase the polyphony. This limit concerns J41, J51, J52b and J69 in particular.

**Plan review.** After the second adversarial review and the corrections, the third pass by Claude Fable high lifts the four objections to the plan and accepts J42a in emulation. The wider campaign revealed that the last character of J42A is truncated in the version label on all three profiles. The next number, J44, fits in the buffer with three characters. The visible width of the display is a separate constraint.

## J44a

**[Project loading](jam-j44.en.md).** The prototype `55b0a03` incorporates J42a. The [ARM bench](../cfw/tests/test_j44_sets.py) compares missing settings against J19. The eleven project formats and the ten resume formats pass on all three profiles. Recognised Fixed and TRG options survive a project change. A frozen loop stops masking its row as soon as the project loads. The two active notes of Loop and Step ARP each receive a single note end at the next audio block. The menu preferences stay in memory and the active transformations return to rest. No field added.

### Factory projects and transitions

The [front panel bench](../cfw/tests/vdev_factory_projects.py) loads each demo through **File → Open Project** on a copy of a blank virtual card with no auxiliary file of the same name. Each profile uses its own boot, tied to the hash of the J44 image. The demos, the cards and their data remain private.

| Profile | Successful opens | `settings` modified in the working copy | Cumulative case durations |
|---|---:|---:|---:|
| Play+ 1.3.0 | 27/27 | 20 | 849.1 s |
| Play RT 1.6.0 | 18/18 | 18 | 527.5 s |
| Play K66 1.6.0 | 18/18 | 18 | 711.3 s |

The 18 shared demos also appear among the 27 on the Play+. The nine Play+ exclusives stay on their model. The checks cover 352 patterns, 402 variations and 3313 WAV files from the distinct `samples/` folders. The eight ancillary WAV files of House are checked in the original tree and excluded from the count of its pool. The hashes of the source files, the copied folders, the patterns, the variations and the working WAV files match. The 2376 bytes of Jam settings stay identical to the defaults of a clean boot. The working copy of `settings` changes in 56 cases. Its functional and sonic equivalence remains to be verified. The test opens the projects without starting playback.

**Front panel and MIDI.** On all three profiles, the [transition test](../cfw/tests/vdev_j44_transition.py) displays the menu during a held chord. The end of note 38 reaches the driver at block 319 for an attack at 318. Each of the eight attacks has a note end. After **New Project** and separately **Open Project**, Latch is disabled and no retrigger occurs during the 620 ms observed. The test prepares the ARP setting in memory then plays the keys through the front panel. On Play+, the indicated route is 0 but the keyboard plays on the internal synth, route 32. The bench follows the effective driver. The release comes from Menu. The fallback path `drop_latch` remains to be exercised without this press.

**Loop.** The three `--loop` replays keep the loop frozen until the project is selected. The four emissions of note 60 have their note end. The same row replays only the saved note 69. In total, the three variants of the transition bench pass on all three profiles.

**Regressions.** The replay of the 24 targeted note and release scenarios passes on J44, as do the 31003 Jack and USB pairs per profile in one simulated hour. The version line in memory contains the full suffix but the drawing cuts it off, including after selection. The refused file warning was [captured on a virtual Play+](../screens/jam/j44-settings-unsaved.png).

### Saving and resources

**Protection.** J19 and J42a replaced a file with an unknown signature at the first edit. J44a keeps a file that was opened then refused, after two edits, a restart with a valid working copy and a save under the same name. The same rule applies if another destination contains unrecognised settings. A new destination receives the current values. `Settings unsaved` is offered until the interface is ready, up to a limit of 254 attempts. A longer valid file keeps its tail during an in-place write. [Cases without a guarantee](jam-integration.en.md#compatibilité-des-sets) include open failure, name collision and generation change.

**Cost measured against J42a.** In the order Play+, Play RT, Play K66, the added block consumes 144 / 416 / 224 more bytes. K66 also recovers one byte in the automatic names. The margins of the other regions in the J42a table are unchanged. The 149 measurement objects are identical to the local production objects. `struct jam` stays at 4076 bytes, `cfw_mod` at 9844 and the file at 2376. No additional permanent storage.

**Stack.** A first build nested the two read areas, with 5208 / 5216 / 5216 bytes for the `cfw_mod_tick → load` path. With `load_ws` isolated, the main loop requires 304 / 312 / 312 bytes. The two successive reads use 2536 / 2544 / 2544 and 2576 bytes respectively. The largest subtotal is therefore 2880 / 2888 / 2888 bytes. Compare these compiled frames whenever the optimisation options change. The file system calls, the audio interrupt and the real peak on a device remain to be measured. No card read added in an interrupt.

**Code review.** After reading the results, Fable high lifts its reservations about demo loading and the release by Menu. The verdict is favourable in emulation. The Loop replays and the Open replays with Latch were verified separately after this opinion. The code confirms that `mute` reflects the grid mutes and solos for Loop, `write` designates the next entry of its cleared history and `classic` returns the Perform pads to their original behaviour. None of these fields activates an effect on a new project. Before release, handle the open error, measure the real delay of the warning and recheck the stack. Editing a new format waits for protection against resume copies from an older generation.

## J43

**[Name and version on the front panel](jam-j43.en.md).** The prototype `ca37ea0` starts from J44a. The lots follow musical and technical priorities, regardless of their number. The code assembles the 1.3.0 or 1.6.0 base and the FreePlay 1.0.2 suffix from a common revision. The menu uses a separate label. No change to gestures, to the project loader or to the format.

On J44, the six observations per profile after selection show the text cut off while the string in memory is complete. On J43, all three profiles show the name, the lot number and the base in full, including after selection. The [front panel bench](../cfw/tests/vdev_fwpage.py) checks the system string, the drawing commands, the animation, the return to the list and the screen saver. The 14 checks pass on each of the three profiles. The six captures, before and after selection, were also verified visually. The automatic check of the animated page starts 100 ms after the click. The earlier baseline and the check of the selected line lifted the objections from Fable high about legibility.

The 23 build checks, the bench for the eleven formats and the ten resume formats, and the LFO and USB comparisons pass. The 149 measurement objects match. The structures keep their size. On Play+, the resident code margin falls from 3599 to 3571 bytes. On RT, it stays at 2204. On K66, the added block leaves 8372 bytes, which is 24 fewer. The 63 demo opens and the MIDI endurance run of the J44a section remain attributed to their image. General qualification, the grouping of settings and the visibility of active parameters remain open.

## A01

**[Wave A guide](jam-a01.en.md).** The code `9ae180b` follows the merge of J43 into J44a ([PR no. 9](https://github.com/Malakof/freeplay/pull/9)), then of the whole into `main` ([PR no. 8](https://github.com/Malakof/freeplay/pull/8), `ee5604a`). No change to the format, to the available voices or to any saved preference. The reports below concern virtual machines.

### Settings protection

- After a single open error on read, the previous version treated the file as absent and rewrote it at stop. On the emulated FAT card, A01 moves from reading to exclusive creation. A refused creation gives **Settings unsaved**. A target that is recognised or that Jam has just created can be rewritten in place. No fallback by truncation.
- An explicit save under another name first resolves the case of a project with no settings file at boot. The first fix let **Save As** from `Probe` to `probe` modify the same file. The test failed before and after the save delay on all three profiles. The correction relies on the result from the file system. As long as the source remains uncertain, only a new file can receive its settings. The original software can replace the contents of an existing project, which would leave old settings on those contents. Always choose a name that has never been used.
- **New Project** at the root took over the settings of a project already named `Project`. The first edit changed the Sustain setting from 33 to 28 in the original. The three restarts of saved projects showed the path `/Projects` and the same operation 2 as New. Restoration now takes account of the first named session, the path and the working copy. An old project reopened at the root under the ambiguous name `Project` stays in the working copy until an explicit save.
- After three consecutive write failures, Jam offers **Save failed** until the display accepts the message. A new edit does not hide a persistent fault. The bench simulates 20 partial writes, the return to a complete write, then a new failure. Retries stay spaced 1.5 seconds apart at stop. A power cut during a write can leave an incomplete file. An empty file is protected. The working copy remains replaceable.

The [old formats](../cfw/tests/test_j44_sets.py), [FAT errors](../cfw/tests/vdev_j44_file.py) and [New from the front panel](../cfw/tests/vdev_j44_new.py) tests separate error injection, virtual card files and the user's gesture. The original firmware does not have to read the files that only Jam creates.

**First save.** The [virtual keyboard test](../cfw/tests/vdev_j44_first_save.py) passes on all three A01 profiles. After one edit then a simulated wait of 1.6 seconds, only the working copy exists. Confirming the proposed name `Project`, with no second edit, creates the settings file of the project. The 2376 bytes match the working copy. The keyboard rewrites the name even without changing it. An injection that omits this rewrite, or imposes a 31-byte name, loses the first save. The keyboard tested stops at 19 digits. Do not extrapolate to a third-party tool that would impose a longer name.

The twelve FAT checks and the six project creations from the front panel pass on these same images. Three additional transitions per profile were injected into the handler on a virtual card with no prior failure. A missing source is created in exclusive mode during a save under a new name, with no creation during a simple project change. A simulated read error preserves both files. A card that fills up during the write can leave an incomplete file, which is then protected. Retry under another name after freeing some space.

### Playing and note ends

The tests before the fix lost the velocity 77 release of a live pad during a reversal. The [MIDI probe](../cfw/tests/vdev_j42_limits.py) exercises all four styles. The [expiry bench](../cfw/tests/vdev_step_octave.py) checks the row, alignment, pitch, channel and port. The physical sequencer scenario runs through Jack. The direct calls on USB and on the Play+ synth use the real expiry handler and a test record.

The Fable review led us to keep at most three extra note ends, to let through the note ends of full eight-entry chords and never to read the contents of an old step pointer. A buffer change or an uncertain origin during Pulses can cut a note short. The behaviour of Echo alone and the priority given to the first deadline of two identical echoes remain as in J19. Receivers that count voices and receivers that stop all identical notes at the first note end still need comparing on hardware. [Issue no. 2](https://github.com/Malakof/freeplay/issues/2).

**Menu.** The tests look for the labels of the version actually loaded. The 18 controls use their existing bindings. [The front panel bench](../cfw/tests/vdev_jam_context.py) observes the message sent and drawn, the output during playback and the note ends by pitch. [The port bench](../cfw/tests/vdev_jam_ports.py) places USB before Jack. The last observed output is cleared when the project changes.

### Size and tests

| A01 measurement | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Added block, free (bytes) | 1904 | 1404 | 8092 |
| Extra code and constants against J43, modified regions (bytes) | 848 | 804 | 812 |
| Static stack of `cfw_mod_tick → load → valid` (bytes) | 2948 | 2960 | 2960 |
| Static stack of `option_changed` (bytes) | 56 | 64 | 64 |
| ARM build checks | 7/7 | 7/7 | 9/9 |

The 149 measurement objects are identical to the objects in the images. On RT, the in-place `cfw_mod_tick` function leaves 324 bytes out of 2040. Jam stays at 4076 out of 4120 bytes, `cfw_mod` at 9844 and the settings at 2376. The sum of the frames does not measure the maximum stack with interrupts. The 15 interrupt tests passed. The comparison with J19 on each profile covers 1792 LFO combinations and 1536 USB blocks.

<a id="sortie-de-la-vague-a"></a>

### Wave A exit

**1a in emulation.** The 141 runs of the regression plan passed on the A01 images from `9ae180b`. Each virtual environment was matched to the profile and the hash of its file. The same Play file contains the RT and K66 images. The two processors were run separately.

| A01 check | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Plan suites, including boot guards | 47/47 | 46/46 | 48/48 |
| Front panel gestures, seed 1802 | 300 | 300 | 300 |
| MIDI pairs, 3600 simulated seconds | 31003 | 31003 | 31003 |
| Pairs on eight tracks, 72 s of the sequencer and three transports | 4608 | 4632 | 4608 |
| Factory project openings, outside the suite count | 27 | 18 | 18 |

The 63 openings cover 18 shared projects and nine specific to the Play+. The extra checks cover eleven project file formats and ten working formats, twelve FAT cases, creation, the first save under the default name and the restart. Loading does not guarantee that the audio content is reproduced. The sequencer test runs through Jack and USB, with the internal synth on Play+. The two UART checks specific to the K66 passed.

**Scatter and Swap selection.** The old front panel scenarios counted from the end of Randomize and reached Loop Velocity and Loop Gate. The [corrected tests](../cfw/tests/vdev_steps.py) start from the first MIDI type and check the label, the pads, the MIDI messages, the bytes written and Undo. The [playback](../cfw/tests/vdev_steps_live.py) and [front panel](../cfw/tests/vdev_steps_panel.py) tests are part of the 141 runs.

**Limit reproduced outside the plan.** With Repeat on the first step, [Cycles](jam-j14.en.md) also advances on every repetition. For 32 track starts, the probe recorded 56 extra advances on Play+ and 64 on each Play. B01 gives the same result. The automatic Fill in B01 has its own counter. The Cycles fix remains separate and comes before the J52 transposition. It must keep the reset after Stop, even on a direct hit.

**1b on boards.** Beta 1.0 requires loading factory sets and older projects with neutral defaults for missing settings, then the hardware and musical checks. Jam creations may be specific to it. Release and J29, J41, J51 and J69 depend on the board measurements. Slices 2 to 10 remain reachable in emulation. Project compatibility progressed in parallel with rank 1a. Going back to J19 serves only as a diagnostic on a copy. See the [set protocol](jam-integration.en.md#compatibilité-des-sets).

## J57a

**Phase study.** The [scheduler bench](../cfw/tests/trace_fill_order.py) observed on J43 the wraps of tracks 1 and 16, the rests, the −9 and +9 offsets, Repeat and the fast restart. With 15 steps against 16, the first track does not yet see the last track return to its start. A shared flag would take effect too late for some tracks. The system counter at byte 10 of the event does not follow offset tracks. The third redirection corresponds to the grid step. The first covers Repeat and the middle one includes the keyboard, even with live recording on a grid step.

On all three profiles, a 64-step reference at common speed ×4 gives 4112 grid passes and 36 Repeat retriggers over the first 257 ranks observed. On Play+, after the change from 3 to 5 steps with a −9 offset, two tracks had already played the eighth rank and the others the seventh. Go back to the manual Fill if synchronisation is lost. The figures come from the existing engine and from a review of the traces. The automatic Fill is not part of A01.

### Prototype B01

The [B01 guide](jam-b01.en.md) describes the gesture and the output. When a project opens, **Auto Fill** returns to **Off**. The project file stays at 2376 bytes. The option sets the period as a number of steps from one track, even a silent one. The hits of each track keep their offset. The grid advances the counter before the step plays. Repeat reuses the result and the keyboard never advances it.

**Fable reviews.** The traces ruled out the flag common to all tracks. A sum of lengths would miss two changes that cancel each other out. B01 therefore stores the sixteen lengths and compares them at each active block. The first code review revealed that a CC123 could reset the counter without a real stop. The [phase test](../cfw/tests/vdev_j57_bounds.py) reproduced the restart at the first step on all three profiles. The fix switches the automatic behaviour off until the next observed stop. The same three tests pass, including the opposite length offsets, the pending variation and the changed speed.

The [conditions test](../cfw/tests/vdev_j57_fill.py) observes the sample trigger, the Jack packets, the releases and the direction of Hits Mirror. The `--manual` option adds the Shift and Chance gesture during playback. It passes on all three profiles. The test distinguishes between the touch injected exactly on the step and the front panel control. An On Fill or Fill Follow preview keeps its manual control on the track concerned.

**Sequencer and front panel.** The [fifteen walkthroughs](../cfw/tests/vdev_j57_order.py) on B01 pass, five per profile. On each target, a 64-step reference produced 4224 grid passes and 36 Repeat retriggers. At ranks 191, 192, 255 and 256 counted from zero, the mask goes from empty to full, stays full then returns to zero. The lengths 15 against 16 and 16 against 15, the keyboard, Live Rec, Reverse, Perform, the variation and the pattern change were replayed. The [edit during playback](../cfw/tests/vdev_j57_panel.py) confirms on all three profiles the Stop to arm message, the rearming after an observed stop and the immediate cut-off with Off.

**Very short stop.** In the 1 ms scenario, Play+ observes the stop and starts again at the first step. On both Play boards, the foreground misses the stop and the reception of CC123 switches the automatic Fill off. The test checks that there is no stray accent. With 65 ms, all three profiles restart at the first step. These values describe the scenarios without defining a guaranteed delay. An injection that only prevents Jam from handling CC123 and misses the stop at the same time keeps the old counter on both Play boards. This fault was not reproduced with normal messages. Check external transport and fast restarts separately on hardware.

| B01 measurement | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Added block, free (bytes) | 1888 | 1388 | 8084 |
| Static stack of `cfw_mod_tick → load → valid` (bytes) | 2948 | 2960 | 2960 |
| Unicorn counter calls per block, option off | 200 | 216 | 205 |
| Same measurement while counting | 1011 | 1063 | 1053 |
| First step with header validation | 900 | 941 | 931 |
| Ordinary step | 108 | 113 | 102 |

The Unicorn values cover two separate entry points, `cfw_jam_audio` and `cfw_auto_grid`. They measure neither processor cycles nor latency. On each profile, Jam goes from 4076 to 4116 bytes out of 4120 and the modulation to 9884. The menu line also uses a 96-byte object outside Jam. The 149 measurement objects match those in the images. The fixed window of `cfw_mod_tick` on RT keeps 324 bytes. An isolated variant of the first version recovers 16 bytes in Jam by redistributing the display counters. It changes the RAM layout at boot. B01 keeps the layout of the global state. Measure the stack, the M7 arena, the K66 heap and the load on each board before release.

**B01 r1 results in emulation.** The 141 planned runs succeeded, that is 47 on Play+, 46 on RT and 48 on K66. Nine extra checks replayed the step moves. On each profile, the 300 front panel gestures completed and the 3600 accelerated seconds produced 31003 MIDI pairs. During 72 seconds of sequencer playback with eight tracks and three transports, the same tests produced 4608, 4632 and 4608 pairs respectively.

The 63 factory set openings succeeded, 27 on Play+ and 18 on each Play. The 33 format checks, 12 FAT file tests, 6 creations and 3 first saves succeeded. The board tests, the restart under external clock and the listening tests remain to be done.

## J72a

The [Line acceptance test](jam-j17.en.md) reuses the B01 firmware. The [bench](../cfw/tests/vdev_line_periods.py) and a second independent reading of the events confirm 407 pairs of note-ons and note-offs per profile across five scenarios. In All MIDI, tracks 1, 2 and 8 produce 211, 106 and 53 note-ons. The minimum periods observed are 35, 7 and 5. After the 210th note-on, the MIDI 1 counter returns to zero. After Stop and resume, the three tracks add 9, 5 and 3 note-ons. No change to the embedded code, the RAM or the stack.

The tests lasted 1596.79 s on Play+, 944.90 s on RT and 965.25 s on K66. These durations depend on the host load. The measured tempo remains 120 BPM. Fable withdrew the five design objections after reviewing the nine captures and the traces. Individual selection covers five note-ons. In All MIDI, the isometric keyboard can advance a track other than the selected one. Check the response of the pads and LEDs on the hardware, then listen to the accent feedback.

## B1S

The [J65a slice](slices/j65.en.md) builds on B01 and remains separate from B02. Both Fable reviews accepted the pins in PLACE, subject to a new measurement before integration. The 33 ARM checks passed. The virtual front panel was tried on all three profiles with a short mono loop in RAM. The protection of all occurrences survives a new shuffle, then disappears on leaving Shuffle. The mask takes eight more bytes in the Slicer. No project field added.

No simulated audio block was lost during Shuffle. The B1S losses occurred after Stop, on Undo then Redo, five then five on Play+, three then five on RT and zero on K66. The same two commands on B01 give the same counts. The Play+ control run also lost one block during a pause that replaced the refusal click. Time it on the board, test loading from the card and check the brightness differences by eye.

## B2S

The second [J65a](slices/j65.en.md) experiment combines the Slicer pins and B02 r1. The 149 pairs of build and measurement objects are identical. The cumulative size increase across the regions is 640, 808 and 806 bytes on Play+, RT and K66. There remain 1168, 580 and 7904 bytes respectively in the added block. Eight sections moved automatically on K66. The Slicer occupies eight more bytes of RAM. The settings file keeps its 2376 bytes.

After 23 seconds of virtual start-up, each profile ran in sequence within the same session a pin present twice, a refusal when all positions are taken, a valid shuffle and ten Vary seeds on Sample and MIDI. The agent's two Fable reviews conclude that the two coexist on these paths. The commands were sent directly to the Slicer functions. It remains to repeat the B1S front panel test on this shared image and to measure the stack, the audio and the latency. Do not add together the margins of the B2S and B2D variants.

<a id="revue-ergonomique"></a>

## Ergonomic review

[Study and decisions](jam-ergonomie-live.en.md) · [Control map](jam-ergonomie-live.en.md#carte) · [Combinations](jam-ergonomie-live.en.md#combinaisons) · [Eight rehearsals](jam-ergonomie-live.en.md#concerts)

The original text is kept in [2c72502](https://github.com/Malakof/freeplay/commit/2c7250211e65d894c6509a8ae76c2e93ea9c8ee7). The first overall reading and the four readings by family used Claude Fable 5.2 at high effort. They compare the two official manuals, the emulator images, the code, the tests and the separate studies. The 21 design notes carry the decisions and the acceptance checks. The model's opinion replaces no measurement.

| File | Verified finding or limit | Decision |
|---|---|---|
| J57 · [B01](https://github.com/Malakof/freeplay/pull/11) | A manual hold can end during an automatic pass. The prepared Pulses row remains an exception. | Distinguish the end of the hold from the return to manual mode. Do not rearm silently. |
| J14 then J52 · B1C test | On a first step with Repeat, the retriggers advance Cycles in addition to the grid. Keeping only the grid call site fixes Repeat but Live Rec can remove that call. On RT, two tracks of two steps stay in sync while the counters show 2 and 3. | Measure the visit before the note-on is possibly removed. Do not add the scale degrees before testing early, late and held hits. |
| J58 · B02 p2 test | All three profiles send the map of four pitches over Jack. Save during playback, Undo and Redo agree, with and without a restart through Shift + Save. The first Back closes the page. To record, check REC from the home screen. The first Live Rec bench could give a false positive. Strengthen the check of the 1024 steps by comparing the content, the playhead and the next Undo. | Keep the calculation outside the interrupt. On MIDI, a note without a Chord lock can inherit a chord. Refuse any ambiguous target and check the visual feedback when a refusal occurs. |
| J58 · limits | An injection after publication leaves the old proposal readable at 31 ms, until the check at 32 ms. An immediate Save refuses. Through the Chord encoder, the Major setting has already removed the proposal by the check at 2 ms. Changing bank on the panel removes the selection. | Separate a forged state from a reachable gesture. Check track and bank consistency, the interrupts and the real delay on the board before acceptance. |
| J79 and J28 | In emulation, Shift alone or released after the frame key can erase 64 steps of selection and bring the amount back to zero. | Do not assign Shift + lower left key (BG) to the draw. Check each press and release pair on its real page. |
| J72 then J59 | Periods 5 and 7 exist in Line. The Hits counter returns to zero after 210 note-ons. | Independent test before any RAM is added. |
| J65 and J34 | The pins in PLACE and the long analysis windows do not depend on the same mechanism. | Study the pins first on a loop held in RAM. |
| J29, J39, J41, J67 and J69 | Perform keeps only one active request. Loop has 32 entries and plays back one beat at most. The Pulses copy requires Stop. | Compare the current gestures first. No stacked hold without proof of fidelity and immediate feedback. |

**Second overall reading.** Fable 5.2 reread the 21 design notes and challenged three major points before this documentation was accepted. Tap again an original effect that stayed locked in Perform. Do not assign Shift with a frame key on J28, J55 or J79 before proving the selection on the exact page. Distinguish the [budgets per structure](jam-roadmap.en.md#ram-check-before-each-slice). These three objections are now incorporated.

The other corrections clarify the scope of the Live Rec bench, the silent interruptions of Fill, the mock-ups, the Arch 7 and Skip 5 combination, the invalidation of the seed when Type changes and the test of the pattern marker. For a stale Save, keep the seed and report the refusal. Muting a map that has become foreign keeps priority over holding the amount. The front panel bench also reproduced on RT a screen at 100 % after an effective cut to zero. On the B02 p3 study, all three profiles show 0 % during the message and 1550 ms later. The strict bench also checks the reading of the chord and the restoration of the 1024 steps by Undo.

**Verdict after corrections.** The third reading by Claude Fable 5.2 at high effort went back over the ten points of the second review, the 21 design notes, the two manuals and 17 captures. The documents can serve as a reference for development. The Perform unlock rule, the four J77 settings and the position of the counter ahead of the Live Rec filtering were aligned following this reading. On a stale source, Fable finally settles on cutting the amount to avoid playing a different proposal.

**Reservations before release.** Check with the button the double Save after a refusal, the resumption at the first detent, the amount that touches no note and whether the green tick is understood. Record on the board the stack and the duration of the audio masking. The eight rehearsals are scenarios to be played. Rearming Fill and the Pulses copy still require Stop. Line and Cycles are set through the menu. The ten minutes of continuous play remain to be demonstrated.
The physical and musical qualification and the eight timed sessions remain open.

<a id="retour-randomize"></a>

### Recalling the pattern after Randomize

In the isolated B02 p3 study, all three profiles stored four pitches (60, 62, 64, 66) with **Save** on the home screen after Note. **Session saved** confirmed the marker. The Vary Save wrote 60, 66, 62, 64. With the same selection of 64 positions, two gestures that end on the home screen produce different results.

| After writing the variation | Message after Shift + Save | Grid compared with the 16 initial rows |
|---|---|---|
| Back | **Randomization reset** | Written variation kept, on all three profiles |
| Back, touch Note without turning, Back | **Session recalled** | Initial pattern recovered byte for byte, on all three profiles |

The **Live Rec** label is present in both cases. On the home screen, the last parameter touched still counts. To cancel a single edit, use Undo. Repeat this test on the integrated lot and on the boards before inferring a guarantee for other versions.

## B02

**Integration test in emulation.** [Vary and Cycles](jam-b02.en.md) brings together three changes on B01. J58a adds the last Randomize type. The J14 fix moves the count ahead of the removal of a hit by Live Rec. The **Fill released** message signals only the end of the J57a manual gesture. The per-scale-degree styles of J52, Previous and the Shuffle pins remain separate.

| B02 r1 working image | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Sum of region size changes since B01, bytes | +1299 | +1352 | +1345 |
| Added block still free, bytes | 1808 | 1388 | 7904 |
| Measurement objects identical to the build | 52 | 47 | 50 |
| Local stack frames of `cfw_cycle_visit` and `cfw_cycle_step` | 16 and 24 | 16 and 24 | 16 and 24 |
| Frames of `cfw_rnd_apply` and `cfw_thin_apply` | 360 and 112 | 368 and 120 | 368 and 120 |
| Pitch read, step 1 then step 64, counter passes | 544 and 544 | 587 and 587 | 594 and 594 |
| Save of 64 MIDI pitches, depth observed from the call, bytes | 832 | 864 | 864 |
| Same Save, write window then restart window, counter passes | 5142 and 69 | 5142 and 69 | 5138 and 62 |
| Static stack of `cfw_mod_tick → load → valid`, bytes | 2948 | 2960 | 2960 |

Jam stays at 4116 bytes out of 4120. The two `thin_state` planes occupy 2088 bytes in total and are reused exclusively according to type. Modulation occupies 9884 bytes and the settings file 2376. The global state stays at 232 out of 256. Do not add these nested structures together. Generation happens in the main loop. The sequencer reads a pitch that has already been computed. The emulator counters include the original calls. They measure neither processor cycles nor latency. On K66 the protection covers global interrupts. The stack in the presence of interrupts remains to be measured on hardware.

**B02 r1 summary.** The 141 regression scenarios passed in emulation, including 47 on Play+, 46 on RT and 48 on K66. The 171 targeted tests and the nine sequencer runs also passed. The nine runs appear in both registers and are counted only once. For sets, the 63 factory openings correspond to 27 on Play+ and 18 on each Play. The 33 project format tests and the 12 name and FAT write tests passed. The P-Lock counter-test carried out in addition to these checks reproduces an error on all three profiles. Keep B02 as a control in emulation.

**What the reviews changed.** Two independent draws avoid biasing the first step. On MIDI, a chord can be inherited. Require an explicit note and an explicit absence of chord. A stale map must no longer play, including when Live Rec has changed the pitch read between two computations. The amount is then cut and the display returns to 0%. On an unchanged source, Save reuses the published map for audition. A proposal identical to the base or an amount rounded to zero keeps the seed. Two consecutive Save operations must allow the proposal to be recovered by adjusting the amount again. The Cycles counter tests distinguish the first grid step, keyboard hits and Repeat retriggers.

**Caution after Undo.** In the separate p4 test, all three profiles recovered the note with Redo when Randomize was opened at 0% and the page was then left without writing. With a Save at zero between the two, all three reported **No more Redo available**, with Vary as with the original **Sample In Folder**. Two Save operations with no change to the notes left two empty entries. The third Undo reached the previous hit. Use Redo before any Save. The **No change** message concerns the notes. Never remove an internal history entry blindly.

**Measurement precaution.** On K66 p4, a fixed 250 ms wait suspended the processor in the middle of a protected section. The [step map bench](../cfw/tests/vdev_j58_maps.py) resumes at the first input processing before the injections and checks the masks and the writes. It forces no value on the mask to obtain a pass. On r1, the Thin, Swap and Scatter comparison includes 27 map and result pairs per profile.

**Replay.** Keep a fresh virtual copy per profile, image and command. For [the grid passes](../cfw/tests/vdev_cycles_grid.py), replay Repeat, `--offset`, `--held`, `--late`, `--four`, `--direct`, `--modes` and `--styles`. In the [front panel bench](../cfw/tests/vdev_j58_return.py), compare the command without options with `--note` then `--wait`. Replay `--race`, `--zero`, `--empty`, `--history --control`, `--history` and `--history --stock`. The [cross bench](../cfw/tests/vdev_j58_cross.py) follows the track visits, the Cycles phase, the Fill conditions, the Jack events and the notes written. Do not infer validation on a board or a musical assessment from these tests.

### Transport and keyboard

The [combined bench](../cfw/tests/vdev_j58_transport.py) produced 3648 physical visits and 225 Jack pairs over twelve runs. Ten additional tests measured 3072 visits and 194 pairs, including a unison and restarts before Stop. The first counter-review rejected the evidence because of the probe changes. After a replay on RT and a re-examination of the controls, Fable accepts the return of the counter on the first lap. At 1 ms, RT and K66 disarmed Auto Fill. At 5 and 20 ms, RT saw the stop. These values describe the tests.

**Partial keyboard coverage.** Key 40 played 40 while the grid played 46. On the occupied step, the hit was not written and the grid continued. On the free step, recording removed a grid hit without shifting Cycles. In unison on RT, Jack transmitted the end of the key before the grid re-attack, within the same block. Removal on an occupied step remains undemonstrated. The behaviour of the receiver still needs a listening check.

### Stack and budgets

The local frames of `cfw_line_param` and `cfw_vary_live` each take 32 bytes per profile. `cfw_rnd_mod` takes 32, 40 and 40. The measured static segment of the Vary preview totals 208, 240 and 240 bytes. The 44 object pairs that were reread agree with the measurements. The last word of the global state serves as a guard on K66. The 24 raw free bytes therefore leave 20 effective bytes on this profile.

<a id="verrous"></a>

### P-Lock and Action 1

**Defect reproduced on all three B02 r1 profiles.** On MIDI, hold the step, touch Chance, select Action 1 and choose Rnd Note, then click the encoder. Despite **P-Lock added**, the third step triggered 66 and sent CC 74 with value 14 twice. After Action 1 was set to Play Step without removing the lock, the note stayed silent and the filter was sent once. The control without a lock replays the note. The first probe mixed the pad preview with playback. The replay flushes the events before Play and distinguishes the two.

A step built artificially without its own Chance value can also become audible again. This is a different case. The 33526 active steps of the 352 patterns of the 27 factory projects examined all had a Chance value and an Action value. None carried the P-Lock flag. The entry and Live Rec gestures that were checked also preserved Chance. Do not change the project format on the basis of this construction alone.


### Counter-tests and B02 decisions

The overall review went back over 171 targeted tests and 19 captures. It accepts the merge in emulation and refuses release. The transport bench must be replayed with a single version of the probe. The summary above corrects the swapped RT and K66 object counts. Both guides warn that writing by Live Rec can erase the proposal. The indicators and the return of Save to the home screen remain to be fixed on a new image. A tick does not prove that a pattern was saved.

**The P-Lock defect predates Vary.** The same front panel bench failed in the same way on A01, B01 and B02, three profiles per version. It distinguished the previews before Play from the transport itself. Over the 384 visits to locked steps across eight channels, B02 produced 363 intended sends, plus 252 attacks and 252 duplicate sends. After the first B2L p1 fix, the 363 sends remained and the 252 extra attacks disappeared. The 384 visits to the interleaved ordinary steps are identical. The Sample tracks on all three profiles and synth 1 on Play+ also reproduced the double application and the re-attack under Rnd Note. These tests do not measure the audible effect.

**Two distinct problems.** Even without a duplicate send, the twelve lost Rnd Cutoff CC draws in the matrix on all three profiles still changed the filter. The secondary filter actions produced none of the twelve modulations expected for each of pairs 2 and 3. This anomaly motivates a second fix. Avoid random actions on P-Lock steps in these versions. With Chance Always, the Play Step control applied the setting without a new note.

## B2L

Two [play guides](jam-b2l.en.md) accompany the lock fix and the Vary warnings. The first prototype, B2L p1, removes the unwanted attack. The second publishes the decisions of the three pairs while the controllers are applied and withdraws them when the lock returns. The third announces the loss of Redo on a Save where Vary has no effect and corrects the error signal. All three trial builds display B2L. Use the package hash to tell them apart.

On the three profiles of p2, the 48 visits per profile on the [CC bench](../cfw/tests/vdev_plock_cc.py) verified the draw of each pair, the note ends, the values after a failure and the step bytes. In the complementary matrix, the twelve Rnd Cutoff CC failures kept the expected value. Pairs 2 and 3 each made twelve draws across twelve wins and none across their twelve failures. The fifteen Sample and synth control cases reproduced the events and timings of p1. The edit preview remains separate from the transport. Rnd Repeat remains a special case.

With the filter active in C major, the p2 Vary map recorded 68, 61, 63 and 63 on the RT bench. Jack output 69, 62, 64 and 64, before Save and then on playback. The [filter test](../cfw/tests/vdev_j58_live.py) checks separately the writing of the pitches, the sequencer output and the return through Undo then Redo.

### Measurements for the B2L p3 candidate

| Measurement in bytes unless stated otherwise | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Sum of size differences per region since B02 r1 | +96 | +104 | +102 |
| Margin of the added block | 1736 | 1364 | 7896 |
| Identical measurement objects | 52 | 47 | 50 |
| Local stack frames for decision, send, Chance modulation | 48, 40, 56 | 48, 40, 56 | 48, 40, 56 |
| Static path for loading the settings | 2948 | 2960 | 2960 |
| Save of 64 MIDI pitches, depth observed from the call | 832 | 864 | 864 |
| Same Save, counter passes during the two protected windows | 5142 then 69 | 5142 then 69 | 5138 then 62 |

The local frames do not give the maximum stack height. The emulator counters do not give the real duration of interrupt masking. The Chance decisions borrow an existing state and release it on return from the controller application. The second bank can call the original modulator up to four times for each of the eight parameters. Measure this case on a board.

**Prototype identity.** The Play+ image has the SHA-256 `d65d689321dc11c3188935aba93fc337293ebfed2250d9ba6d88c3211dcdeed2`. For the two Play profiles, the shared package has the SHA-256 `430103ef85dc87fa9380effc2bfc11f1fb681289cbcbba432ce633c7f121b590`.

**Front panel.** Six trials on p3 confirmed that Save from the home screen with Vary active still writes the proposal, and that Save before Shift writes it from the first press. All three profiles restore the grid after Undo then Redo. At zero the message now states the loss of Redo. The new text does not prevent the empty entry in the history. The simulation of a source change at the moment of Save uses a deliberate injection. The three source refusal messages are flagged in red.

**Limits on values.** On RT, over eight laps of p2, placing Rnd Repeat on an ordinary note altered five CC 74 values of the neighbouring P-Lock. The variation followed the track carrying Rnd Repeat, even with no audible repeat. The same interaction was reproduced on p1. Until a verified rule exists for the original modulator, avoid Rnd Repeat on any track that requires exact values. In the ordinary trials without a lock, the p3 traces match p1 on Play+ and RT. On K66, the 96 grid visits kept their positions and their timestamps, with four repeats instead of six and different draws. Two p3 runs gave the same trace.

**K66, playback without P-Lock.** The first draw of the modulator uses the simulated time at block 15. On p2 and p3, the two SysTick reads explain initial values of 23294766 and 23294237 at the same millisecond. The preview seed is separate. The first difference at the modulator output affects Pitchbend and then the filter. The 93 generator reads on the grid are distributed identically. Each Repeat retrigger adds three reads. Across the 96 grid visits, the decisions and the presence of notes and controllers agree. The repeats come on top of these visits. The 98 note pairs of p2 and the 96 of p3 are balanced. The cause of the initial clock offset and the behaviour of the physical board remain to be determined.

**Keyboard.** On p2, all three profiles distinguished the selected row from the temporary playback row. In Live Rec, with the first step of MIDI 1 occupied, MIDI 2 empty and laps of 4 and 3 steps, the Loud style on MIDI 2 alone sent the MIDI 1 key at 124 on Jack 1, with nothing written. The control case without a style output 100. On RT, B01, B02 and p2 gave the same trace. On a free step under Loud, the velocity of 124 at the output left 100 in the step, which played back at 100 after Cycles was switched off. Keep the current rule in this prototype. For a predictable keyboard velocity, switch Cycles off before the take. Before any routing change, also try a second occupied track and several keys at once.

### Cross-check on the final filter value

**Regression on B2L p3.** In the eight-channel matrix, follow the last CC 74 received after a Rnd Repeat failure. The bench obtained five visits of this type per profile. Across the fifteen visits, B02 r1 sent two values and ended at 45. The first value was sometimes wrong. On B2L p3, a single send remains, but it ends six times at another value. Play+ and RT each sent 29 twice, and K66 sent 22 then 30. The draws and the timings can vary between images. The six discrepancies are observations from this run. They do not give a probability for live performance. Set the B2L p3 kit aside and do not enable Rnd Repeat on a track that requires a precise filter, even on a neighbouring note.

**K66 control case with an identical draw.** On the matrix without a lock, the simulator handles an interrupt at 158 ms from boot differently. Fresh starts reproduce both traces. In four separate trials, forcing the same starting value in RAM after initialisation, without touching the clock, made the traces identical for the two versions. The p2 value gives 1255 events again, including 310 Jack calls and six repeats. The p3 value gives 1231 events again, including 304 Jack calls and four repeats. This forced trial does not resolve the regression on locked steps.

**Integration review.** After reading the sources, ten captures and the registers, Fable accepts a draft PR. Its objection about the second send of B02 was confirmed after this review. The 141 regression scenarios and the 261 targeted trials that passed, including nine sequencer runs, did not cover this final value. Each of the three profiles supplied 87 results and 144 captures during these trials. The additional **Session saved** and **Session recalled** captures show the two confirmations. A lock message alone does not allow the track or the value sent to be deduced.

## B2D

**[Cycles by scale degree](slices/j52.en.md), isolated variant of B02.** On MIDI 1 in C major, choose Base, Up 1, Base and Down 1. A note 60 becomes 60, 62, 60, 59, then 60. Repeats do not advance the lap. A mode that often returns to the first step can change scale degree several times per bar. The styles use four existing menu lines, nine to twelve clicks from Base. They remain absent from B2L.

**Filter and chords.** Calculate the scale degree before the filter. With a C sharp written and the filter in C major, the sequence Base, Up 1, Up 2, Down 1, Base produced D, D, E, C, D. Up 1 can therefore seem to have no effect. In D major, the written note was already a D. The results 62, 66, 62, 59 and 62 for Base, Up 2, Base, Down 2 and Base verify the change of root. For chords, shift the chord root alone and keep the intervals. With or without the filter, the Jack reading gives 74, 78, 81 then 62, 66, 69 in arpeggio mode. The F sharp stays outside C major. To stay in the scale, try a monophonic line.

**Unison.** When the start of the new lap meets the note that is still held, the first sustained note drops from 215 or 216 to 43 or 44 blocks. The second keeps 344 blocks on all three profiles. The end of the first precedes the new attack in the event list of the same block. This list does not measure their separation at the physical output. Step ARP can still emit two note ends together.

**Scope.** The first 57 trials comprise 30 scale degree checks and 27 checks of existing behaviours. Three additional trials compare the filter in Base and Up 1 and measure another root. The note recorded at 40 can come back at 41 on the grid in chromatic. The effect of the scale degree after Vary still has to be isolated. Revisit the non-linear modes, the chords, the incomplete steps and the stack before any integration. The prototype keeps the P-Lock limits of B02. After the counter-review, nine replays checked the four keyboard styles, the order of note ends in monophony and the chords with and without the filter. The direct keyboard stayed at 40 with all four laps on Up 1. In the Step ARP trial, note 74 was retriggered before its end, then two note ends arrived together. Fable admits the isolated private study and refuses its integration into B2L.

**Budget.** The sum of the region size changes is 162, 152 and 148 bytes on Play+, RT and K66. Jam keeps its 4116 bytes out of 4120. The font2 area of Play+ has no margin left. The additional frame for the scale degree calculation takes 32, 40 and 40 bytes. The maximum consumption with interrupts remains to be measured.

## B2R

**[Repeats and filter](jam-b2r.en.md).** On the second bank, the lock must send the filter value determined for the current step. On B2L p3, a repeat effect from the previous note could still reduce this value after the Chance calculation. The drop follows the track when the Jack channels are swapped. A single programmed Repeat is enough to reproduce it on all three profiles. An audible repeat is not necessary.

### Fix and limitation

In [the lock handler](../cfw/src/mod.c), neutralise only selectors 9 and 10 of the previous effect while the filter parameter is sent. Restore the selector on return if the field still contains zero. Keep the authorised draw, the instrument table, the seven other controllers and the repeats of the ordinary note. Sample handling remains separate. No project or session field is added.

The byte of the playback object is identified from observations on the three base versions. On its own it is not enough to predict the filter value. The modification and the restore are not atomic. A concurrent write of zero would be indistinguishable from the temporary value. Check pre-emption and the stack in interrupt context on the boards. **The case of two ordinary notes remains open.** On RT, B02 r1 and B2L p3 reproduce the same five deviations in eight loops without a lock. On K66, nine ordinary visits of B2R with no direct cutoff draw changed the expected value with selector 9 or 10. Avoid Repeat effects on a track that requires precise values on every note.

### Reproduce on all three profiles

1. On [the two-step bench](../cfw/tests/vdev_plock_repeat.py), run `--plain`, the command with no option and `--fixed` on independent boots. Without Repeat, the three p3 control runs pass. With Rnd Repeat, the deviations on the affected track hit three, five and six visits out of eight respectively. The two fixed types 6 and 7 on grid 4 also expose the fault. The nine tests on B2R each give 24 silent locks with an exact CC 74 and paired note ends.
2. On the eight channels, follow every lock, including pairs 2 and 3. The 15 targeted Rnd Repeat failures end at 45. The 363 sends agree with the Chance decision and the modulator output, including 303 with no filter draw. All 61 neutralisations returned the selector by the very next parameter. The probes check 16 bytes and do not prove that no side effect exists.
3. On RT, the eight-controller control run transmitted 400 CC messages, including 192 applications across 24 locks. The five corrections keep the seven other controllers. The Randomize Velocity control at 100% gave 63 on the ordinary notes of MIDI 6, against 80 on the control runs. With Rnd Cutoff added, the driver received the three intended draws, 92, 33 and 29.
4. On the bench for step offsets and programmed repeats, the twelve locked steps per profile under Always each sent one CC with no attack. The ordinary steps were duly offset or repeated. This finding is limited to the first pass of this pattern.
5. The Sample player and the Play+ synth were compared over 15 runs. The events agree. On two K66 Sample runs, the strict comparison of the player failed with 89 readings against 90. The shared readings are identical and Stop is at block 77. Extending the window by 5 ms after Stop recovered block 113 identically. This check qualifies neither the sound nor the timing accuracy on a board.

### Differences between images

The Jack matrices of Play+ and RT reproduced the B2L p3 observations with the effect experimentally neutralised. On K66, the full comparison fails as early as block 58, before the first neutralisation at block 187. The 256 grid visits agree on their position, the block and the decisions. The 19 lock value deviations all concern authorised Rnd Cutoff draws. At block 618, the written value 45 gave 73 and the driver did receive 73. Requiring 63, drawn on another image, would have masked the modulator result. The control run without a lock confirms that the same initial value imposed in both directions restores the same trace on the pattern studied. The K66 measurements do not amount to a general equivalence.

### Cost of the fix

| Measurement in bytes unless stated | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Change in the added block since B2L p3 | +64 | +56 | +56 |
| Remaining in the added block | 1672 | 1308 | 7840 |
| Remaining in the names area | 122 | 3199 | 1331 |
| Local frame of `cfw_mod_lock`, unchanged | 40 | 40 | 40 |
| Static path for reading the settings | 2948 | 2960 | 2960 |
| Measurement objects identical at build | 52 | 47 | 50 |

The Jam, modulation, save and global state structures remain at 4116 out of 4120, 9884, 2376 and 232 out of 256 bytes. These sizes do not all add together. The maximum stack, the controller processing delays and the share of the audio interrupt remain unknown on a board.

The SHA-256 of B2R r1 on Play+ is `42fb88abab77883e6baeeace11ecbce26575643c9d63764ef6d61882ba469fad`. The digest for the shared Play RT and K66 package is `98a5f4abbf2d6c304c39c479a89529df177ba184a111361fdcca8f81567705c7`.

### Front panel, USB and synth

The virtual front panel reproduced the sequence from the [guide](jam-b2r.en.md) on all three profiles. A first probe assumed a zero value for an absent cutoff. A second probe edited the step before Play and no longer saw the lock. The last test checks that the second step is active and locked at launch. The driver sees a single value of 45. Pad preview is separate.

The [two-destination bench](../cfw/tests/vdev_plock_ports.py) exercises fixed types 6 and 7 on grid 4. Run the command with no option, then with `--six`. On Play+, add the same two tests with `--synth`. On each of the four passes of each test, the lock filter at 53 produced 35 on B2L p3 and 53 on B2R r1. This covers 24 sends to the USB driver on the three profiles and eight to the CC 105 macro of the first Play+ synth. The note ends are paired. This measures neither the bytes on the USB socket, nor the rendered sound, nor the other synths.

### Filter CC priority

**Keep the priority of the Randomize preview.** At 0% on Play RT, the lock at 91 arrives three times at 91. At 100%, the driver receives 107 three times, with or without Rnd Cutoff. The three draws of the step, 33, 90 and 89, are visible before the preview. The next note goes from 85 to 60. On B02 r1 and B2L p3, the note also goes to 60. On the lock, the first loop gives 107 then the next two give 71 under the effect of the previous repeat. B02 can also double the message. The test does not define the curve between the two extremes. Listen separately to the pair with Filter CC at 0% and to the preview with a chosen amount.

On the eight-controller pattern, the drivers receive 384 messages on Play+, 400 on RT and 424 on K66, excluding the global stop. In each of the three tests, the 24 locks transmit the eight intended values, in order and without an attack. The other messages come from the notes. On the two added profiles and the six panel tests on RT, the 102 locks give 438 applications. The 21 neutralisations restore the 16 bytes observed before the next playback. These counts partly cover the same passes.

### Start checks on K66

On the mixed eight-track pattern, the two unmodified images do not start on the same draw. Two controls and six simulations cross the start with the selector handling. With a common start, the decisions and the observed events match, except for 15 filter values out of the 121 locks with the p3 start and eight out of 121 with the r1 start. At block 618, the fix restores 63 instead of 47 with the first start and 73 instead of 48 with the second. The step is set to 45 and its filter draw is allowed. The aim is to keep this draw. The 6246 and 6248 modulation calls are compared separately for the two starts. The RAM forcing belongs to the cross-simulation bench.

### Ordinary notes with eight controllers

On Play+, three locked filter values change among 880 events in the trace between p3 and r1. Two sends of 29 and one of 30 return to 45. The ordinary note on MIDI 6 at block 574 sends 28 instead of 85 on B02, B2L and B2R.

On K66, this pattern initialises the modulation to 23419251 on p3 and 23419282 on r1. With the first start, both images send 85 at block 575. With the second, both send 28. The two controls that rewrite the initial value of their own image reproduce the unmodified playbacks. When the starts are crossed, six locked filter messages on MIDI 6 return to 45 in each of the two tests. The rest of the traces match across the 952 and 970 events compared respectively, including the repeats. The drop on the ordinary note is therefore reproducible on the previous versions. How this effect sounds has yet to be qualified. Do not generalise to any other sequence of draws.

### Real cost to be verified on the board

The second check of the build objects finds the six placements of B2L p3 and B2R r1 again. Only the `cfw_mod_lock` section changes size. It reaches 240 bytes. Keep the current layout. Adding 128 bytes in the `rnd.c` area would exceed the Play+ margin even though 1672 bytes remain in the added block. The 24 raw bytes of the global state leave only 20 usable on K66 because of the final guard word. The Jam structure has four bytes available. For Vary, the bench that writes 64 MIDI pitches on a grid of 1024 steps measures a window of 5142, 5142 and 5138 instruction passes. The stack differences measured from the call are 832, 864 and 864 bytes respectively, without preemption.

**Filter selector.** In all three objects, the calculator reaches the selector through another pointer to the same memory. Copying only the application's argument would therefore not be enough. On MIDI tracks 6 and 7, the 17 neutralisations observed among 1598 accesses include two reads at the same native site before the re-read and the restore. The nine instrumented windows give between 1776 and 2439 instruction notifications between the two writes, including the application and the Jack driver. The local cost added for a single filter with a ramp is five instructions on the compared path. The two counts have different scopes. Neither gives the duration in microseconds.

**Preemption.** The bench runs the audio callback without nested interrupts. The conditional re-read protects neither a reader that observes zero nor a concurrent write between the read and the write. The shared Chance state carries an earlier limitation. All three builds publish the step pointer before the decision mask. Check the contexts and priorities of all readers and writers, the nested calls and the maximum stack depth before any qualification. Simply masking the whole indirect call could delay the audio or the MIDI. B2R changes no priority and no mask.

### Campaign on the two frozen images

The 141 general scenarios pass on the three profiles, 47, 46 and 48 respectively. The one-hour simulation gives 31003 note pairs per profile. The eight-track sequencer over 72 seconds and three transports gives 4608, 4632 and 4608 pairs. Each profile completes the 300 stress actions. The in-depth Chance checks without an interface give 54 out of 54 on each. The 63 factory set openings pass, 27, 18 and 18. The 33 format checks, 12 FAT tests, six creations and three first saves also pass. Missing options stay neutral on the sets tested. Do not overwrite the originals. Jam creations may require this firmware.

After the real-time counter-review, an independent check of probe repeatability compares 154 locks with the expected values or the permitted draws. The Jack driver gives the 126 programmed values and the 28 draws. At block 187 on MIDI 6, the three profiles send 45 on B2R instead of 33, 33 and 22 on p3. These cases overlap with the previous benches.

The 270 targeted runs pass, with 90 per profile and 144 control captures per profile. This register groups nine controls on Repeat, nine step tests and 252 other runs. The nine step tests also appear alongside the 141 scenarios in the general register. Do not count them twice. The 432 test captures remain separate from the [gallery for musicians](screenshots.md). The nine repeat tests and the eight USB and synth tests gave the same results after the two test benches were reformatted.

### Counter-review of the candidate

**Criteria tightened after the review.** The 270 runs are not enough to prove that the effect is present on the lock or on the Redo state. The two tightened benches were therefore replayed without touching the images. The 30 comparisons below overlap with the campaign.

- On Jack, check the selector on entry to each lock, before anything is sent. In fixed mode, each of the two ramps reaches its track seven times on the three profiles. With Rnd Repeat, the MIDI 6 locks meet the two ramps three times in total on Play+, five on RT and six on K66. Without Repeat, no lock is exposed. The six tests with the effect fail on p3 and pass on r1. The six tests without the effect, three per version, pass.
- On return from Vary, the history bench now requires the exact grid content after Redo. On the three profiles, for Vary as for the original type, the six checks without Save recover the edit. After Save at 0%, the other six stay on the undone state. This last result describes a loss of Redo and should not be read as protection of the history.

**What the controls do not demonstrate.** The drop from 85 to 28 on the eight-controller pattern occurs on the note that carries the effect. For the transmission of the effect between two ordinary notes, refer to the separate bench without a lock. Do not attribute anything to the original version without a control on that image. The ordinary K66 trace fails the initial criterion of full identity between versions. The common-start comparisons and the two playback extensions after Stop remain complementary tests. A single front panel pass does not demonstrate that a ramp reached the lock. The tests do not cover every combination of offset, filter draw, reassigned controller or synth. Opening the 63 sets does not guarantee that every pattern plays back correctly.

The Fable high review accepts an experimental PR with these reservations. The counter-review of the selector test, the Redo test and the guides clears the requests for the draft PR and the private retention. The only controls with the original type at zero use the B2R image. The origin of the Redo loss cannot be deduced from this finding. Physical qualification remains open. The private Play+ file records the base commit, the local tree, the hashes of the patches and the absence of the RT and K66 images.

**Complementary check of ramp 9 on Play RT.** The two-step control sets Repeat type 6 and grid 4 on the MIDI 6 note and keeps Velocity at 100% in Randomize. The same configuration was played under B2L p3 and B2R r1 from independent starts. The step hashes, the settings and the preview seed match between the two images for each test. After the first visit without a ramp, the filter draws of the lock give 33 and 29, then 50 and 122 after a restart. The p3 driver received 22 and 19, then 33 and 81. B2R transmitted the four drawn values. The Play Step control finds 91 instead of 60. The note velocities are 63, then 40 after a restart, on both versions.

The initial criterion of nominal output on all ordinary notes fails here too. The note that carries the ramp goes from 85 to 28 on both images from its first pass. The analysis therefore separates this case from the lock. This additional check covers only one phase, four exposed draws and no audible Repeat retrigger. It establishes neither the independence of the draws nor the result on another machine.

### Simulated interrupt during the fix

The complementary test covers a single lock, MIDI 6 at block 187. On K66, the bench chose two moments to service an already pending UART4 request during filter processing. The image's handler touched neither the selector nor the monitored Chance context. When the intervention came before the re-read, the transmitted bytes do include CC 74 at 45. Artificially moving a SysTick call on each profile preserves the musical outputs observed. The clocks diverge and the execution paths are not all identical.

With the modelled reservation of 104 bytes, the stack difference from the entry to the decision reaches 484 bytes on K66 for UART4 at the low point. For SysTick at the low point, it reaches 480, 496 and 504 bytes on Play+, RT and K66. These figures exclude the callers, multiple nesting and the stack already committed at audio entry.

**Artificial write.** Replacing the selector with 9 just before the native filter reader is enough to turn 45 into 22 on Play+ and RT, and into 16 on K66. This write can also be lost just before one of the two stores. None of the handlers observed made this write. This control shows the possible consequence of a race. It does not prove that one exists on the machines. Check the other contexts, USB in particular, the priorities, the full stack and the timings on the board.

**Common-block comparison.** At the end of the series under the moved SysTick, the two RT playbacks are not at the same stage. The control stops with an audio request pending, while the other playback has processed block 210. The buffer differs on all 16 tracks. At the same block number, 208 and 209 on RT and K66, then 210 on K66, the hashes of the monitored areas match. The differences in full memory remain measurable. This comparison does not prove timing equivalence.

**Final bench checks.** The full replay of the 30 tightened comparisons from fresh copies reproduces the same test and log hashes. The three profiles also pass the 31 Randomize checks and the 26 generative checks. The Vary comparisons on ten seeds per bank explicitly start from dose zero for each seed. The logs of the generative bench and of Vary are identical to those of the first tests.

## Combined build checks

[C25 Test 1](#c25) prepares the first Play+ trial. C23 Test 1 used the exact C23 preview image. No physical result is recorded. Keep the two original Play profiles in emulation. See the [C23 source preview](https://github.com/Malakof/freeplay/releases/tag/jam-c23-preview.1) and its [results](#c23). The [C22 source preview](https://github.com/Malakof/freeplay/releases/tag/jam-c22-preview.1) follows [C18](#c18). Factory runs, board measurements and listening are separate from synthetic project tests. A new project can depend on Jam features.

### C25

[Source](https://github.com/Malakof/freeplay/commit/a748d7898d50877047e2f302ca13b5e5da12af5a) · [Play+ kit and recovery](jam-c25-install.en.md) · [Reproduce the checks](DEVELOPING.md#reproduce-the-c25-checks) · [C24 comparison](jam-j36.en.md#c25-streaming)

**Slicer.** The [Play+ panel comparison](../cfw/tests/vdev_slicer.py) starts with slice 8 selected. Turn the encoder one click right while holding a hit assigned to slice 3 and a whole hit. C24 gave 4 and 4 in that order. C25 gives 4 and 8. In the second test, the last cut sits near the beginning. With slice 1 selected, turning Sample Start from Home without touching it first moved Start to 64 on C24. C25 assigns slice 1 on that first click. One Undo from Home restores each edit. The new first-click route is specific to Home. On other pages open Start / End before turning.

**Streaming.** The [pump comparison](../cfw/tests/test_j36_pump.py) covers 152 paired cases across Play+, RT and K66, including Play+ stereo. Eight aligned voices at notes 108 and 119 miss zero positions in the short overload test. Four pairs still miss 6,384 at note 119. With eight independent streams C25 improves the worst voice and leaves the total unchanged. The [cost test](../cfw/tests/test_j36_cost.py) shows less total foreground work for aligned streams but a heavier first stereo tick for eight aligned voices on Play+. Hardware latency, sustained throughput and audio remain unverified.

**Build and compatibility.** The embedded checks passed on Play+ (7), RT (7) and K66 (9). The appended blocks have 9,744, 6,128 and 3,524 bytes free respectively. The [linked Slicer checks](../cfw/tests/test_jam_slicer_held.py) cover held and latched hits, both orders, track selection and Undo. The three virtual panels passed the two gestures and firmware identification. All 63 [factory openings](../cfw/tests/vdev_factory_projects.py) passed while stopped, 27 on Play+ and the same 18 on each original Play profile. No project format or default changed.

### C24

[Source](https://github.com/Malakof/freeplay/commit/ec6638ea66e66ad3c23f987d45dee8c297146828) · [Changes from upstream](jam-roadmap.en.md#upstream-changes) · [Local build](DEVELOPING.md#earlier-c24-test-1) · [Play+ trial and recovery](jam-c24-install.en.md)

**Build.** Play+ passed 7 embedded checks, RT passed 7 and K66 passed 9. The appended blocks have 10,352, 6,764 and 3,652 bytes free respectively. All three profiles passed the font checks and the J19 comparisons covering 1,792 LFO combinations and 1,536 USB blocks each. The 15 MIDI interrupt tests and 10 tool tests passed, including the independent linker comparison.

**Screen and controls.** All 15 [busy display checks](../cfw/tests/vdev_busy.py) passed on each profile. The 4,000-instruction stress case recorded extra scanner calls on all three. With a knob turning, the longest observed gaps between frames were 207 ms on Play+, 217 ms on RT and 190 ms on K66. The 50 ms rule gives pending frames priority. It does not guarantee a refresh interval or measure physical key response.

**Factory projects in C24.** All 63 [project openings](../cfw/tests/vdev_factory_projects.py) passed while stopped, including 27 factory projects on Play+ and 18 shared projects each on RT and K66. The original copies stayed intact. Patterns, tracks, sample files and metadata matched in the workspace. Its settings file can be updated by the loader. These tests do not establish playback quality or compatibility of Jam saves with earlier firmware.

**Slicing.** The [panel test](../cfw/tests/vdev_slicer.py) passed 56 checks on each profile, including changing a held step by encoder and pad and undoing the assignment. [Linked checks](../cfw/tests/test_jam_slicer_held.py) passed on all three profiles, including held and latched steps, early cuts, Shift, PLACE and Undo. C24 has two selection edge cases addressed in [C25](#c25) for turns from Home and mixed selections. Turning knob 7 without touching it first can select the last slice if the last cut falls unusually early. When holding several steps together, the fallback slice for an unsliced hit can depend on their order. Use the encoder on one held step at a time.

**Panel.** Each profile passed Firmware identification, MIDI effects (37 Play+, 26 RT, 26 K66), MIDI views (17 Play+, 14 RT, 14 K66) and the [draft checks](../cfw/tests/vdev_j63_drafts.py) for Loop and momentary Fill. The Play+ version screen reads FreePlay Jam C24 1.3.0, Build 2097. A fresh Play+ build from the published firmware source matched the emulated image byte for byte.

**MIDI.** Play+ passed all 40 [Randomize checks](../cfw/tests/vdev_rnd.py). The linked seven-mode sweep covered 21,504 saves and 86,016 missing-note probes across all three profiles. All six [Jack comparisons](../cfw/tests/vdev_j80_absent.py) matched between preview and Save. Mirror and Melodic Walk preserved the silent second step in a four-step phrase on each profile. The separate linked tests covered note presence, releases, Vary reset and project recovery.

**Samples.** All three [stereo checks](../cfw/tests/vdev_stereo.py) passed on Play+ from a fresh boot with a right-only signal. Both short and streamed waveforms appeared, and the short sample moved the meter. An initial run adding WAVs after boot selected the wrong folder. Opening Samples explicitly also passed. The import and binding portion of [the long path test](../cfw/tests/vdev_longname.py) streamed four files with paths of 76, 89, 102 and 114 characters. These checks cover import and workspace lookup only.

The Play+ pack test counted and loaded six samples in two folders and ignored a loose WAV. A second pack with just a loose WAV loaded none. This used a fresh copy of the clean boot and a separate virtual card with the test files. The first J35 check expected the old preview layout. After updating the fixture for the larger streaming metadata, the same firmware passed the preview checks.

**Memory and existing sets.** RAM version 30 discards earlier in-memory pointers. The settings format is unchanged. Play+ reserves another 16 KiB for longer streaming paths. The original Play profiles retain 6,840 bytes between the last streaming ring and the Beat preview area. The [pump test](../cfw/tests/test_j36_pump.py) still exposes missing positions with eight very fast voices and too few passes. Check real card throughput, timing and sound on the instrument.

| Local image | SHA-256 |
|---|---|
| Play+ 1.3.0 | `c90422cb32653b12c98bc8f5bdd485b03e09b5836bdf45edec804a35d333f251` |
| Play 1.6.0 RT and K66, emulation only | `14e5e0c9898472c7acad2cf57c20db7ada6bf0c62b771d7061739a2783c21311` |

Installation and recovery on hardware remain unverified. Earlier endurance results below belong to C23.

### C23

**Play+ Test 1.** A new Play+ build matched the preview digest below. The private kit separates the candidate from official recovery. The [first session checklist](TESTING.md#first-session-on-play) covers the hardware work still open. Earlier preview results remain emulator evidence.

[Firmware source](https://github.com/Malakof/freeplay/commit/9556d24b3baf087e4cb81cd164a64365fdb26e5a) · [Build](DEVELOPING.md#play-first-hardware-test) · [Private Play+ test kit](jam-c23-install.en.md) (local only, excluded from the release) · [Screenshots](screenshots.md)

The [nineteen controls](jam-roadmap.en.md#c23-controls) include three Play+ features. BeatRAM needs a fresh import. LFO1 Filter Locks targets VAP on Synth 1. Patch comparison keeps a temporary reference. The other sixteen changes target all three profiles, with separate receiver checks for the MIDI tools.

**Fill during playback.** Choose [Fill Mutate or Fill XY](jam-j63.en.md). Hold Shift and touch Chance without holding a step. Release Chance to return to the written rhythm. The physical Fill key opens the editor. Its second press applies the selected generator. Shift with Fill retains the original delete action.

**Compatibility.** RAM layout 29 discards stale pointers. Jam occupies 4,196 bytes inside the 9,980-byte modulation block. The saved settings remain 2,376 bytes. New options start off. Short loops use four retired keyboard bytes with a marker and complement. Missing or unrecognised values leave looping off. Keep a separate copy before using a new Jam project on older firmware.

**Existing projects.** The [factory test](../cfw/tests/vdev_factory_projects.py) passed all 63 openings. Play+ loaded 27 distinct projects. Each Play profile loaded the 18 shared projects. These checks cover loading and file integrity. They cannot tell whether a project sounds right. [Settings tests](../cfw/tests/test_j44_sets.py) exercised 11 project formats and 10 workspace formats per profile, including a factory set after a Jam project. New, a project with the same name and the first Save passed on separate virtual cards.

**Live changes.** The [Pulse Tools test](../cfw/tests/test_j61_publication.py) switched modes 400 times per profile across both manual Fill states. No interrupt observed a mix of old and new decisions. The [panel test](../cfw/tests/vdev_j63_drafts.py) used a stopped Sample row. It checked the source of each step while holding and releasing Chance, then repeated the gesture with the other release order. The five-hit preview returned to step 1 alone without changing the saved row. Discarding the draft also kept the next Fill on step 1.

**Physical Fill key.** The [generator test](../cfw/tests/vdev_fill.py) passed 16 checks on each profile. Opening the editor left the notes alone. The second press applied Scale Run, Harmonize, Bassline or Melodic Walk. Shift + Fill deleted the selected notes. Shift + Back restored the on/off states, notes and chords. The track selection was empty after this sequence. An earlier test toggled the previous row back on before selecting a different one. The corrected test checks the selection directly.

**Playback and recovery.** Each [sequencer run](../cfw/tests/vdev_midi_live.py) covered eight tracks and three starts over 72 seconds. Each attack had a matching release, with 4,608 pairs on Play+, 4,632 on RT and 4,608 on K66. [Safe start](../cfw/tests/vdev_safestart.py) and [300 panel actions](../cfw/tests/vdev_stress.py) with seed 1802 passed on each profile. We saw no fault, hang or reboot during the panel runs.

**MIDI load.** On each profile [accelerated MIDI](../cfw/tests/vdev_midi_soak.py) ran 1,938 cycles and 1,240,320 audio blocks, just over one simulated hour. The Jack output delivered 15,502 note pairs and USB delivered 15,501. A separate [K66 test](../cfw/tests/vdev_jam_uart.py) verified the order of the bytes at the UART driver.

**Panel checks.** The 26 focused runs covered all three profiles for USB Grid, Key Reply, weighted switching, TRG Half and Wander Home. Only the Play+ panel runs in this group covered Energy, ordinary Chain, Déjà Vu, XY 4×4, LFO4 Shape, Send CC, Accent Reply, both temporary Fill modes, patch comparisons and VAP filter locks. Separate runs covered both temporary Fill modes on Play RT and K66, Same Above and Contra Above on Play+, and the four Fill generators on all three profiles. Use the [individual guides](jam-roadmap.en.md#c23-controls) for the limits of each feature.

**Regression suite.** The 49 scenarios produced 141 passing runs across the three profiles after three replays. The [Jam context test](../cfw/tests/vdev_jam_context.py) expected the previous 21 menu rows. It now checks the exact count, name and position of all 28 entries. The three replays passed with the same firmware, including the checks on hints and note releases during playback.

**Build.** The embedded tests passed 7/7 on Play+, 7/7 on Play RT and 9/9 on Play K66. The appended blocks have 10,448, 6,860 and 3,500 bytes free respectively. The three font checks and 15 MIDI interrupt tests passed. The J19 comparison covered 1,792 LFO combinations and 1,536 USB audio blocks per profile. A fresh Git archive built with the [documented commands](DEVELOPING.md#c23-source-preview) reproduced both images byte for byte.

| Local image | SHA-256 |
|---|---|
| Play+ 1.3.0 | `4956f616abdfc29019d633a5387533437ab10476e40dcd8be4514ede4798f1b6` |
| Play 1.6.0 with RT and K66 | `0ed8fb70894801a2bc200c9d87711b141e4478f0cacd7d06ca4c8eab6aa08bc4` |

**Limits.** These are emulator results. Verify audio peaks, stack margins, MIDI timing, cable loss and the physical controls on each board. Check loop joins and patch levels by ear. A USB message captured at the driver does not confirm delivery to a receiver. Keep a copy of the project and workspace before changing versions. Read the [recovery warnings](jam-j44.en.md#what-happens-at-restart).

### C22

[Firmware source](https://github.com/Malakof/freeplay/commit/a30180a61fea797b0167316d789a0fb1748b1dcc) · [Build](DEVELOPING.md#c22-source-preview) · [Private Play+ emulator kit](jam-c22-install.en.md) · [Emulator results](jam-roadmap.en.md#emulator-results) · [Screenshots](screenshots.md)

Nine features completed their emulator checks. [Fixed Sample](jam-j26.en.md) and [project recovery](jam-j44.en.md) cover older sets. [Beat](jam-j35b.en.md) discards stale cuts. [Echo and ARP](jam-j42.en.md) handle releases after Stop. [Auto Fill](jam-b01.en.md) restarts the count on Play. [Vary](jam-c0r.en.md) and [Previous](jam-j79.en.md) keep session history available. [Pulse Avoid](jam-j61.en.md) and [Stack](jam-j62.en.md) publish the rhythm and the Fill policy together.

**Existing projects.** The [factory test](../cfw/tests/vdev_factory_projects.py) passed 63 openings on isolated virtual cards. Play+ opened 27 projects and each original Play profile opened the 18 shared projects. These are opening and file integrity checks. Sound still needs a listening test. New and the first Save under the default name passed on each profile.

**Recovery.** All three virtual instruments started from power-on with a synthetic project and an older working copy, displayed **Project chosen** and left both settings files intact during the idle check. The separate [30-second boundary test](../cfw/tests/test_j44_recovery.py) injected the clock and the file states. [Fixed Sample](../cfw/tests/vdev_j26_erode.py) used an injected legacy project, real panel edits, Save As and a fresh virtual reopen. No physical card was accessed.

**Performance controls.** All 16 Vary and Previous scenarios and 16 MIDI scenarios passed. The three A/B comparisons sent 90 matched Jack note pairs. [Pulse publication](../cfw/tests/test_j61_publication.py) checked 144 changes per profile. Six transitions exposed a mixed decision in C18. None did in C22. A separate [Stack sweep](../cfw/tests/test_j62_stack.py) checked 33,288 maps per profile.

**MIDI load.** The accelerated stress test ran 1,938 cycles and 1,240,320 audio blocks on each profile, just over one simulated hour. The Jack output delivered 15,502 note pairs and USB delivered 15,501 on each profile. The original K66 UART driver delivered all 831 bytes of the separate burst test in order.

**Playback.** Each [sequencer run](../cfw/tests/vdev_midi_live.py) covered eight tracks and three starts over 72 seconds. Each attack had a matching release, with 4,608 pairs on Play+, 4,632 on RT and 4,608 on K66. In a separate [panel stress test](../cfw/tests/vdev_stress.py), each profile completed 300 actions with seed 1802 without a fault, hang or reboot.

**Focused tests.** All 51 Beat, Pulse and Auto Fill runs passed, including a 15-step track playing against 16 steps. The 18 additional Vary and Previous runs covered MIDI history, reopening, touch after Back, context switches, a forced selection change and session recall. These checks overlap with the general suite.

**Vary limits.** On each profile a forced selection change at the start of the write left the grid unchanged and displayed **Source changed**. The original firmware had already opened an Undo entry, which can still cost a Redo. In a separate test, releasing Randomize in Fill and pressing Shift + Save back at Home recalled the original session. See the [limits of these checks](jam-c0r.en.md#boundaries).

**Regression suite.** The 49 scenarios produced 141 passing runs across the three profiles. The first run of the suite passed 138 of 141. On every profile the [Loop test](../cfw/tests/vdev_random_loop.py) selected Loop Velocity when checking Loop Gate because Invert had shifted the menu positions. The test now checks the displayed type before measuring each contour and also follows the new Sample menu positions. The original test failed the same way on C18. We replayed the corrected test on all three C22 profiles and on the same three C18 profiles. All six replays passed without changing either release’s firmware.

**Reproduction.** A second build from a clean Git archive matched both images byte for byte. All ten tool tests, including the comparison with LLD, both watchdog tests and the three font checks passed.

**Scope.** The three virtual profiles used separate boot states and virtual cards. No physical device or listening test was involved. The warm restart test called the reset routine directly with C18 state. It did not exercise a complete boot sequence. We did not remeasure MIDI interrupt masking on the final build or test a failed Beat insertion after a deletion. Keep a backup of both project and workspace. Format versions cannot date edits. Read the [recovery warnings](jam-j44.en.md#what-happens-at-restart) before testing a downgrade.

**Build.** The two release images passed 7, 7 and 9 emulated checks on Play+, Play RT and K66 respectively. All modified bytes fell inside declared regions. With the new controls off, all 7,800 C05 reference outputs per profile matched. The comparison with J19 covered 1,792 LFO combinations and 1,536 USB audio blocks per profile.

The appended regions have 400 / 9,688 / 4,428 bytes free in that order. The common memory header uses 236 bytes, Jam uses 4,116 bytes, and the modulation allocation is 9,900 bytes including Jam. Settings remain 2,376 bytes. Static stack records matched 1,042 / 989 / 984 linked sections. The 69 unmatched K66 entries belong to the guard objects, 68 in `k66_g_k66_guard_stubs.o` and one in `k66_w_guard.o`. This does not measure interrupt stack peaks.

- Play+ SHA-256 `c4c0cae6c72cf1a9e508a79dcfe8a748c477222cde0047f9c7725b4424c048dd`
- Universal Play SHA-256 `68c89aa265ecfab3fa1bde89ecd1b75258af0c4903710bc49efd43b34f026a40`

### C06 follow-up

All 63 factory openings passed on the [Vary Run build](jam-j60.en.md), with 27 on Play+, 18 on Play RT and 18 on K66. The tests used isolated virtual cards and verified that the clean boot files remained unchanged. They do not measure physical card performance or sound.

All 54 checks in the extended panel list passed after three corrected reruns. The original test expected 0% even after a clockwise click had moved the preview to 1%. It now checks 1%, returns to zero and verifies that Save preserves Redo. This count overlaps the earlier 36 targeted checks.

### C07

[Source](https://github.com/Malakof/freeplay/commit/d0894cc01b213500aa779f2a7f3c1403f6e8e99f) · [Guide](jam-j39.en.md) · [Private Play+ kit](jam-c07-install.en.md)

C07 also opened all 63 factory examples in emulation, with 27 on Play+, 18 on Play RT and 18 on Play K66. The projects ran on isolated virtual cards. This checks loading, not how the projects sound.

The 15 targeted panel runs passed across the three profiles. Each checked priority and reverse order, original Loop playback, Mirror with a missing Note, MIDI Mirror and Sample Mirror. Sample checks cover settings and preview data. The 32-entry history still has a worst-case burst of 992 moves in the synthetic stress test. The longest single masked section measured 389 / 390 / 390 ARM instructions in that test. Measure time on the instrument before relying on this result.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 192 / 500 / 6,536.

- Play+ SHA-256 `98b1ef88163e8b9742ff4500866a7e5f1c1f547eff0d1d1eafd88ad016c8b746`
- Universal Play SHA-256 `059e81bee547800daa02b61955013e061215290e50e3ce1d23035e164b9ddf62`

### C08

[Source](https://github.com/Malakof/freeplay/commit/bf9f87d39ad1b392b4af7843c37f46864cff684d) · [Guide](jam-j64-links.en.md) · [Private Play+ kit](jam-c08-install.en.md)

The nine targeted panel runs passed across the three profiles. Six used Links in both banks and three checked Save during ordinary Vary Run. The option starts off, uses four bytes of session memory and does not change the 2,376-byte settings file. Each MIDI panel test compared the output with the preview. Check listening and dense timing on the instrument.

All 63 factory project openings passed on C08 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 80 / 484 / 6,488.

- Play+ SHA-256 `3007acf691e403455e08b44063525747df5c2b26e25989f6f8cd3767a5f57204`
- Universal Play SHA-256 `d962e7d472b3bada5cbf2802a98924a0bf2329583c8dc5fac7a6909ceacc3d7d`

### C09

[Source](https://github.com/Malakof/freeplay/commit/6beefa957dd7591282cf99e42a21702f41bcac69) · [Guide](jam-j55.en.md) · [Private Play+ kit](jam-c09-install.en.md)

The three panels passed the HAND gesture, two refusal messages and track colour checks. A separate Play+ check covered CC mapping. The settings file is unchanged. The pending voice adds eight temporary bytes. A project change clears that record. Voice replacement during real playback and listening remain open.

All 63 factory project openings passed on C09 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,848 / 580 / 5,976.

- Play+ SHA-256 `1370603ff11766870ac838b56d6e577d959b3012fca06f818971d192315ac748`
- Universal Play SHA-256 `aebbefb268bae6614857ddabf80c6c181558dfc68340397208fcddca8402fc92`

### C10

[Source](https://github.com/Malakof/freeplay/commit/5d78a77fd1f8401da6cfd2ad028383ff3b04f4d3) · [Guide](jam-j35b.en.md) · [Private Play+ kit](jam-c10-install.en.md)

The three panels passed the mono Beat and Slicer pin tests. The original Play uses the existing stream reserve. Play+ still supports stereo. The settings file format is unchanged. Check the busy-entry limitation in the guide.

All 63 factory project openings passed on C10 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,472 / 10,496 / 5,976.

- Play+ SHA-256 `08a7bc2a9c5a63c56b8905b69b0801e39ab080fae7e124b157d939528a15e67f`
- Universal Play SHA-256 `e6fadcd91ab60eb3aa68d18a4ef3c50fb58be5f5c21e7cd0c1ab5ae012e03971`

### C11

[Source](https://github.com/Malakof/freeplay/commit/39d77168e078ae31523dc95c9714a3bade5d7ad8) · [Guide](jam-j38.en.md) · [Private Play+ kit](jam-c11-install.en.md)

The CC panel tests passed on three profiles. A denied read no longer lets Save overwrite the file. The firmware only creates a new file if the path does not exist. Saving over a slot is immediate. Keep a backup of all eight assignments. Interrupted writes remain a risk.

All 63 factory project openings passed on C11 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,472 / 10,224 / 5,976.

- Play+ SHA-256 `c2dec53f8fd0f198e2768046862bf8e6d361d750fa2bff1bb77ac7e2042bde29`
- Universal Play SHA-256 `c4ded861156f9edb635ac1317f753ec772ed7783c7663711f0baae6b3f65c0fe`

### C12

[Source](https://github.com/Malakof/freeplay/commit/aba841102aac245a0b53d2fe883c4565314d280c) · [Guide](jam-j80.en.md#missing-pitches-in-c12) · [Private Play+ kit](jam-c12-install.en.md)

The two MIDI tests compared the Jack output before and after Save on each profile. The Slicer test also covered Beat. Synthetic loading tests check that a pad is released and its display is refreshed when the sample pool becomes available. A press that spans a page change needs separate testing.

All 63 factory project openings passed on C12 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,456 / 10,224 / 5,976.

- Play+ SHA-256 `2cbfbee17c45ed4f5386efc9357b7d80f9219af96f80648440d1503a7492c728`
- Universal Play SHA-256 `523917a289bf9f935f090c70b478a805cd279666b4966e6ac870b60d6a929c4c`

### C13

[Source](https://github.com/Malakof/freeplay/commit/c25027252131b0f969526fbb302b6a99d58b5122) · [Guide](jam-j56-cancel.en.md) · [Private Play+ kit](jam-c13-install.en.md)

The virtual panels checked two MIDI tracks of different lengths, a Sample row, Copy in both orders and a press across a boundary. The direct tests checked 48 cancellations and 1,248 exclusions per profile. RAM layout 26 reserves six more bytes for this gesture. It adds no saved settings. Open and New clear the gesture.

All 63 factory project openings passed on C13 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,448 / 10,216 / 5,960.

- Play+ SHA-256 `687ae45fff6a89a23958f9febee55fd89209e58507802a63d03efc0afd17e59f`
- Universal Play SHA-256 `27015234f5dda0fab74df70868dc23d0dae3f7708c0bebbc49cd23a343592c11`

### C14

[Source](https://github.com/Malakof/freeplay/commit/494b88339f7063d86c0cf0ec0a0b2859945166ba) · [Guide](jam-j71.en.md) · [Private Play+ kit](jam-c14-install.en.md)

The linked field tests reproduced 429 changes to supplied fallback values in C13. The C14 callback declined all 432 probes for missing volume and duration. The original tap tempo code moved within resident flash on Play+. The file format and controls did not change.

All 63 factory project openings passed on C14 using isolated virtual cards. This covers 27 projects on Play+, 18 on Play RT and 18 on Play K66. Playback on the instruments remains unchecked.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,448 / 10,216 / 5,944.

- Play+ SHA-256 `b54015b87586f152766035765c983eb8a7fcc70f51adcede9b536cdbb3cf0dde`
- Universal Play SHA-256 `b889cac059c078bd130e50a3bcfa114a9dfe3ee6a3cbd51b101115460565df1f`

### C16

[Source](https://github.com/Malakof/freeplay/commit/dfe8d77a171910f80d7890fb44da307767947599) · [Guide](jam-j80.en.md#invert-intervals) · [Private Play+ kit](jam-c16-install.en.md)

C15 remained a private trial because releasing a key after moving to Tempo could leave Shift unmarked and clear a selection. C16 includes the correction. The linked tests cover 2,808 double applications of Invert across 39 scales, 12 roots, two banks and three profiles. Virtual panel tests compare the preview with stored steps, Undo and Redo. Direct checks cover Echo release order, Loop priority under load, variation changes and key handling across pages. No extra saved settings are required.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,440 / 10,208 / 4,964.

- Play+ SHA-256 `d33ec5b43230c988a952dd2bcfc0e17ab88a22a6e92676e5e06ceb573266653c`
- Universal Play SHA-256 `1d551287af0f6f58e8555859a52b2e8184db8f1a208d464a8b3f2d090de6cfa9`

### C17

[Source](https://github.com/Malakof/freeplay/commit/21d84f0cb6fa119074f5b88424579df33a4277f7) · [Guide](jam-j29.en.md) · [Private Play+ kit](jam-c17-install.en.md)

The linked listener checks cover both port orders on all three profiles, a held live note, a newly discovered route and a change of row. The [Map checks](../cfw/tests/test_j35_keys.py) compare the full project settings for touches before and after the first tick. The combined test uses a mock display and 24 audio blocks. The virtual panels cover Motion, Shift across pages and selecting a Sample track for HAND. The separate [transport test](jam-j29-stop.en.md) played two tracks to the Jack and USB drivers. Both outputs restored the last CC74 value once on the block after Stop. A route can still survive muting. Check real note endings, host queues and reconnects separately.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,448 / 10,204 / 4,964.

- Play+ SHA-256 `13531f88142ba8531ba232a2ec07bad697b7e9f4083293c79fcfc65bf9d24777`
- Universal Play SHA-256 `24f1b5d4dc4df37f0fc95faadf660cb146699e82b9714e9e5ed28bb49f0ac19a`

### C18

All 18 targeted virtual panel runs passed across Play+, Play RT and Play K66. They covered Motion, tempo, HAND, Invert, variation cancellation and the preview test for J38. The separate USB exercises passed 45 checks on Play+, 45 on RT and 42 on K66, including a short quiet take with a zero overflow count on each profile. This does not rule out gaps. The accelerated MIDI test completed 1,938 cycles and 1,240,320 audio blocks per profile. The [Beat threshold test](../cfw/tests/test_j33_thresholds.py) passed 13 scenarios in total. The release-mode rebuild from a clean source archive produced byte-identical Play+ and universal Play files. The 10 toolchain checks, two watchdog tests, 15 Play+ interrupt tests and ARM font checks passed. The full regression campaign, factory project replays and physical measurements are separate from these results.

[Source](https://github.com/Malakof/freeplay/commit/fe83a5f954dd0943e49a5627bd7c65f3bc9d281c) · [Guide](jam-j48.en.md#following-a-quiet-return) · [Private Play+ kit](jam-c18-install.en.md)

The [linked tests](../cfw/tests/test_j48_meters.py) check visible meter thresholds and the drop to silence at all three views on each profile. The [return check](../cfw/tests/test_j48_return.py) covers 32 synthetic blocks per profile. No channel routing or saved settings changed. Real USB host timing and recording still need physical checks.

The three builds matched the 7,800 reference outputs per profile with the additional controls off. Free bytes in the appended region, in Play+, Play RT and K66 order, were 1,344 / 10,104 / 4,964.

- Play+ SHA-256 `7c707d2fe428bcd7bf9e62983ed166d3846343506ca855a737f2e24a6276337f`
- Universal Play SHA-256 `e6021e2e09f7a9588680ae426a678c86b51da14e6315cf0523d70a7dc78d1c86`
