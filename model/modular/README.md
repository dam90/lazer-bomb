# Modular grenade

One electronics module, any body. Three screws and one plug to swap.

| ![Module front](preview_module_front.png) | ![Module back](preview_module_back.png) | ![Inside](preview_inside_b.png) |
|---|---|---|
| ![Body A](preview_body_a.png) | ![Body B](preview_body_b.png) | ![Empty mount](preview_empty_mount.png) |

| ![Body C](preview_body_c.png) | ![Inside body C](preview_inside_c.png) |
|---|---|

| ![Lower half](preview_split_lower.png) | ![Upper half](preview_split_upper.png) | ![Inside body D](preview_inside_d.png) |
|---|---|---|

**For a ball, build body D, the split orb.** It looks like body C but is much easier to wire.

Not printed or built yet.

## Files

| File | Use |
|---|---|
| `modular_grenade.f3d` | Everything, editable. Only body D is showing: use the eye icons to switch. Wires are in their own groups |
| `core.stl` | The module frame |
| `body_a_classic.stl`, `body_b_barrel.stl`, `body_c_orb.stl` | One-piece example bodies |
| `body_d_split_upper.stl`, `body_d_split_lower.stl` | The split orb |
| `WIRING.md` | Cut list for the module's 40 wires |
| `mount_cut.step`, `mount_join.step` | The mount, for making bodies in any CAD program |
| `electronics_module.step` | The complete module, for reference |
| `modular_grenade.py` | Builds and checks all of it |
| `route_wires.py`, `wires.json` | Finds the module's wire paths, and the result |

## Make a new body

1. Model a solid shell around the origin. The origin is the centre of the mounting face, with the controls above it.
2. Hollow it out, leaving room for the LEDs and wires.
3. **Combine > Cut** with "Cut this away", keeping the tool. This guarantees room for the module.
4. **Combine > Join** with "Join this", keeping the tool. This adds the screw bosses and the upward LED holder.
5. Add 5.2 mm LED holes wherever you like.

| Limit | Value |
|---|---|
| Outside width at the mount | at least 64 mm |
| Depth below the mounting face | 78 mm, plus the floor |
| Rim above the mounting face | at least 21 mm, to guard the switch and knob |
| Behind each LED | about 5 mm clear of the module for the bent leg and resistor |

## LEDs and the plug

The LEDs belong to the body. The driver board holds only Q1, C1 and R11-R14.

1. Solder a 22 ohm resistor to the **long leg** of each LED. Cover it with heat-shrink.
2. Join all the free resistor ends: this is **LED +**, to VBAT.
3. Join all the short legs: this is **LED -**, to Q1's drain.
4. Bring both to one 2-pin plug that carries at least 2 A, on 22 AWG wire.

- **Use a different connector from the battery's**, such as a locking JST SM, so the two can never be swapped.
- Put the **socket (covered contacts) on the module**. LED + is live whenever the power switch is on.
- Switch off before unplugging.
- Bodies A and B use 10 LEDs. The orb uses 22, and that is the most to run from a 500 mAh battery.

### Split orb: solder rings instead of wires

Each half is an open bowl with two **bare copper rings** clipped into printed fins. One ring is LED +, the other LED -. Every LED leg folds straight onto a ring, so no LED needs its own wire.

| Half | Near ring (closest to the middle LEDs, or to the collar) | Far ring |
|---|---|---|
| Upper | **-**, 64 mm across, 203 mm of wire | **+**, 77 mm across, 243 mm of wire |
| Lower | **-**, 79 mm across, 249 mm of wire | **+**, 69 mm across, 218 mm of wire |

You need about 1 m of 0.8 mm (20 AWG) bare tinned copper wire.

1. Bend each ring around a jar or can, then snap it into the notches in the fins. Mark the + rings with red marker.
2. Glue in the LEDs: upper and lower ones from outside, middle, top and bottom ones from inside.
3. Fold the leg for the **near** ring straight onto it and solder.
4. Put the 22 ohm resistor on the leg for the **far** ring. Its insulated body bridges over the near ring, so nothing bare crosses.

| LEDs | Long leg (+) | Short leg (-) |
|---|---|---|
| Upper 6 and top | through the resistor | direct |
| Middle 8 | through the resistor | direct |
| Lower 6 and bottom | direct | **through the resistor** |

The resistor works the same on either leg. The lower LEDs sit on the other side of the rings, so theirs swaps.

5. The bottom LED's legs are too short. Extend both with about 45 mm of insulated wire.
6. Join the halves with a short 2-wire lead, + to + and - to -. A small plug here lets the halves come fully apart. Run the LED plug's lead from the lower rings.
7. **Check with a meter before connecting a battery:** no beep between + and -, on each half and then together. Then test each LED.
8. Screw the module into the upper half, connect the LED plug, and close the ball with four M3 x 25 screws from underneath.

Solder quickly, away from the fins: PETG softens at about 80 C. Clip a crocodile clip between the joint and the plastic to soak up heat.

### Where the 22 LEDs go

| Ring | LEDs | Aim | Fit from |
|---|---|---|---|
| Upper | 6 | 30 degrees up | outside |
| Middle | 8 | level | inside |
| Lower | 6 | 42 degrees down | outside |
| Top and bottom | 2 | straight up and down | inside |

- **Outside LEDs on body C:** solder the resistor and wires on first, feed them through the 4.6 mm hole, then glue the LED on its seat. The resistor and heat-shrink must be under 4.5 mm wide.
- **Current (calculated, not measured):** 2.4 A pulses at 3.7 V and 2.9 A on a full battery, averaging under 1 A while a code is sent. C1 must be fitted. If the battery cuts out or the XIAO resets, use 33 ohm resistors.
- **Buy:** 22 LEDs and 22 resistors of 22 ohm, plus spares.
- To change the upper and lower rings, edit `ORB_RINGS` in the script and run it again. They do not follow parameter edits in Fusion.

## Glow and sound

Both live on the module, so every body gets them. Print the body in a translucent filament.

| Part | Qty | Source | Price |
|---|---|---|---|
| 8-light NeoPixel stick | 2 | [Adafruit 1426](https://www.adafruit.com/product/1426) | $5.95 each |
| MAX98357A I2S amplifier | 1 | [Adafruit 3006](https://www.adafruit.com/product/3006) | $5.95 |
| Mini oval speaker, 8 ohm 1 W | 1 | [Adafruit 3923](https://www.adafruit.com/product/3923) | $1.95 |

The [wiring diagram](../../hardware/wiring.png) shows everything. These are the connections glow and sound add:

| From | To |
|---|---|
| VBAT | both sticks 5V, amplifier VIN |
| GND | both sticks GND, amplifier GND |
| RGB1 DOUT (last status light) | first stick DIN |
| First stick DOUT | second stick DIN |
| XIAO D8 | amplifier BCLK |
| XIAO D9 | amplifier LRC |
| XIAO D1 | amplifier DIN |
| Amplifier + and - | speaker. Never connect either one to GND |

| State | Glow | Sound |
|---|---|---|
| Safe | slow rainbow | two rising notes when ready |
| Armed | amber turning red, climbing faster | beeps that speed up, timed to the bang |
| Spraying | white burst, then swirling cyan and violet | boom, then plasma warble |
| Cooldown | fading blue | power-down slide |
| Cancelled | rainbow | two falling notes |

- **Listen first:** `firmware/sounds/preview.wav` is a full run made by the same code.
- **Flashing:** the whole body never flashes more than 3 times a second, because faster flashing can trigger seizures. The tests check this. Keep it if you change the effects.
- **Volume:** `VOLUME_PERCENT` in `firmware/platformio.ini`. Start low and keep it away from ears.
- **Change the effects:** `firmware/include/effects.h`, then run `sh host_test/run.sh`.
- **Mounting:** foam-tape the speaker to the back of the battery and the amplifier behind the motion sensor. Glue the sticks to the rails after the zip ties are on.

## Print and assemble

- **Core:** upside down, with the plate flat on the bed. No supports should be needed. Use PETG and a light colour for the status lights.
- **Split orb:** both halves with the open side of the bowl shown in the pictures: the upper half stands on its cut face with no supports, the lower half stands on its foot with supports outside only.
- **Other bodies:** upright. Body C also needs supports under its lower curve, outside only. Use low infill (about 10%), since its upper wall is thick.
- **LEDs that stick out** (B and C) spread light a little wider but take the knocks. Glue them in firmly. To change how far they stick out on the orb, edit `c_in`.
- Zip-tie the driver board and battery together around the spine, at the two pairs of notches. Snug, not tight: do not dent the battery.
- Pack soft foam under the module so it cannot whip sideways when thrown. Only the plate holds it.
- Use M3 x 10 screws. For frequent swaps, set `pilot_d` to suit heat-set inserts (about 4 mm).
