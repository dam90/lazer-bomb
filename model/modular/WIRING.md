# Module wiring

| ![Wires, front](preview_wires_front.png) | ![Wires, back](preview_wires_back.png) |
|---|---|

The 40 wires in the electronics module, matching the [wiring diagram](../../hardware/wiring.png). Each cut length is the path in the model plus at least 25 mm for stripping and slack.

**Before cutting:** hold each wire in place first. Some pads are estimated, because the parts files do not label them: the battery leads, the XIAO battery pads, the status lights, the light sticks and the motion sensor. Check the labels printed on your own boards.

Use 22 AWG for the wires marked *thick* and 28-30 AWG for the rest. Joints between parts on the driver board itself are not listed.

**Tight spots:** the two XIAO battery-pad wires and the sensor's GND and 3V3 wires pass close to other parts. Use thin wire there, and solder the battery pads before mounting the XIAO.

## Power

| Wire | Colour | Cut |
|---|---|---|
| Battery + to switch *thick* | red | 60 mm |
| Battery - to GND *thick* | black | 40 mm |
| Switch to VBAT *thick* | red | 50 mm |
| VBAT to XIAO BAT+ | red | 45 mm |
| GND to XIAO BAT- | black | 40 mm |
| XIAO GND | black | 55 mm |

## LED plug

| Wire | Colour | Cut |
|---|---|---|
| VBAT to LED plug + *thick* | red | 50 mm |
| Q1 drain to LED plug - *thick* | black | 40 mm |

## Controls

| Wire | Colour | Cut |
|---|---|---|
| 3V3 to R13 | orange | 75 mm |
| R13 to knob | orange | 65 mm |
| Knob wiper to D2 | green | 50 mm |
| Knob to GND | black | 55 mm |
| Button to D3 | blue | 45 mm |
| Button to GND | black | 45 mm |
| D10 to R11 (gate) | blue | 75 mm |

## Sensor

| Wire | Colour | Cut |
|---|---|---|
| 3V3 to sensor | orange | 75 mm |
| Sensor GND | black | 65 mm |
| Sensor SCL to D5 | yellow | 50 mm |
| Sensor SDA to D4 | teal | 50 mm |
| Sensor INT to D7 | purple | 65 mm |

## Lights

| Wire | Colour | Cut |
|---|---|---|
| D6 to R14 | green | 45 mm |
| R14 to RGB2 DIN | green | 75 mm |
| RGB2 DOUT to RGB1 DIN | green | 65 mm |
| RGB1 DOUT to stick 1 DIN | green | 55 mm |
| Stick 1 DOUT to stick 2 DIN | green | 60 mm |
| VBAT to RGB2 | red | 80 mm |
| GND to RGB2 | black | 70 mm |
| RGB2 to RGB1 5V | red | 70 mm |
| RGB2 to RGB1 GND | black | 60 mm |
| VBAT to stick 1 | red | 40 mm |
| GND to stick 1 | black | 45 mm |
| Stick 1 to stick 2 5V | red | 65 mm |
| Stick 1 to stick 2 GND | black | 65 mm |

## Sound

| Wire | Colour | Cut |
|---|---|---|
| D9 to amplifier LRC | orange | 70 mm |
| D8 to amplifier BCLK | blue | 70 mm |
| D1 to amplifier DIN | pink | 70 mm |
| Amplifier GND | black | 55 mm |
| VBAT to amplifier | red | 50 mm |
| Amplifier + to speaker | purple | 45 mm |
| Amplifier - to speaker | purple | 45 mm |

Total: about 2.3 m.
