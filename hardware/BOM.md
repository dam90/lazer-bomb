# Bill of materials

Everything for one grenade. `BOM.csv` has the same list for a spreadsheet, with the 3D file used for each part.

Prices were looked up on 28 December 2026, before tax and shipping. Blank means a common part that was not priced.

## The boards

For the [modular design](../model/modular/README.md) with the orb body:

1. **XIAO ESP32C3** (bought): the brain. Runs the firmware and charges the battery.
2. **Driver board** (you build it on perfboard): the MOSFET, capacitor and 4 resistors. The IR LED resistors sit on the LED legs instead.
3. **Motion sensor** (bought, optional): for the future impact trigger. The firmware ignores it, so you can leave it out.
4. **Amplifier** (bought, optional): sound.
5. **RGB lights** (bought): two tiny status lights under the plate and two optional sticks that light up the body.


## Boards

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
| U1 | 1 | Seeed Studio XIAO ESP32C3 | Controller, USB-C, LiPo charging | [DigiKey / Seeed 113991054](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/113991054/16652880) | $4.90 | $4.90 | Buy without headers. DigiKey showed $5.25, Seeed $4.90 |
| PCB1 | 1 | Perma-Proto Small Mint Tin perfboard | 53 x 33 mm, cut to 36 x 33. Becomes the driver board | [Adafruit 1214](https://www.adafruit.com/product/1214) | $7.95 | $7.95 | Pack of 3. Check stock. Cut to 36 mm long. Any perfboard works. Holes are joined in rows like a breadboard; plan the layout around that |
| U2 | 1 | 6DoF motion sensor (optional) | I2C, 3.3 V, with interrupt pin | Generic GY-521 (MPU-6050) |  |  | Not used by the firmware yet. Modelled as Adafruit 4502 ($19.95), which is larger |
| RGB1, RGB2 | 2 | NeoPixel breakout | WS2812B type, 12.2 x 11.4 mm | [Adafruit 5975](https://www.adafruit.com/product/5975) | $1.50 | $3.00 | Out of stock when checked. Any WS2812B board this size or smaller works |

## IR output

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
| IR1-IR22 | 22 | Vishay TSAL6400 IR LED | 940 nm, 5 mm, +/-25 deg, 100 mA | [DigiKey 751-1205-ND](https://octopart.com/part/vishay/TSAL6400) | $0.49 | $10.78 | 22 for the orb, 10 for the other bodies. Buy a few spares. Avoid 20 deg LEDs, which leave gaps |
| Q1 | 1 | IRLB8721 N-channel MOSFET | Logic level, TO-220 | [Adafruit 355](https://www.adafruit.com/product/355) | $2.25 | $2.25 | Out of stock when checked; widely sold. Not IRFZ44N or IRF520 |
| one per LED | 22 | Resistor 22 ohm | 1/4 W | Any |  |  | Soldered to each LED long leg |
| R11 | 1 | Resistor 100 ohm | 1/4 W | Any |  |  | MOSFET gate |
| R12 | 1 | Resistor 10k | 1/4 W | Any |  |  | Holds the LEDs off at power-up |
| C1 | 1 | Capacitor 1000 uF | Electrolytic, 10 V or more, up to 10 mm diameter | Any |  |  | Up to about 16 mm tall. The model shows 10 mm |

## Glow and sound

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
| Stick 1, 2 | 2 | 8-light NeoPixel stick | WS2812B type, 51 x 10 mm | [Adafruit 1426](https://www.adafruit.com/product/1426) | $5.95 | $11.90 | Lights up translucent bodies |
| U3 | 1 | MAX98357A amplifier | I2S, 3 W | [Adafruit 3006](https://www.adafruit.com/product/3006) | $5.95 | $5.95 | Leave the header off |
| LS1 | 1 | Mini oval speaker | 8 ohm, 1 W, 20 x 30 mm | [Adafruit 3923](https://www.adafruit.com/product/3923) | $1.95 | $1.95 |  |

## Controls

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
| SW1 | 1 | 16 mm momentary push button | Normally open, panel mount | [Adafruit 1445](https://www.adafruit.com/product/1445) | $0.95 | $0.95 | Arm / cancel |
| RV1 | 1 | 10k potentiometer | Panel mount | [Adafruit 562](https://www.adafruit.com/product/562) | $0.95 | $0.95 | Delay knob. Its shaft turns by hand without a knob |
| R13 | 1 | Resistor 4.7k | 1/4 W | Any |  |  | Keeps the knob in measuring range |
| R14 | 1 | Resistor 330 ohm | 1/4 W | Any |  |  | RGB data line |

## Power

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
| BT1 | 1 | LiPo battery 3.7 V 500 mAh | 29 x 36 x 4.75 mm, JST-PH plug | [Adafruit 1578](https://www.adafruit.com/product/1578) | $7.95 | $7.95 | Confirm the listing includes a protection circuit |
| S1 | 1 | Mini toggle switch, SPDT | Panel mount, use the middle and one outer pin | [Adafruit 3221](https://www.adafruit.com/product/3221) | $0.95 | $0.95 | Rating not confirmed: check it handles 2 A DC |

## Hardware

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
|  | 3 | M3 x 10 screw | Pan head | Any |  |  | Module to body. They cut into 2.6 mm holes. M3 x 8 also fits |
|  | 2 | Zip tie | 2.5 mm wide, 150 mm or longer | Any |  |  | Battery and driver board to the spine |
|  | 1 | JST-PH 2-pin socket with leads | Matches the battery plug | Any |  |  | Check polarity with a meter |
|  | 1 | Locking 2-pin plug and socket | JST SM or similar, 2 A or more | Any |  |  | For the LEDs, one plug half per body. Must not fit the battery plug |
|  | 4 | M3 x 25 screw | Pan head | Any |  |  | Split orb only: joins the halves |
|  | 1 | Bare tinned copper wire | 0.8 mm (20 AWG), about 1 m | Any |  |  | Split orb only: the four solder rings |
|  | 1 | Silicone wire, thin | 26-28 AWG, several colours | Any |  |  | About 3 m for signals. Use 22 AWG for battery and LED power |
|  | 1 | Heat-shrink, foam tape, hot glue or epoxy |  | Any |  |  | Insulation, XIAO mounting, LEDs |

## Printed

| Ref | Qty | Part | Spec | Source | Each | Total | Notes |
|---|---|---|---|---|---|---|---|
|  | 1 | Core | 59 x 59 x 71 mm, 14 cm3 | 3D print core.stl |  |  | Light colour, for the status lights |
|  | 1 | Body, any one | Split orb or orb 108 x 108 mm, classic 76 x 108 mm, barrel 84 x 108 mm | 3D print body_*.stl |  |  | Split orb recommended: two halves. Translucent PETG to glow |

## Cost

The priced parts come to **$59.48**. The motion sensor, resistors, C1, hardware and filament are extra. Leaving out glow and sound saves $19.80.

Minimum order quantities, shipping and buying from several shops will add to that.
