#!/usr/bin/env python3
"""Finds a path for every wire in the electronics module and writes wires.json.

    python3 route_wires.py module.stl

module.stl is the "Electronics module" component exported from Fusion in mm.
Wires go around the parts and each other, and stay inside the space every body
leaves for the module. Standard library only. modular_grenade.py draws the result.
"""
import heapq
import json
import math
import os
import struct
import sys

G = 0.7                                   # grid size, mm
LO, HI = (-28.7, -28.7, -78.4), (28.7, 28.7, 0.0)
N = [int((b - a) / G) + 1 for a, b in zip(LO, HI)]
SLACK = 25                                # extra mm to cut, for stripping and slack
BOSSES = [(25.3, 78, 4.3), (25.3, 180, 4.3), (25.3, 305, 4.3), (24.6, 145, 5.0)]  # the bodies' screw posts


def pin(i): return -4.9 - 2.54 * i        # height of the XIAO pads, from the USB end


D = {f'D{i}': (-4.4, 3.8, pin(i)) for i in range(7)}
D.update({n: (-19.6, 3.8, pin(i)) for i, n in enumerate(('5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7'))})


def board(x, z): return x, 5.5, z         # a hole on the driver board, parts side
def gnd(i): return board(-11.43 + 2.54 * i, -31.2)
def vbat(i): return board(-11.43 + 2.54 * i, -33.7)
def sensor(i): return -10.16 + 2.54 * i, -2.3, -26.5
def amp(i): return -7.62 + 2.54 * i, -8.0, -27.5


def light(side, end, k):
    """Status light under the plate: side -1 or 1, input end -1 or output end 1, pad -1..1."""
    r = math.hypot(17.5, 9)
    ux, uy, vx, vy = 9 / r, side * 17.5 / r, side * 17.5 / r, -9 / r
    return side * 17.5 + end * 4.5 * ux + 2.2 * k * vx, -9 + end * 4.5 * uy + 2.2 * k * vy, -2.6


def stick(side, end, k): return side * 17.3, 2.6 * k * side, -26.2 if end == 'top' else -73.4


RED, BLACK, ORANGE, GREEN, BLUE, TEAL, YELLOW, PURPLE, PINK = 'red black orange green blue teal yellow purple pink'.split()
WIRES = [  # group, name, colour, from, to
    ('Power', 'Battery + to switch', RED, (13.8, -3.0, -28.6), (-6.0, 17, -14.2)),
    ('Power', 'Battery - to GND', BLACK, (13.8, -5.4, -28.6), gnd(9)),
    ('Power', 'Switch to VBAT', RED, (-1.3, 17, -14.2), vbat(3)),
    ('LED plug', 'VBAT to LED plug +', RED, board(13.97, -56.6), (3, 4, -73)),
    ('LED plug', 'Q1 drain to LED plug -', BLACK, board(-8.9, -64.2), (-3, 4, -73)),
    ('Power', 'VBAT to XIAO BAT+', RED, vbat(1), (-14, 2.1, -18.5)),
    ('Power', 'GND to XIAO BAT-', BLACK, gnd(1), (-10, 2.1, -18.5)),
    ('Power', 'XIAO GND', BLACK, D['GND'], gnd(0)),
    ('Controls', '3V3 to R13', ORANGE, D['3V3'], board(13.97, -41.3)),
    ('Controls', 'R13 to knob', ORANGE, board(1.27, -38.8), (11.7, -2.9, -4.3)),
    ('Controls', 'Knob wiper to D2', GREEN, (7.0, -1.2, -4.3), D['D2']),
    ('Controls', 'Knob to GND', BLACK, (2.2, 0.6, -4.3), gnd(5)),
    ('Controls', 'Button to D3', BLUE, (8.7, 11, -16.2), D['D3']),
    ('Controls', 'Button to GND', BLACK, (17.3, 11, -16.2), gnd(8)),
    ('Controls', 'D10 to R11 (gate)', BLUE, D['D10'], board(13.97, -43.9)),
    ('Sensor', '3V3 to sensor', ORANGE, board(13.97, -38.8), sensor(0)),
    ('Sensor', 'Sensor GND', BLACK, sensor(2), gnd(2)),
    ('Sensor', 'Sensor SCL to D5', YELLOW, sensor(3), D['D5']),
    ('Sensor', 'Sensor SDA to D4', TEAL, sensor(4), D['D4']),
    ('Sensor', 'Sensor INT to D7', PURPLE, sensor(8), D['D7']),
    ('Lights', 'D6 to R14', GREEN, D['D6'], board(-1.27, -36.3)),
    ('Lights', 'R14 to RGB2 DIN', GREEN, board(-13.97, -38.8), light(-1, -1, 0)),
    ('Lights', 'RGB2 DOUT to RGB1 DIN', GREEN, light(-1, 1, 0), light(1, -1, 0)),
    ('Lights', 'RGB1 DOUT to stick 1 DIN', GREEN, light(1, 1, 0), stick(1, 'top', 0)),
    ('Lights', 'Stick 1 DOUT to stick 2 DIN', GREEN, stick(1, 'bottom', 0), stick(-1, 'bottom', 0)),
    ('Lights', 'VBAT to RGB2', RED, vbat(0), light(-1, -1, 1)),
    ('Lights', 'GND to RGB2', BLACK, gnd(3), light(-1, -1, -1)),
    ('Lights', 'RGB2 to RGB1 5V', RED, light(-1, 1, 1), light(1, -1, 1)),
    ('Lights', 'RGB2 to RGB1 GND', BLACK, light(-1, 1, -1), light(1, -1, -1)),
    ('Lights', 'VBAT to stick 1', RED, vbat(9), stick(1, 'top', 1)),
    ('Lights', 'GND to stick 1', BLACK, gnd(7), stick(1, 'top', -1)),
    ('Lights', 'Stick 1 to stick 2 5V', RED, stick(1, 'bottom', 1), stick(-1, 'bottom', 1)),
    ('Lights', 'Stick 1 to stick 2 GND', BLACK, stick(1, 'bottom', -1), stick(-1, 'bottom', -1)),
    ('Sound', 'D9 to amplifier LRC', ORANGE, D['D9'], amp(0)),
    ('Sound', 'D8 to amplifier BCLK', BLUE, D['D8'], amp(1)),
    ('Sound', 'D1 to amplifier DIN', PINK, D['D1'], amp(2)),
    ('Sound', 'Amplifier GND', BLACK, amp(5), gnd(6)),
    ('Sound', 'VBAT to amplifier', RED, vbat(8), amp(6)),
    ('Sound', 'Amplifier + to speaker', PURPLE, (-1.8, -11.4, -14.5), (-2.2, -8.2, -30.8)),
    ('Sound', 'Amplifier - to speaker', PURPLE, (1.7, -11.4, -14.5), (2.2, -8.2, -30.8)),
]


def cell(p): return tuple(int(round((v - a) / G)) for v, a in zip(p, LO))
def mm(c): return tuple(a + i * G for i, a in zip(c, LO))
def index(c): return (c[0] * N[1] + c[1]) * N[2] + c[2]


def load(path):
    """Marks the grid cells on both sides of every surface, so no path slips through."""
    raw, full = open(path, 'rb').read(), bytearray(N[0] * N[1] * N[2])
    for i in range(struct.unpack('<I', raw[80:84])[0]):
        v = struct.unpack('<9f', raw[96 + i * 50:132 + i * 50])
        a, b, c = v[:3], v[3:6], v[6:]
        if a[2] > 0 and b[2] > 0 and c[2] > 0:
            continue
        n = max(1, int(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / (G * 0.6)) + 1)
        for j in range(n + 1):
            for k in range(n + 1 - j):
                s, t = j / n, k / n
                q = [int((a[m] + (b[m] - a[m]) * s + (c[m] - a[m]) * t - LO[m]) / G) for m in range(3)]
                if all(0 <= q[m] < N[m] - 1 for m in range(3)):
                    i = index(q)
                    for y in (0, N[2], N[1] * N[2], (N[1] + 1) * N[2]):
                        full[i + y] = full[i + y + 1] = 1
    return full


def outside(p):
    r = math.hypot(p[0], p[1])
    if r > (27.4 if p[2] > -23.5 else 22.5) or p[2] > -0.6:
        return True
    return any(math.hypot(p[0] - R * math.cos(math.radians(a)), p[1] - R * math.sin(math.radians(a))) < d for R, a, d in BOSSES)


STEPS = [(i, j, k, math.sqrt(i * i + j * j + k * k)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k]


def route(cost, a, b):
    s, t = cell(a), cell(b)
    best, back, heap = {s: 0}, {}, [(0, s)]
    while heap:
        _, c = heapq.heappop(heap)
        if c == t:
            break
        for i, j, k, d in STEPS:
            q = c[0] + i, c[1] + j, c[2] + k
            if not (0 <= q[0] < N[0] and 0 <= q[1] < N[1] and 0 <= q[2] < N[2]):
                continue
            w = cost[index(q)]
            if w == 255:
                continue
            free = math.dist(mm(q), a) < 1.5 or math.dist(mm(q), b) < 1.5   # the solder joint itself
            g = best[c] + d * (1 + (min(w, 8) if free else w))
            if g < best.get(q, 1e9):
                best[q], back[q] = g, c
                heapq.heappush(heap, (g + math.dist(q, t), q))
    path = [t]
    while path[-1] != s:
        path.append(back[path[-1]])
    return path[::-1]


def smooth(p):
    p = [p[0]] + p[1:-1:4] + [p[-1]]
    for _ in range(2):
        p = [p[0]] + [tuple((u * a + (1 - u) * b) for a, b in zip(p[i - 1], p[i])) for i in range(1, len(p)) for u in (0.75, 0.25)] + [p[-1]]
    out = [p[0]]
    for i in range(1, len(p) - 1):  # drop points on a nearly straight run
        if math.dist(p[i], out[-1]) > 1.2:
            u, v = [b - a for a, b in zip(out[-1], p[i])], [b - a for a, b in zip(p[i], p[i + 1])]
            if sum(x * y for x, y in zip(u, v)) < 0.996 * math.hypot(*u) * math.hypot(*v) or math.dist(p[i], out[-1]) > 8:
                out.append(p[i])
    return out + [p[-1]]


def main(stl):
    full = load(stl)
    cost = bytearray(len(full))
    for x in range(N[0]):
        for y in range(N[1]):
            for z in range(N[2]):
                i = index((x, y, z))
                cost[i] = 255 if outside(mm((x, y, z))) else 60 if full[i] else 0
    done, tight = [], 0
    for group, name, colour, a, b in sorted(WIRES, key=lambda w: math.dist(w[3], w[4])):
        for p in (a, b):
            c = index(cell(p))
            cost[c] = min(cost[c], 60)
        path = route(cost, a, b)
        clear = [q for q in path if min(math.dist(mm(q), e) for e in (a, b)) >= 1.5]
        squeeze = [q for q in clear if cost[index(q)] == 60]
        cross = [q for q in clear if cost[index(q)] == 20]
        for c in path:
            i = index(c)
            if cost[i] < 20:
                cost[i] = 20                                      # later wires go around
        pts = smooth([a] + [mm(c) for c in path[1:-1]] + [b])
        length = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        note = ''
        if squeeze:
            tight += 1
            note = f'  TIGHT: {len(squeeze) * G:.1f} mm through a part near ' + str(tuple(round(v) for v in mm(squeeze[0])))
        print(f'{name:32}{colour:8}{length:5.0f} mm{note}{"  crosses a wire" if cross else ""}')
        done.append(dict(group=group, name=name, color=colour, cut_mm=int(math.ceil((length + SLACK) / 5) * 5),
                         points=[[round(v, 2) for v in p] for p in pts]))
    names, groups = [w[1] for w in WIRES], list(dict.fromkeys(w[0] for w in WIRES))
    done.sort(key=lambda w: (groups.index(w['group']), names.index(w['name'])))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wires.json')
    with open(out, 'w') as f:
        f.write('[\n' + ',\n'.join(json.dumps(w) for w in done) + '\n]\n')
    print(f'{len(done)} wires, {tight} tight, {sum(w["cut_mm"] for w in done) / 1000:.1f} m to cut')


if __name__ == '__main__':
    main(sys.argv[1])
