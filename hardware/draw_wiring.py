#!/usr/bin/env python3
"""Draws wiring.svg. Standard library only: python3 draw_wiring.py"""
import os

W, H = 1500, 1300
RED, BLACK, ORANGE, GREEN, BLUE, PURPLE, YELLOW, TEAL = (
    '#d62728', '#222', '#e67e00', '#2a9d3a', '#1f6fd6', '#8e44ad', '#b8860b', '#0f8b8d')
out = []


def add(s): out.append(s)


def text(x, y, s, size=15, anchor='middle', color='#222', weight='normal'):
    s = s.replace('&', '&amp;').replace('<', '&lt;')
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{s}</text>')


def box(x, y, w, h, title='', sub='', fill='#f4f6f8', size=16):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#444" stroke-width="2"/>')
    if title: text(x + w / 2, y + h / 2 + (-2 if sub else 5), title, size, weight='bold')
    if sub: text(x + w / 2, y + h / 2 + 18, sub, 13, color='#555')


def wire(color, *pts, width=3):
    add(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')


def dot(x, y, color): add(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')


def pin(x, y, label, side, color='#222'):
    add(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" stroke="#444" stroke-width="2"/>')
    dx = 11 if side == 'in-right' else -11
    text(x + dx, y + 5, label, 13, 'start' if dx > 0 else 'end', color)


def res(x, y, label, vertical=False):
    w, h = (18, 44) if vertical else (50, 18)
    add(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="4" fill="#f3dfb8" stroke="#7a5a1e" stroke-width="2"/>')
    if vertical: text(x + 15, y + 5, label, 13, 'start')
    else: text(x, y - 14, label, 13)


def gnd(x, y):
    wire(BLACK, (x, y), (x, y + 12))
    for i, w in enumerate((14, 9, 4)):
        add(f'<line x1="{x - w}" y1="{y + 12 + i * 5}" x2="{x + w}" y2="{y + 12 + i * 5}" stroke="{BLACK}" stroke-width="3"/>')


def led(x, y):
    """Vertical IR LED: anode at y-14, cathode at y+14."""
    add(f'<polygon points="{x - 13},{y - 11} {x + 13},{y - 11} {x},{y + 11}" fill="#e9d5f5" stroke="{PURPLE}" stroke-width="2"/>')
    add(f'<line x1="{x - 13}" y1="{y + 11}" x2="{x + 13}" y2="{y + 11}" stroke="{PURPLE}" stroke-width="3"/>')


add(f'<rect width="{W}" height="{H}" fill="#fff"/>')
text(W / 2, 42, 'Laser tag grenade: wiring', 26, weight='bold')
text(W / 2, 68, 'Every ground symbol is the same connection: battery −, XIAO GND and XIAO BAT−', 15, color='#555')

# Battery rail
RAIL = 130
box(40, 105, 150, 90, 'LiPo 3.7 V', '500+ mAh, protected')
wire(RED, (190, RAIL), (250, RAIL))
text(200, RAIL - 9, '+', 18, color=RED, weight='bold')
box(250, 105, 110, 50, 'S1 power', fill='#fff3e0')
wire(RED, (360, RAIL), (1440, RAIL))
text(690, RAIL - 12, 'VBAT (switched battery +, 3.0-4.2 V)', 15, color=RED, weight='bold')
wire(BLACK, (190, 178), (215, 178), (215, 200)); text(200, 170, '−', 18); gnd(215, 200)

# Bulk capacitor
dot(430, RAIL, RED); wire(RED, (430, RAIL), (430, 185))
for y in (185, 197): add(f'<line x1="412" y1="{y}" x2="448" y2="{y}" stroke="#222" stroke-width="4"/>')
text(405, 184, '+', 16, 'end', RED); wire(BLACK, (430, 197), (430, 215)); gnd(430, 215)
text(400, 205, 'C1 1000 µF 10 V', 13, 'end'); text(400, 222, 'close to the IR LEDs', 12, 'end', '#555')

# XIAO, seen from above with USB at the top
X, Y, XW, XH = 560, 330, 250, 400
box(X, Y, XW, XH, fill='#e8f1fb')
box(X + 90, Y - 22, 70, 40, 'USB-C', fill='#cfd6dd', size=13)
text(X + XW / 2, Y + 190, 'XIAO', 20, weight='bold'); text(X + XW / 2, Y + 213, 'ESP32C3', 20, weight='bold')
text(X + XW / 2, Y + 236, 'top view', 13, color='#555')
L = {n: Y + 55 + i * 46 for i, n in enumerate(['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6'])}
R = {n: Y + 55 + i * 46 for i, n in enumerate(['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7'])}
for n, y in L.items(): pin(X, y, n, 'in-right', '#999' if n == 'D0' else '#222')
for n, y in R.items(): pin(X + XW, y, n, 'in-left', '#999' if n == '5V' else '#222')
pin(X + 90, Y + XH, '', 'in-right'); pin(X + 160, Y + XH, '', 'in-right')
text(X + 90, Y + XH - 12, 'BAT+', 13); text(X + 160, Y + XH - 12, 'BAT−', 13)
text(X + XW / 2, Y + XH - 32, 'pads underneath', 12, color='#555')
dot(520, RAIL, RED); wire(RED, (520, RAIL), (520, 775), (X + 90, 775), (X + 90, Y + XH + 5))
wire(BLACK, (X + 160, Y + XH + 5), (X + 160, 760)); gnd(X + 160, 760)
wire(BLACK, (X + XW + 5, R['GND']), (850, R['GND'])); gnd(850, R['GND'])

# 3V3 rail, routed under the board to the left-hand parts
wire(ORANGE, (X + XW + 5, R['3V3']), (890, R['3V3']), (890, 830), (330, 830))
text(700, 822, '3V3', 14, color=ORANGE, weight='bold')

# Delay knob
wire(ORANGE, (330, 830), (330, 300), (110, 300), (110, 318)); res(110, 340, 'R13 4.7k', True)
wire(ORANGE, (110, 362), (110, 390))
box(60, 390, 100, 80, 'RV1 10k', 'delay knob', fill='#eef7ee', size=14)
wire(GREEN, (160, 430), (440, 430), (440, L['D2']), (X - 5, L['D2'])); text(200, 422, 'wiper', 12, color=GREEN)
wire(BLACK, (110, 470), (110, 480)); gnd(110, 480)

# Arm button
box(60, 540, 100, 56, 'SW1 arm', 'push button', fill='#eef7ee', size=14)
wire(BLUE, (160, 555), (465, 555), (465, L['D3']), (X - 5, L['D3']))
wire(BLACK, (110, 596), (110, 604)); gnd(110, 604)

# Motion sensor
box(60, 670, 180, 130, fill='#f3ecfa'); text(135, 730, 'U2', 16, weight='bold'); text(135, 750, 'MPU-6050', 14, weight='bold')
text(135, 769, 'optional', 12, color='#555')
for y, n in ((690, 'VCC'), (712, 'SDA'), (734, 'SCL'), (756, 'INT'), (778, 'GND')): pin(240, y, n, 'in-left')
dot(330, 690, ORANGE); wire(ORANGE, (245, 690), (330, 690))
wire(TEAL, (245, 712), (485, 712), (485, L['D4']), (X - 5, L['D4']))
wire(YELLOW, (245, 734), (502, 734), (502, L['D5']), (X - 5, L['D5']))
wire(PURPLE, (245, 756), (375, 756), (375, 860), (870, 860), (870, R['D7']), (X + XW + 5, R['D7']))
wire(BLACK, (245, 778), (275, 778)); gnd(275, 778)

# RGB lights
wire(GREEN, (X - 5, L['D6']), (540, L['D6']), (540, 905), (405, 905)); res(430, 905, 'R14 330')
wire(GREEN, (405, 905), (330, 905))
box(210, 880, 120, 90, 'RGB2', 'WS2812B', fill='#fdf0f0', size=15); box(40, 880, 120, 90, 'RGB1', 'WS2812B', fill='#fdf0f0', size=15)
text(323, 899, 'DIN', 11, 'end'); text(217, 899, 'DOUT', 11, 'start'); text(153, 899, 'DIN', 11, 'end')
wire(GREEN, (210, 905), (160, 905))
dot(520, 775, RED); wire(RED, (520, 775), (520, 1010), (185, 1010), (185, 950), (210, 950)); wire(RED, (185, 950), (160, 950)); dot(185, 950, RED)
wire(BLACK, (270, 970), (270, 975)); gnd(270, 975); wire(BLACK, (100, 970), (100, 975)); gnd(100, 975)
text(350, 1002, 'VBAT', 13, color=RED, weight='bold')

# IR LEDs
xs = [960, 1040, 1120, 1240, 1320, 1400]
names = ['IR1', 'IR2', 'IR3', 'IR20', 'IR21', 'IR22']
for i, (x, n) in enumerate(zip(xs, names)):
    dot(x, RAIL, RED); wire(RED, (x, RAIL), (x, 180)); res(x, 202, '22', True)
    wire(PURPLE, (x, 224), (x, 285)); led(x, 296); wire(PURPLE, (x, 307), (x, 360)); dot(x, 360, PURPLE)
    text(x + 18, 300, n, 14, 'start', weight='bold')
text(1192, 205, '. . .', 22, weight='bold'); text(1192, 300, '. . .', 22, weight='bold')
wire(PURPLE, (960, 360), (1400, 360))
text(1180, 392, '22 IR LEDs on the orb, 10 on the other bodies, each with a 22 Ω resistor on its leg', 14)
text(1180, 411, 'Long leg (+) to the resistor, flat side (−) to the MOSFET', 13, color='#555')

box(903, RAIL - 13, 24, 26, fill='#fff'); text(915, RAIL + 5, '+', 16, weight='bold'); text(915, RAIL - 20, 'LED plug, +', 13)

# MOSFET driver
box(1130, 470, 130, 110, 'Q1', 'IRLB8721', fill='#fdeedd')
dot(1195, 360, PURPLE); wire(PURPLE, (1195, 360), (1195, 380)); wire(PURPLE, (1195, 420), (1195, 470)); box(1183, 428, 24, 26, fill='#fff'); text(1195, 446, '−', 16, weight='bold'); text(1215, 446, 'LED plug, −', 13, 'start'); text(1205, 488, 'drain', 12, 'start')
wire(BLACK, (1195, 580), (1195, 600)); gnd(1195, 600); text(1205, 574, 'source', 12, 'start')
wire(BLUE, (X + XW + 5, R['D10']), (1130, R['D10'])); text(1138, R['D10'] + 5, 'gate', 12, 'start')
res(970, R['D10'], 'R11 100'); dot(1060, R['D10'], BLUE)
wire(BLUE, (1060, R['D10']), (1060, 570)); res(1060, 592, 'R12 10k', True); wire(BLACK, (1060, 614), (1060, 625)); gnd(1060, 625)

# Glow and sound (optional)
add(f'<rect x="8" y="1040" width="1040" height="242" rx="10" fill="none" stroke="#888" stroke-width="2" stroke-dasharray="8 6"/>')
text(28, 1266, 'Optional: glow and sound', 16, 'start', weight='bold')
wire(GREEN, (40, 905), (22, 905), (22, 1105), (40, 1105)); text(47, 899, 'DOUT', 11, 'start')
for x, n in ((40, 'Stick 1'), (250, 'Stick 2')):
    box(x, 1080, 150, 90, n, '8 x WS2812B', fill='#fdf0f0', size=15)
    text(x + 7, 1099, 'DIN', 11, 'start'); text(x + 7, 1144, '5V' if x > 40 else '', 11, 'start')
    wire(BLACK, (x + 75, 1170), (x + 75, 1175)); gnd(x + 75, 1175)
text(183, 1099, 'DOUT', 11, 'end'); text(183, 1144, '5V', 11, 'end')
wire(GREEN, (190, 1105), (250, 1105))
wire(RED, (190, 1150), (250, 1150)); dot(220, 1150, RED); wire(RED, (220, 1150), (220, 1225), (520, 1225))
dot(520, 1010, RED); wire(RED, (520, 1010), (520, 1225)); dot(520, 1160, RED); wire(RED, (520, 1160), (615, 1160))
box(620, 1080, 170, 140, fill='#eaf6f6'); text(705, 1136, 'U3', 16, weight='bold'); text(705, 1156, 'MAX98357A', 14, weight='bold'); text(705, 1174, 'amplifier', 12, color='#555')
PINK = '#d6336c'
wire(PINK, (X - 5, L['D1']), (531, L['D1']), (531, 1110), (615, 1110))
wire(BLUE, (X + XW + 5, R['D8']), (832, R['D8']), (832, 1105), (795, 1105))
wire(ORANGE, (X + XW + 5, R['D9']), (851, R['D9']), (851, 1130), (795, 1130))
pin(620, 1110, 'DIN', 'in-right'); pin(620, 1160, 'VIN', 'in-right')
for y, n in ((1105, 'BCLK'), (1130, 'LRC'), (1180, '+'), (1204, '−')): pin(790, y, n, 'in-left')
wire(BLACK, (705, 1220), (705, 1228)); gnd(705, 1228)
box(900, 1160, 120, 64, 'Speaker', '8 Ω, 1 W', fill='#eaf6f6', size=15)
wire(PURPLE, (795, 1180), (900, 1180)); wire(PURPLE, (795, 1204), (900, 1204))

# Notes
box(930, 700, 530, 330, fill='#fbfbf4')
text(950, 730, 'Check before power-up', 17, 'start', weight='bold')
for i, s in enumerate([
        '1. Measure the battery plug: polarity varies between sellers.',
        '2. IRLB8721, label facing you: gate, drain, source.',
        '    The metal tab is also the drain, so keep it insulated.',
        '3. C1 is polarised: the stripe marks its − side.',
        '4. LED power comes from VBAT, never from 3V3 or 5V.',
        '5. S1 must be on to charge the battery over USB.',
        '6. No connection: D0 and 5V.',
        '7. R13 keeps the knob within the range the chip can measure.',
        '8. Neither speaker wire may touch ground.',
        '9. Crossing lines join only where there is a dot.']):
    text(950, 762 + i * 28, s, 14.5, 'start')

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'wiring.svg'), 'w', encoding='utf-8') as f:
    f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">\n' + '\n'.join(out) + '\n</svg>\n')
