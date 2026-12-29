# Amazon shopping list

Parts for one grenade with the 22-LED orb body, matched to the [bill of materials](BOM.md). Found by web search on 28 December 2026.
Listings change, so check the title, size and stock on each page before you buy.

Add one of each pack, and two of the IR LEDs, to your cart from its product page. Amazon's multi-item cart links were tried and do not work.

## Main parts

| For | Need | Listing | Check |
|---|---|---|---|
| XIAO ESP32C3 | 1 | [Seeed Studio XIAO ESP32C3, single](https://www.amazon.com/dp/B0B94JZ2YF) | The official one, without soldered headers. About $9.90 when checked |
| IR LEDs | 22 | [TSAL6400, 20 pack](https://www.amazon.com/dp/B08F53BGS7) | Two packs for the orb. One pack is enough for the other bodies |
| MOSFET | 1 | [IRLB8721PBF, 10 pack](https://www.amazon.com/dp/B07LG5BCDY) | Must say IRLB8721 |
| Resistors | 26 | [Avelis 1/4 W kit, 30 values](https://www.amazon.com/dp/B0FNRD8B3X) | Has all five values: 22, 100, 330, 4.7k and 10k |
| Capacitor | 1 | [ALLECIN kit, 24 values](https://www.amazon.com/dp/B0C1VBXCQM) | Use a 1000 uF 16 V one, 10 x 16 mm, the largest that fits |
| Perfboard | 1 | [3 x 7 cm double-sided, 5 pack](https://www.amazon.com/dp/B07T45HS5L) | Cut to 36 mm long. Holes are separate, so join them with wire |
| RGB lights | 2 | [WS2812B on 10 mm boards, 10 pack](https://www.amazon.com/dp/B0HDC53SBD) | Tiny pads to solder |
| Battery | 1 | [AKZYTUE 503035, 500 mAh, JST-PH](https://www.amazon.com/dp/B07S84SBV3) | Seller states a protection circuit. Check polarity with a meter |
| Battery lead | 1 | [JST-PH 2.0 pairs, 22 AWG, 10 pairs](https://www.amazon.com/dp/B0D4MDNZ9D) | Use the half that mates with the battery. Use this thicker wire for battery and LED power |
| Power switch | 1 | [MTS-102 mini toggle, 10 pack](https://www.amazon.com/dp/B0F21Z6FXR) | Listed at 6 A 125 VAC; no DC rating given |
| Arm button | 1 | [16 mm momentary, 24 pack](https://www.amazon.com/dp/B0H93NT9MH) | Check depth: 28 mm at most behind the flange, terminals included |
| Delay knob | 1 | [WH148 B10K, 10 pack](https://www.amazon.com/dp/B07WWLC33K) | Must be 3-pin with a 15 mm shaft |
| Thin wire | 2 m | [TUOFENG 28 AWG silicone, 6 colours](https://www.amazon.com/dp/B07G2HFCS1) | Signals only: rated 0.8 A |

## Glow and sound

The model uses Adafruit's parts, so buy these there: two [NeoPixel sticks](https://www.adafruit.com/product/1426), the [amplifier](https://www.adafruit.com/product/3006) and the [speaker](https://www.adafruit.com/product/3923).

## Optional

| For | Need | Listing | Check |
|---|---|---|---|
| Motion sensor | 1 | [GY-521 (MPU-6050), 3 pack](https://www.amazon.com/dp/B0H74JW12P) | Skip for now. The firmware does not use it yet |

## Basics (skip what you own)

| For | Need | Listing | Check |
|---|---|---|---|
| Lid screws | 3 | [M3 x 8 mm pan head, 100 pack](https://www.amazon.com/dp/B07YS4RVLH) | |
| Zip ties | 3 | [6 inch, 2.5 mm wide, 100 pack](https://www.amazon.com/dp/B078NST6HL) | |
| Heat-shrink | 1 | [530 piece kit](https://www.amazon.com/dp/B0DJP9S3XF) | |
| Foam tape | 1 | [12 mm wide, 1 mm thick, 8 rolls](https://www.amazon.com/dp/B0DNDT4XPK) | Any 1 mm double-sided foam tape works |

## Fit

The case was modelled around the Adafruit parts in the BOM. These are similar, not identical.
Measure the button, toggle, knob and battery when they arrive, before printing the case.
