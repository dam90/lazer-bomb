# Laser Tag Grenade

A throwable grenade for a cheap four-team infrared laser tag set. Set the delay, hold the button and throw. It sprays plasma in every direction for 10 seconds and hits everyone in view, including whoever threw it.

The project covers the reverse-engineered IR protocol, a Flipper Zero remote, ESP32 firmware, the circuit, light and sound effects, and a 3D-printable electronics module that fits different bodies.

| ![Orb body](model/modular/preview_body_c.png) | ![Inside the orb](model/modular/preview_inside_c.png) | ![Electronics module](model/modular/preview_module_front.png) |
|---|---|---|

## Status

| Part | State |
|---|---|
| IR protocol | Works on the real targets, all four teams |
| Flipper remote | Works |
| Firmware on an ESP32 DevKit V1 | Tested on the board over serial |
| IR output from the ESP32 | A red-only burst killed the other three teams and spared red |
| Hitting all four teams at once | Firmware tested; **not yet confirmed on targets** |
| Firmware for the XIAO ESP32C3 | Builds; **never run on a board** |
| Circuit | Designed; **not built** |
| Light and sound effects | Run on a DevKit without lights or a speaker connected; **not seen or heard on real parts** |
| Case | Modular design with three bodies, modelled with the electronics inside, no overlaps; **not printed** |
| Impact trigger | Not started. The sensor is in the wiring, but the firmware ignores it |

## Contents

| Folder | Contents |
|---|---|
| `firmware/` | ESP32 firmware (PlatformIO, ESP-IDF) and tests |
| `flipper/Lasertag_remote.ir` | 12-button remote: every team and weapon |
| `flipper/captures/` | Original recordings from the real gun, and one of the ESP32 |
| `flipper/archive/` | Earlier test files, kept for history |
| `hardware/` | Bill of materials, wiring diagram and the script that draws it |
| `model/` | Original one-piece case, kept for reference |
| `model/modular/` | **Current design:** one electronics module with swappable bodies |
| `model/parts/` | CAD files of the bought parts, with sources and licences |

## Circuit

![Wiring diagram](hardware/wiring.png)

### Connections

| From | To |
|---|---|
| Battery + | S1, then VBAT |
| VBAT | C1 +, XIAO BAT+ pad, all WS2812B 5V/VCC pins, amplifier VIN, LED plug + |
| LED plug + | one 22 Ω resistor per IR LED, then its anode (+, long leg) |
| All IR LED cathodes (−, flat side) | LED plug −, then Q1 drain |
| XIAO D10 | R11 (100 Ω), then Q1 gate |
| Q1 gate | R12 (10 kΩ), then GND |
| XIAO 3V3 | R13 (4.7 kΩ), then RV1 outer pin; MPU-6050 VCC |
| RV1 wiper (middle) | XIAO D2 |
| SW1 | XIAO D3 and GND |
| XIAO D6 | R14 (330 Ω), then RGB2 DIN; RGB2 DOUT to RGB1 DIN; RGB1 DOUT to stick 1, then stick 2 |
| XIAO D8, D9, D1 | Amplifier BCLK, LRC, DIN |
| Amplifier + and − | Speaker. Neither may touch GND |
| MPU-6050 SDA, SCL, INT | XIAO D4, D5, D7 |
| GND | Battery −, XIAO GND, XIAO BAT−, Q1 source, C1 −, SW1, RV1 other outer pin, WS2812B GND, amplifier GND, MPU-6050 GND |

Leave D0 and 5V unconnected. The sticks, amplifier and motion sensor are optional, and the firmware runs without them.

### Parts

See the [bill of materials](hardware/BOM.md) for every part, with sources, prices and notes ([spreadsheet version](hardware/BOM.csv)). To buy it all in one place, use the [Amazon list](hardware/AMAZON.md).

There are three main boards: the **XIAO**, a **driver board** you build on perfboard, and an optional **motion sensor**. Two tiny RGB boards sit under the control plate. Glow and sound add two RGB sticks, an amplifier and a speaker.

### Why it is built this way

- **LED current:** (3.7 V − 1.35 V) / 22 Ω is about 107 mA per LED, or 130 mA on a full battery. Ten peak at 1.1-1.3 A and the orb's 22 at 2.4-2.9 A, but only in 38 kHz pulses. The average while spraying is about 50 mA for ten and 110 mA for 22. These are calculated, not measured.
- **C1** supplies those pulses so the battery voltage does not dip and reset the chip.
- **R12** keeps the LEDs off while the chip starts up.
- **R13** limits the knob to 2.25 V, inside the range the chip measures well.
- **Avoid** IRFZ44N and IRF520 MOSFETs, which do not switch on fully from 3.3 V.

### Safety

- **Check the battery polarity with a multimeter before connecting it.** Plug wiring varies between sellers, and getting it backwards can destroy the board.
- Do not short, puncture or crush a LiPo cell. Pad it, and stop using it if it swells or gets dented. Do not leave it charging unattended.
- Infrared is invisible, so your eyes do not react to it. Do not stare into the LEDs up close.
- S1 must be on to charge over USB.

## Firmware

| State | Light | What happens |
|---|---|---|
| Safe | Dim green, slow rainbow | Hold the button for 1 s to arm |
| Armed | Amber turning red | Counts down. The delay is locked |
| Spraying | White burst, then cyan and violet | Plasma from all four teams for 10 s |
| Cooldown | Fading blue | 3 s, then safe again |

Holding the button again cancels the countdown or stops the spray. The knob sets the delay from 1 to 10 seconds and is read when you arm. The DevKit has only a plain LED, which flashes while armed and spraying.

### Why it sends four teams' codes

The team byte says who is **shooting**, not who is being targeted, and receivers ignore their own team. One team's codes therefore always spare that team, so the spray cycles through all four. That is about 16 frames per second, 12 of which count against any given player.

### Build and flash

It uses [PlatformIO](https://platformio.org). The first build downloads ESP-IDF and takes several minutes.

```sh
cd firmware
sh host_test/run.sh                    # protocol and logic tests, no board needed
pio run -e xiao_c3 -t upload           # the finished grenade
pio run -e devkit_v1 -t upload         # bench board
pio device monitor
```

If `pio` is not found, run `export PATH="$HOME/.platformio/penv/bin:$PATH"` first. On Linux, install it with `pip install platformio` in a virtual environment and add yourself to the `dialout` group (these Linux steps are untested).

With a DevKit connected, `python tools/serial_test.py PORT` runs a full test. It needs `pyserial`. It fires real bursts, so keep targets away. On the XIAO, turn the delay knob to minimum first, because the knob overrides the delay the test sets.

| Serial key | Action |
|---|---|
| `a` / `c` | Arm / cancel or stop |
| `1`-`9` | Delay in seconds (DevKit only; the knob wins on the XIAO) |
| `x` | Hit everyone (default) |
| `r` `b` `g` `w` | Spare that team |
| `?` | Status |

### Settings

| Setting | Where |
|---|---|
| Spray and cooldown time | `SPRAY_MS`, `COOLDOWN_MS` in `include/grenade_fsm.h` |
| Gap between frames | `FRAME_GAP_MS` in `src/main.cpp` |
| Pins | `platformio.ini` |

### Bench test with a DevKit

GPIO 25 -> 300 Ω resistor -> IR LED (+), LED (−) -> GND. The BOOT button arms it. Range is short, since the LED only gets about 7 mA.

## Flipper remote

Copy `flipper/Lasertag_remote.ir` to the `infrared` folder on the Flipper's SD card, then open **Infrared > Saved Remotes**. Buttons are named `[TEAM] Weapon`.

## Case

**Build the [modular design](model/modular/README.md).** Its guide covers printing, assembly, glow and sound, and making your own body.

### Original one-piece case

An earlier design, kept for reference. It has no room set aside for the light sticks, amplifier or speaker, and it uses 10 IR LEDs with their resistors on the driver board.

| Part | Print | Notes |
|---|---|---|
| `body.stl` | Upright, as exported | 76 mm across the bumpers, 112 mm tall |
| `lid.stl` | Upside down, flat top face on the bed | The status lights shine through a 0.6 mm skin, so use a light filament |
| `sled.stl` | Flat on its back | Holds the battery on one side and the electronics on the other |

PETG or TPU will survive throws better than PLA. The case is not drop-tested.

**Measure your parts before printing**, especially if you bought different ones. The cutouts match the CAD files of the exact parts in the bill of materials. Anything else may need a parameter change.

**To change a size:** open `grenade_case.f3d` in Fusion and use **Modify > Change Parameters**. Or edit the list at the top of `grenade_case.py` and run it from **Utilities > Scripts and Add-Ins**, which rebuilds the model in a new document, checks for overlaps and exports every file. The electronics are placed when the script runs, so they do not follow later parameter edits. Keep `led_count` at 8 unless you also move the sled rails; with 10, a hole runs into a rail.

**Assembly**

1. Push the ten IR LEDs through their holes from the inside and glue them: eight around the middle, one in the bottom and one in the lid.
2. Build the driver board: Q1, C1 and all 14 resistors, on the 53 x 33 mm perfboard. Snip the leads short. Wire each LED's long leg to its own 22 Ω resistor and all the short legs to Q1's drain. Insulate every joint.
3. Tape the XIAO to the sled tab with its USB port up, resting on the stop. Zip-tie the driver board below it, and the battery to the other side with the motion sensor above.
4. Fit the knob, button and switch in the lid, and glue the RGB boards behind their windows. Turn the knob so its terminals miss the top LED's legs, and insulate them: it is tight there.
5. Test everything before closing it.
6. Slide the sled into its rails, line up the USB opening, press in the lid and fit three M3 screws.

## Protocol

Reverse-engineered from Flipper Zero captures. The encoder and decoder are in `firmware/include/lasertag.h`.

### Quick reference

| Property | Value |
|---|---|
| Carrier | 38 kHz (33% duty in the Flipper files) |
| Header | 1550 µs mark, with no separate header space |
| Bit 0 / bit 1 | 405 µs / 770 µs |
| Encoding | every mark **and** every space after the header is one bit |
| Payload | 5 bytes, most significant bit first |
| Layout | `ID  AA  TEAM  MODE  CHECKSUM` |
| Checksum | `(ID + 0xAA + TEAM + MODE - 0xE2) & 0xFF` |
| Frame length | 41 durations, about 21-23 ms |

### Physical layer

A *mark* is carrier on; a *space* is carrier off.

| Element | Send | Range seen in captures |
|---|---|---|
| Header mark | 1550 µs | 1511-1573 µs |
| Short (`0`) | 405 µs | 303-511 µs |
| Long (`1`) | 770 µs | 670-854 µs |

When decoding, treat anything over **580 µs** as `1`. No timing in the seven captures falls between 511 and 670 µs.

The Flipper file's carrier frequency is probably its receiver default rather than a measurement. 38 kHz is known to work, but the gun's exact frequency is unconfirmed. The LED wavelength was not measured either; 940 nm is the usual choice for this kind of toy.

### Bit encoding

This is not NEC, and not Manchester. Bits alternate between spaces and marks:

```text
index:   0        1      2      3      4     ...   39     40
level:   MARK     space  MARK   space  MARK  ...   space  MARK
meaning: header   bit0   bit1   bit2   bit3  ...   bit38  bit39
```

- Odd indexes are spaces and even indexes are marks.
- `bit0` is the most significant bit of byte 1.
- The frame ends on a mark, so no trailing stop pulse is needed.
- Frame length varies with the data, because `1` takes longer than `0`.

### Frame format

| Byte | Field | Values |
|---|---|---|
| 1 | ID (meaning unknown) | `0x36`, `0x38`, `0x3D` seen in valid captures |
| 2 | Constant | `0xAA` in every capture |
| 3 | Team | see below |
| 4 | Mode | see below |
| 5 | Checksum | see below |

| Team | Byte 3 |
|---|---|
| Blue | `0x01` |
| Red | `0x02` |
| Green | `0x03` |
| White | `0x04` |

| Mode | Byte 4 |
|---|---|
| Single | `0x01` |
| Machine gun / laser | `0x02` |
| Plasma | `0x03` |

The machine gun and laser captures were identical, so the receiver cannot tell them apart from the frame alone.

#### Checksum

```text
checksum = (ID + 0xAA + TEAM + MODE - 0xE2) & 0xFF
```

Example, green single: `36 + AA + 03 + 01 = E4`, and `E4 - E2 = 02`, giving `36 AA 03 01 02`.

Evidence:

- It matches six of the seven captures exactly.
- Earlier green and white test codes with bad checksums did not work, and corrected ones did. The ID byte changed too, but the receiver most likely validates the checksum.
- The 8-bit wraparound is assumed. No valid capture exercises it, and none of the known codes below depend on it.

### Known codes

Use these for the grenade. They match `flipper/Lasertag_remote.ir`.

| Team | Single | MG / laser | Plasma |
|---|---|---|---|
| Red | `36 AA 02 01 01` | `36 AA 02 02 02` | `36 AA 02 03 03` |
| Blue | `3D AA 01 01 07` * | `3D AA 01 02 08` * | `38 AA 01 03 04` * |
| Green | `36 AA 03 01 02` * | `36 AA 03 02 03` | `36 AA 03 03 04` |
| White | `36 AA 04 01 03` | `36 AA 04 02 04` | `36 AA 04 03 05` * |

\* Captured from the real gun. The others are generated from the checksum rule. All four teams were reported working, but results were not logged per mode.

Blue has only been sent with IDs `3D` and `38`. The firmware uses `36` for every team, which should work for blue but is untested.

#### The red capture anomaly

The original red single capture decodes to `91 AA 02 01 01`, which fails the checksum. With ID `36` it would be valid. Its timings were also the noisiest, so the first byte was probably misread. Use `36` for red, and do not use the `91` capture as a reference.

### Receiving

To let the grenade detect hits or learn its team from a gun, add a 38 kHz demodulating receiver module:

- These modules normally idle high and pull **low** during a mark, so a low level means mark.
- They tend to stretch or shorten marks, so use the 580 µs threshold rather than tight tolerances.
- End a frame after about 2 ms of idle; the longest valid space is under 1 ms.
- Ignore received frames while transmitting, or the grenade will hear itself.

## Ideas and open questions

### Impact trigger

- Use a 6DOF IMU over I2C or SPI, and reserve its bus pins plus one interrupt pin on the first board.
- Require a throw before an impact: near-zero g for about 100 ms or more (free fall), then a spike. A spike alone would also fire when the grenade is bumped or set down hard.
- A spinning grenade may not read near zero g if the IMU is off-center. Mount it close to the center of mass, and use the gyro to help recognize a throw.
- A common +/-16 g part will clip on a hard landing. That is fine for detecting an impact, but not for measuring it.
- Include a fallback timer, so a missed impact still ends in detonation or a return to `SAFE`.
- Pad the electronics and secure the battery; repeated impacts are hard on both.

### Open questions

| Question | How to test |
|---|---|
| Does one frame equal one hit, or is there a hit cooldown? | Send bursts with different gaps and count hits |
| Does damage differ by mode? | Count hits to eliminate a target in each mode |
| What is byte 1, and is it checked? | Try other IDs with a correct checksum; capture several shots and power cycles |
| Do other modes exist? | Send mode `0x00`, and `0x04` upward |
| Do other teams exist? | Send team `0x00`, and `0x05` upward |
| What carrier frequency does the gun use? | Measure it with a non-demodulating IR photodiode and an oscilloscope or logic analyzer |
