# Who receives a held pad?

**J49 study.** FreePlay has no Norns handoff gesture. The local MIDI scenes still use the 48 pads in columns 11 to 16. The [linked check](../cfw/tests/test_j49_ownership.py) presses, holds and releases each one in the C05 scene handler. The 32 side pads bypass that handler. A Stop and an audio tick clear an Echo request, and the original release is still recognised. These checks cover three simulated profiles in two C05 images. They do not operate the full panel input chain or any external device.

## Rules under consideration

An offline model records the owner at press time. It keeps side controls local, refuses a transfer during a hold, requires a fresh acknowledgement and refuses an unknown controller base. It uses one exit policy for leaving the mode, Stop, a pattern change or a lost connection. Each external key gets a release request. The same key stays quiet until it is physically released.

The model repeats 48 distinct key sequences under four labels. It holds two external keys and a local side key, then rejects the previous acknowledgement number after exit. It supplies the exit signal and the acknowledgement itself. It cannot deliver a release after a cable is pulled, confirm a note ended or restore a controller on a disconnected instrument.

A real trial needs a known destination, a protocol, a handshake, a receiver timeout and a local exit that still works during a disconnect. Verify pad ownership before any scene handler runs. Measure note endings, controller restoration, LEDs and local recovery under both release orders. Reconnect with the old pad held and confirm that it cannot trigger a new note.
