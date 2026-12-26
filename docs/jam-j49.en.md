# Use Play as a USB grid

**Experimental outbound control for a dedicated receiver.** This uses all 128 main pads and 15 knobs. It does not negotiate a connection or mirror a remote display. Use only a port you have assigned to the receiver below. Other instruments can interpret the same messages as notes, volume or pan changes.

1. Reserve USB MIDI channel 16. Turn off Key Reply and Accent Reply. Send an ordinary USB MIDI note on another channel so Play knows the output. Stop playback and release all controls.
2. On the receiver, connect the adapter below to this port and its own timer. Return Play to the ordinary step grid with the keyboard and Live Rec off.
3. Choose **Menu → Jam → USB Grid → Arm USB 16**, return to the grid, then tap **Perform**. Wait for **USB Grid on**. A refusal requires you to arm again. If another track has played channel 16 on that port, reopen a separate project.
4. Tap a pad or turn a knob. Tap **Perform** again to return to the local grid. An ordinary key, a side pad, the encoder, a transport start or a project change also ends control. Release held pads before arming again.

If the cable comes out, exit with Perform before reconnecting. Play cannot detect a missing receiver. The adapter closes after 750 ms without a heartbeat and ignores late messages until a new start. Play gives up after a foreground stall of 500 ms. A very short disconnect can lose a release before the timer expires. Always call `close()` on removal or cleanup.

## Receiver for a Norns script

The note and relative knob mappings follow the [play-norns protocol](https://github.com/envyuu/play-norns). This adapter adds its own start and heartbeat. Save it as `lib/freeplay.lua` alongside your script. Supply a function for one-based grid coordinates and button state, and another for one-based knob index and signed change. Wrap your own handlers so closing the adapter always releases any notes they start.

```lua
-- One instance per dedicated MIDI port. Feed decoded MIDI and monotonic seconds.
return function(key, delta)
  local held, live, stamp = {}, false, 0
  local function close()
    live = false
    for n in pairs(held) do
      held[n] = nil
      key(n % 16 + 1, math.floor(n / 16) + 1, 0)
    end
  end
  local function tick(now)
    if live and (now < stamp or now - stamp >= 0.75) then close() end
  end
  local function event(m, now)
    tick(now)
    if m.ch ~= 16 then return end
    if m.type == 'cc' and m.cc == 118 then
      close()
      live, stamp = m.val == 127, now
    elseif live and m.type == 'cc' then
      if m.cc == 119 and m.val == 1 then stamp = now
      elseif m.cc >= 1 and m.cc <= 15 then delta(m.cc, m.val - 64) end
    elseif live and (m.type == 'note_on' or m.type == 'note_off') then
      local n = m.note
      local on = m.type == 'note_on' and m.vel > 0
      if on ~= (held[n] == true) then
        held[n] = on or nil
        key(n % 16 + 1, math.floor(n / 16) + 1, on and 1 or 0)
      end
    end
  end
  return {event = event, tick = tick, close = close}
end
```

Create one adapter with `local pad = include("lib/freeplay")(grid_key, knob_delta)` after defining your callbacks. Inside the MIDI port's event handler call `pad.event(midi.to_msg(data), util.time())`. Run `pad.tick(util.time())` every 50 ms from a metro. On cleanup stop that metro and call `pad.close()`.

## What the tests cover

The [linked probe](../cfw/tests/test_j49_usb.py) checks both output discovery orders, every pad, knob deltas, timeouts and release ownership. The [panel exercise](../cfw/tests/vdev_j49_grid.py) captures USB messages at the driver. The Lua callbacks run separately with synthetic events. No Norns device, USB cable removal, remote screen, LED feedback or receiver timing has been validated.
