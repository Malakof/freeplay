# J43 · Identify FreePlay Jam on the panel

[Guide](../README.md) · [Roadmap](jam-roadmap.en.md) · [Measurements](jam-campagne.en.md#j43)

**C25.** Check [the current firmware label](TESTING.md#first-session-on-play) before testing. The images below record earlier builds.

**J43 display prototype.** In **Menu → Settings → Firmware**, turn the encoder one step to select the second row. The name, work item and base firmware version fit on a single line. Play+ shows **FreePlay Jam J43  1.3.0**. Both original Play models show **FreePlay Jam J43  1.6.0**.

[![Virtual Play+ · FreePlay Jam and the base version](https://cdn.jsdelivr.net/gh/Malakof/freeplay@e58274f9c8f5ecbcabb539ad7502f9b96c56ba00/screens/jam/j43-firmware.png)](../screens/jam/j43-firmware.png)

## Read the version without starting an update

Leave **Update Firmware** closed. Click the second row to open the FreePlay animation. Press a key to return to the list. **Back** closes the menu. This changes no musical settings and requires no undo.

J43 identifies work on the panel. This prototype includes the [J44a project loader](jam-j44.en.md), implemented earlier. Work item numbers do not specify release order or project format. The full system string retains the FreePlay 1.0.2 base. Check the digest on your computer to identify the image.

The screenshot shows the J43 prototype tested in emulation. The J19 beta predates it.

**A01 (J43a).** The second row now shows **A01** in place of **J43**. **Menu → Jam** still has 18 settings in a single list. **ARP Latch** follows **Keep Selection**. The last three rows are **Pulse Tools**, **Audio CPU** and **LED palette**.

When you change a [Cycles](jam-j14.en.md) or [Line](jam-j17.en.md) setting, a brief message shows the state at that moment. In `M1 Turn 2 Jack 3`, MIDI track 1 is on its second pass. Its last observed sequencer output was the MIDI jack on channel 3. This may differ from the current setting. `--` means the output is unknown.

With **All MIDI**, select a single MIDI track to see its state. The `All` prefix reminds you that the setting still applies to every MIDI track. Without a single MIDI track selected, `All MIDI / per track` reminds you that each track advances independently.
