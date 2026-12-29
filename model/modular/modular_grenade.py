"""Modular laser tag grenade for Autodesk Fusion: one electronics module, any body.

Run it from Utilities > Scripts and Add-Ins. It opens a new design.

The origin is the centre of the mounting face. The module hangs below it (-z)
and its controls stick up (+z). To make a new body, model any shell around the
origin, then use the two bodies in "Mount kit":
  1. Combine > Cut the shell with "Cut this away" (keep tools)
  2. Combine > Join the shell with "Join this" (keep tools)
The example bodies below are made exactly that way.
"""
import importlib
import math
import os
import sys

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grenade_case as gc  # noqa: E402  shared drawing helpers and part files
importlib.reload(gc)

F, P, val = adsk.fusion, gc.P, gc.val
JOIN, CUT, NEW = gc.JOIN, gc.CUT, gc.NEW
V3 = adsk.core.Vector3D.create

SHARED = ('fit', 'led_d', 'pot_d', 'pot_y', 'btn_d', 'btn_x', 'btn_y', 'sw_d', 'sw_x', 'sw_y', 'usb_x', 'usb_y',
          'usb_w', 'usb_h', 'rgb_d', 'rgb_x', 'rgb_y', 'rgb_skin', 'xiao_l')
PARAMS = [p for p in gc.PARAMS if p[0] in SHARED] + [
    # The interface every body shares
    ('plate_d', '59 mm', 'Control plate diameter'),
    ('plate_t', '3 mm', 'Control plate thickness'),
    ('bore_d', '56 mm', 'Opening under the plate'),
    ('top_depth', '24 mm', 'Depth of the wide part of the module'),
    ('low_d', '46 mm', 'Width of the module below that'),
    ('core_h', '68 mm', 'Module length below the mounting face'),
    ('wire_h', '10 mm', 'Room under the spine for the LED plug, between the RGB sticks'),
    ('screw_r', '25.3 mm', 'Mounting screw distance from the centre'),
    ('screw_d', '3.3 mm', 'M3 clearance hole in the plate'),
    ('pilot_d', '2.6 mm', 'M3 pilot hole. About 4 mm for heat-set inserts'),
    ('boss_d', '8 mm', 'Screw boss'),
    ('boss_h', '8 mm', 'Screw boss height, before its 45 degree slope'),
    ('port_r', '24.6 mm', 'Upward LED position'),
    ('port_d', '6.2 mm', 'Hole in the plate for the upward LED'),
    ('port_boss_d', '9.4 mm', 'Boss that holds the upward LED'),
    ('ring_d', '62 mm', 'Outside of the mounting ring'),
    # Module frame
    ('spine_t', '3 mm', 'Spine thickness'),
    ('spine_w', '35.4 mm', 'Spine width'),
    ('neck_w', '17 mm', 'Spine width behind the XIAO'),
    ('neck_h', '28 mm', 'Length of the narrow part'),
    ('rib_t', '2.6 mm', 'Stiffening rib'),
    ('rib_w', '9.5 mm', 'Stiffening rib depth'),
    # Example bodies
    ('floor_t', '9 mm', 'Floor, including the bottom LED pocket'),
    ('crown_h', '18 mm', 'Rim above the plate that guards the controls'),
    ('led_z', '44 mm', 'LED ring distance below the mounting face'),
    ('led_pocket_d', '16 mm', 'Recess that protects the bottom LED'),
    ('led_seat', '3 mm', 'Material the bottom LED sits in'),
    ('a_d', '64 mm', 'Classic: outside diameter'),
    ('a_bump', '6 mm', 'Classic: how far the bumpers stick out'),
    ('b_r', '42 mm', 'Barrel: largest radius'),
    ('b_wall', '3.5 mm', 'Barrel: wall'),
    ('c_r', '54 mm', 'Orb: ball radius'),
    ('c_z', '36 mm', 'Orb: ball centre distance below the mounting face'),
    ('c_neck', '34 mm', 'Orb: collar radius'),
    ('c_in', '49 mm', 'Orb: inside radius at the LEDs. Larger makes them stick out more'),
]
DERIVED = [
    ('floor_z', 'core_h + wire_h', 'Top of the floor, below the mounting face'),
    ('base_z', 'floor_z + floor_t', 'Bottom of the bodies, below the mounting face'),
    ('rim_z', 'plate_t + crown_h', 'Top of the bodies'),
]
SCREW_ANGLES = (78, 180, 305)
PORT_ANGLE = 145
# Extra LEDs on the orb: how many, first angle around, tilt from level. Mounted from
# the outside. They are set when the script runs, so change them here, not in Fusion.
ORB_RINGS = ((6, 0, 30), (6, 30, -42))
ORB_SEAT, ORB_PROUD = 48.3, 1.1  # mm from the ball centre to the LED seat, and seat to flange top
LEDS = 8


def polar(r, a):
    x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
    return f'{r} * {x:.6f}' if abs(x) > 1e-9 else '0 mm', f'{r} * {y:.6f}' if abs(y) > 1e-9 else '0 mm'


class Part(gc.Part):
    def __init__(self, design, name, parent=None):
        self.units = design.unitsManager
        self.occ = (parent or design.rootComponent).occurrences.addNewComponent(adsk.core.Matrix3D.create())
        self.comp = self.occ.component
        self.comp.name = name
        self.body = None

    def _pin(self, sk, pt, x, y):
        """Like _place, but skips what Fusion's automatic constraints already fix."""
        o, g, D = sk.originPoint, pt.geometry, F.DimensionOrientations
        for k, e, zero, way, text in (('x', x, sk.geometricConstraints.addVerticalPoints, D.HorizontalDimensionOrientation, P(g.x / 2, g.y - 1, 0)),
                                      ('y', y, sk.geometricConstraints.addHorizontalPoints, D.VerticalDimensionOrientation, P(g.x - 1, g.y / 2, 0))):
            if pt.isFullyConstrained:
                return
            try:
                if abs(self.num(e)) < 1e-6:
                    zero(o, pt)
                else:
                    sk.sketchDimensions.addDistanceDimension(o, pt, way, text).parameter.expression = f'abs({e})'
            except RuntimeError as err:
                if 'OVER_CONSTRAIN' not in str(err):
                    raise
                # Line it up with an earlier point at the same distance instead.
                for q in sk.sketchPoints:
                    if q != pt and q.isFullyConstrained and abs(getattr(q.geometry, k) - getattr(g, k)) < 1e-6:
                        try:
                            zero(q, pt)
                            break
                        except RuntimeError:
                            continue

    def revolve(self, name, points, op):
        """Spins a closed outline of (radius, z) expressions around the z axis."""
        sk = self.comp.sketches.add(self.comp.xZConstructionPlane)
        sk.name = name
        pts = [P(self.num(r), -self.num(z), 0) for r, z in points]  # sketch y is -z here
        lines, first = [], None
        for i in range(len(pts)):
            a = pts[0] if i == 0 else lines[-1].endSketchPoint
            b = first if i == len(pts) - 1 else pts[i + 1]
            lines.append(sk.sketchCurves.sketchLines.addByTwoPoints(a, b))
            first = first or lines[0].startSketchPoint
        for line, (r, z) in zip(lines, points):
            self._pin(sk, line.startSketchPoint, r, f'-({z})')
        assert sk.isFullyConstrained, name
        rev = self.comp.features.revolveFeatures
        inp = rev.createInput(sk.profiles.item(0), self.comp.zConstructionAxis, op)
        inp.setAngleExtent(False, val('360 deg'))
        if self.body:
            inp.participantBodies = [self.body]
        f = rev.add(inp)
        f.name = name
        if not self.body:
            self.body = f.bodies.item(0)
            self.body.name = self.comp.name
        sk.isVisible = False
        return f

    def ball(self, name, radius, z):
        """A sphere on the z axis, centred at height z."""
        sk = self.comp.sketches.add(self.comp.xZConstructionPlane)
        sk.name = name
        self._circle(sk, '0 mm', f'-({z})', f'2 * {radius}')
        c, r = -self.num(z), self.num(radius) + 1
        axis = sk.sketchCurves.sketchLines.addByTwoPoints(P(0, c - r, 0), P(0, c + r, 0))
        axis.isConstruction = False
        rev = self.comp.features.revolveFeatures
        inp = rev.createInput(sk.profiles.item(0), self.comp.zConstructionAxis, NEW)
        inp.setAngleExtent(False, val('360 deg'))
        f = rev.add(inp)
        f.name, sk.isVisible = name, False
        self.body = f.bodies.item(0)
        self.body.name = self.comp.name

    def soften(self, name, radius, z, size):
        """Rounds the circular edge with this radius nearest to height z."""
        rings = [e for e in self.body.edges if isinstance(e.geometry, adsk.core.Circle3D)
                 and abs(e.geometry.radius - self.num(radius)) < 1e-4]
        edges = adsk.core.ObjectCollection.create()
        edges.add(min(rings, key=lambda e: abs(e.geometry.center.z - self.num(z))))
        fi = self.comp.features.filletFeatures.createInput()
        fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, val(size), True)
        self.comp.features.filletFeatures.add(fi).name = name

    def led_ring(self, reach):
        """Eight LED holes around the body, led_z below the mounting face."""
        planes = self.comp.constructionPlanes
        pi = planes.createInput()
        pi.setByAngle(self.comp.zConstructionAxis, val('112.5 deg'), self.comp.xZConstructionPlane)
        plane = planes.add(pi)
        plane.name, plane.isLightBulbOn = 'LED plane', False
        sk = self.comp.sketches.add(plane)
        sk.name = 'LED ring'
        c = sk.modelToSketchSpace(P(0, 0, -self.num('led_z')))
        xy = [f'{1 if v > 0 else -1} * led_z' if abs(v) > 1e-6 else '0 mm' for v in (c.x, c.y)]
        self._circle(sk, *xy, 'led_d')
        assert sk.isFullyConstrained
        ext = self.comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), CUT)
        n, a = plane.geometry.normal, math.radians(22.5)
        out = n.x * math.cos(a) + n.y * math.sin(a)
        assert abs(out) > 0.999
        D = F.ExtentDirections
        inp.setOneSideExtent(F.DistanceExtentDefinition.create(val(reach)),
                             D.PositiveExtentDirection if out > 0 else D.NegativeExtentDirection)
        inp.participantBodies = [self.body]
        hole = ext.add(inp)
        hole.name, sk.isVisible = 'LED ring', False
        items = adsk.core.ObjectCollection.create()
        items.add(hole)
        pats = self.comp.features.circularPatternFeatures
        pi = pats.createInput(items, self.comp.zConstructionAxis)
        pi.quantity, pi.totalAngle = val(LEDS), val('360 deg')
        pats.add(pi).name = 'LED ring pattern'

    def aimed_ring(self, name, count, start, tilt, centre_z, depth):
        """LED pockets that point straight out from a ball, drilled from outside.

        6.4 mm wide down to the seat, then 4.6 mm for the legs and resistor.
        """
        planes = self.comp.constructionPlanes
        pi = planes.createInput()
        pi.setByAngle(self.comp.zConstructionAxis, val(f'{start} deg'), self.comp.xZConstructionPlane)
        plane = planes.add(pi)
        plane.name, plane.isLightBulbOn = name + ' plane', False
        sk = self.comp.sketches.add(plane)
        sk.name = name
        a, e = math.radians(start), math.radians(tilt)

        def at(along, off):  # mm along the LED's axis and sideways from it
            rad, z = along * math.cos(e) - off * math.sin(e), along * math.sin(e) + off * math.cos(e)
            q = sk.modelToSketchSpace(P(rad * math.cos(a) / 10, rad * math.sin(a) / 10, centre_z + z / 10))
            assert abs(q.z) < 1e-6, f'{name}: wrong plane'
            return P(q.x, q.y, 0)

        pts = [at(*v) for v in ((depth, 0), (62, 0), (62, 3.2), (ORB_SEAT, 3.2), (ORB_SEAT, 2.3), (depth, 2.3))]
        add, lines = sk.sketchCurves.sketchLines.addByTwoPoints, []
        for i in range(6):
            lines.append(add(lines[-1].endSketchPoint if lines else pts[0], lines[0].startSketchPoint if i == 5 else pts[i + 1]))
        for line in lines:
            line.isFixed = True
        rev = self.comp.features.revolveFeatures
        inp = rev.createInput(sk.profiles.item(0), lines[0], CUT)
        inp.setAngleExtent(False, val('360 deg'))
        inp.participantBodies = [self.body]
        hole = rev.add(inp)
        hole.name, sk.isVisible = name, False
        items = adsk.core.ObjectCollection.create()
        items.add(hole)
        pats = self.comp.features.circularPatternFeatures
        pi = pats.createInput(items, self.comp.zConstructionAxis)
        pi.quantity, pi.totalAngle = val(count), val('360 deg')
        pats.add(pi).name = name + ' pattern'

    def bottom_led(self):
        self.cyl('Bottom LED pocket', '0 mm', '0 mm', 'led_pocket_d', '-base_z', 'floor_t - led_seat', CUT)
        self.cyl('Bottom LED hole', '0 mm', '0 mm', 'led_d', '-base_z', 'floor_t + 1 mm', CUT)


def make_core(design, module):
    b = Part(design, 'Core', module)
    b.cyl('Control plate', '0 mm', '0 mm', 'plate_d', '0 mm', 'plate_t', NEW)
    b.block('Neck', 'usb_x', '0 mm', 'neck_w', 'spine_t', '-neck_h', 'neck_h', JOIN)
    b.block('Spine', '0 mm', '0 mm', 'spine_w', 'spine_t', '-core_h', 'core_h - neck_h', JOIN)
    b.block('Rib', '-1.6 mm', 'rib_w / 2', 'rib_t', 'rib_w', '-neck_h', 'neck_h', JOIN)
    b.block('XIAO stop', 'usb_x', 'spine_t / 2 + 1.1 mm', 'neck_w', '2.2 mm', '-(xiao_l + 3.5 mm)', '3 mm', JOIN)
    for side, s in (('Left', '-'), ('Right', '')):  # flat backs for the RGB sticks
        b.block(f'{side} light rail', f'{s}(spine_w / 2 - 0.25 mm)', '0 mm', '1.5 mm', '10 mm', '-core_h', 'core_h - neck_h', JOIN)
    b.block('Left light clearance', '-19.6 mm', '0 mm', '3.4 mm', '12 mm', '-neck_h', '4.4 mm', CUT)
    for where, z in (('upper', '38 mm'), ('lower', '66.4 mm')):
        for side, s in (('left', '-'), ('right', '')):
            b.block(f'Tie notch {where} {side}', f'{s}spine_w / 2', '0 mm', '3.6 mm', '12 mm', f'-({z})', '4 mm', CUT)
    through = ('-0.1 mm', 'plate_t + 0.2 mm', CUT)
    for i, (x, y) in enumerate(((-4, -3), (0, -3), (4, -3), (-2, -6), (2, -6)), 1):
        b.cyl(f'Sound hole {i}', f'{x} mm', f'{y} mm', '2.4 mm', *through)
    for i, a in enumerate(SCREW_ANGLES, 1):
        b.cyl(f'Mounting screw {i}', *polar('screw_r', a), 'screw_d', *through)
    b.cyl('Upward LED', *polar('port_r', PORT_ANGLE), 'port_d', *through)
    b.cyl('Delay knob', '0 mm', 'pot_y', 'pot_d', *through)
    b.cyl('Arm button', 'btn_x', 'btn_y', 'btn_d', *through)
    b.cyl('Power switch', 'sw_x', 'sw_y', 'sw_d', *through)
    b.block('USB-C', 'usb_x', 'usb_y', 'usb_w', 'usb_h', *through)
    for name, s in (('Left light', '-'), ('Right light', '')):
        b.cyl(name, f'{s}rgb_x', 'rgb_y', 'rgb_d', '0 mm', 'plate_t - rgb_skin', CUT)
    return b


def make_kit(design):
    """The two tool bodies that turn any shell into a grenade body."""
    c = Part(design, 'Cut this away')
    c.cyl('Plate pocket', '0 mm', '0 mm', 'plate_d + 2 * fit', '0 mm', '60 mm', NEW)
    c.cyl('Wide part', '0 mm', '0 mm', 'bore_d', '-top_depth', 'top_depth', JOIN)
    c.cyl('Narrow part', '0 mm', '0 mm', 'low_d', '-floor_z', 'floor_z - top_depth', JOIN)

    j = Part(design, 'Join this')
    full = 'boss_h + 8 mm'
    j.cyl('Ring', '0 mm', '0 mm', 'ring_d', f'-({full})', full, NEW)
    j.cyl('Ring bore', '0 mm', '0 mm', 'bore_d', f'-({full})', full, CUT)
    for i, a in enumerate(SCREW_ANGLES, 1):
        j.cyl(f'Boss {i}', *polar('screw_r', a), 'boss_d', f'-({full})', full, JOIN)
    j.cyl('Upward LED boss', *polar('port_r', PORT_ANGLE), 'port_boss_d', f'-({full})', full, JOIN)
    # 45 degree undersides, so bodies print upright without supports.
    j.revolve('Slope', [('0 mm', f'-({full}) - 1 mm'), ('0 mm', '-boss_h'), ('bore_d / 2 - 8 mm', '-boss_h'),
                        ('bore_d / 2', f'-({full})'), ('bore_d / 2', f'-({full}) - 1 mm')], CUT)
    for i, a in enumerate(SCREW_ANGLES, 1):
        j.cyl(f'Pilot {i}', *polar('screw_r', a), 'pilot_d', f'-({full}) - 1 mm', f'{full} + 2 mm', CUT)
    x, y = polar('port_r', PORT_ANGLE)
    j.cyl('LED hole', x, y, 'led_d', f'-({full}) - 1 mm', f'{full} + 2 mm', CUT)
    j.cyl('LED flange', x, y, '6.4 mm', f'-({full}) - 1 mm', f'{full} - 2 mm', CUT)
    return c, j


def fit_mount(design, shell, kit):
    for tool, op in zip(kit, (CUT, JOIN)):
        tools = adsk.core.ObjectCollection.create()
        tools.add(tool.body.createForAssemblyContext(tool.occ))
        comb = design.rootComponent.features.combineFeatures
        inp = comb.createInput(shell.body.createForAssemblyContext(shell.occ), tools)
        inp.operation, inp.isKeepToolBodies = op, True
        comb.add(inp).name = f'{shell.comp.name}: {tool.comp.name}'


def make_classic(design, kit):
    b = Part(design, 'Body A Classic')
    b.cyl('Shell', '0 mm', '0 mm', 'a_d', '-base_z', 'base_z + rim_z', NEW)
    for name, z in (('Lower', '-led_z - 13 mm'), ('Upper', '-led_z + 13 mm')):
        b.revolve(name + ' bumper', [('a_d / 2 - 1 mm', f'{z} - 7 mm'), ('a_d / 2', f'{z} - 7 mm'),
                                     ('a_d / 2 + a_bump', f'{z} - 1.4 mm'), ('a_d / 2 + a_bump', f'{z} + 1.4 mm'),
                                     ('a_d / 2', f'{z} + 7 mm'), ('a_d / 2 - 1 mm', f'{z} + 7 mm')], JOIN)
    b.cyl('Hollow', '0 mm', '0 mm', 'bore_d', '-floor_z', 'floor_z', CUT)
    b.led_ring('a_d')
    b.bottom_led()
    fit_mount(design, b, kit)
    return b


def make_barrel(design, kit):
    b = Part(design, 'Body B Barrel')
    b.revolve('Shell', [('0 mm', '-base_z'), ('b_r - 14 mm', '-base_z'), ('b_r', '-base_z + 20 mm'), ('b_r', '-led_z + 12 mm'),
                        ('b_r - 8.5 mm', '-6 mm'), ('b_r - 8.5 mm', 'rim_z - 4 mm'), ('b_r - 5 mm', 'rim_z'), ('0 mm', 'rim_z')], NEW)
    i = 'b_r - b_wall'
    b.revolve('Hollow', [('0 mm', '-floor_z'), (f'{i} - 7 mm', '-floor_z'), (i, '-base_z + 20 mm'), (i, '-led_z + 12 mm'),
                         ('bore_d / 2', '-boss_h - 8 mm'), ('bore_d / 2', '0 mm'), ('0 mm', '0 mm')], CUT)
    b.led_ring('b_r + 5 mm')
    b.bottom_led()
    fit_mount(design, b, kit)
    return b


def make_orb(design, kit):
    b = Part(design, 'Body C Orb')
    b.ball('Ball', 'c_r', '-c_z')
    b.cyl('Collar', '0 mm', '0 mm', '2 * c_neck', '-c_z', 'c_z + rim_z', JOIN)
    b.cyl('Flat foot', '0 mm', '0 mm', '2 * c_r', '-base_z - 20 mm', '20 mm', CUT)
    b.soften('Collar blend', 'c_neck', '6 mm', '5 mm')
    b.soften('Rim', 'c_neck', 'rim_z', '2 mm')
    b.revolve('Hollow', [('0 mm', '-floor_z'), ('26 mm', '-floor_z'), ('c_in', '-led_z - 5 mm'), ('c_in', '-boss_h - 8 mm - (c_in - bore_d / 2)'),
                         ('bore_d / 2', '-boss_h - 8 mm'), ('bore_d / 2', '0 mm'), ('0 mm', '0 mm')], CUT)
    b.led_ring('c_r + 5 mm')
    for (count, start, tilt), name, depth in zip(ORB_RINGS, ('Upper LEDs', 'Lower LEDs'), (30, 43)):
        b.aimed_ring(name, count, start, tilt, -b.num('c_z'), depth)
    b.bottom_led()
    fit_mount(design, b, kit)
    return b


class Bought(gc.Electronics):
    def __init__(self, parent_occ_comp, name=None):
        self.tmp = F.TemporaryBRepManager.get()
        self.root = parent_occ_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        self.root.component.name = name or 'Electronics'


def place_electronics(module, num_cm):
    num = lambda e: num_cm(e) * 10  # mm
    m = Bought(module)
    X, Y, Z, NX = (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)
    face, low = num('spine_t / 2'), -num('core_h') + 2.5
    m.place('XIAO ESP32C3', 'seeed-studio-xiao-esp32-c3.step',
            (Z, Y, (-8.7, 0, -6.1), (num('usb_x'), face + 1, -0.5 - num('xiao_l'))))
    m.place('LiPo battery', 'battery.step', (Z, X, (0, 14.5, 4.75), (0, -face - 0.1, low)))
    m.place('Motion sensor', 'motion_sensor.step', (X, Z, (12.7, 0, 0), (0, -face - 1, low + 36.5)))
    y = face + 2.0
    pcb = m.place('Perfboard', 'perfboard.step', (Z, X, (-26.7, 0, 0), (0, y, low)))
    while not pcb.bRepBodies.count:  # the file nests its only solid
        pcb = pcb.occurrences.item(0).component
    bb = pcb.bRepBodies.item(0).boundingBox  # its own axes, which the nesting may turn
    lo, hi = [v * 10 for v in bb.minPoint.asArray()], [v * 10 for v in bb.maxPoint.asArray()]
    size, mid = [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)]
    k = size.index(max(size))
    cut = [s + 2 for s in size]
    cut[k], mid[k] = size[k] - 36 + 1, hi[k] + 0.5 - (size[k] - 36) / 2
    m.trim(pcb, m.box(mid[0], mid[1], mid[2] - cut[2] / 2, *cut))  # cut to 36 mm long
    top = max(b.boundingBox.maxPoint.z for o in m.root.childOccurrences if o.component.name == 'Perfboard' for b in solids(o)) * 10
    assert abs(top - low - 36) < 0.1, f'perfboard ends at {top:.1f}, not {low + 36:.1f}'
    y += 1.6
    q1 = m.place('Q1 MOSFET', 'mosfet_to220.step', (NX, Z, (2.54, 0, 0), (-9, y, low + 4.3)))
    m.trim(q1, m.box(2.5, 0, -10, 20, 10, 7))  # snip the leads
    m.place('C1 capacitor', 'capacitor.step', (NX, Z, (2.5, 0, 0), (8, y, low + 10.5)))
    m.place('Resistor', 'resistor.step', *(
        (NX, Z, (5.08, 0, 0), (px, y, low + h)) for px, h in ((7, 18.6), (7, 21.3), (7, 24.0), (-7, 25.8))))
    edge = num('spine_w / 2') + 0.5
    m.place('RGB stick', 'rgb_stick.step', (Z, (0, -1, 0), (0, 5.1, 0), (edge, 0, -75.2)), (Z, Y, (0, 5.1, 0), (-edge, 0, -75.2)))
    m.place('Amplifier', 'amplifier.step', (X, Z, (8.9, 0, 0), (0, -face - 6.6, -30)))
    sp = m.place('Speaker', 'speaker.step', (NX, Z, (0, -14.8, 6.3), (0, -face - 5.5, -64)))
    for c in [sp] + [o.component for o in sp.allOccurrences]:
        for bad in [b for b in c.bRepBodies if not b.isSolid]:  # one terminal is a broken surface in the file
            c.features.removeFeatures.add(bad)
    a = math.radians(160)
    m.place('Delay knob', 'potentiometer.step',
            ((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, gc.POT_SEAT), (0, num('pot_y'), 0)))
    m.place('Arm button', 'arm_button.step', (X, Y, (0, 0, 13), (num('btn_x'), num('btn_y'), num('plate_t'))))
    sw = m.place('Power switch', 'power_switch.step', ((0, -1, 0), X, (0, 0, 0), (num('sw_x'), num('sw_y'), 0)))
    sw.features.removeFeatures.add(sw.bRepBodies.itemByName('Body3'))  # spare nut
    spots = []
    for s in (-1, 1):
        x, yy = s * num('rgb_x'), num('rgb_y')
        r = math.hypot(x, yy)
        spots.append(((-yy / r, x / r, 0), (x / r, yy / r, 0), (0, 0, 0), (x, yy, 0)))
    m.place('RGB light', 'rgb_light.step', *spots)
    return m


def place_leds(design, name, num_cm, inner_r, rings=()):
    """The IR LEDs that belong to a body. Legs are cut to stubs: bend yours along the wall."""
    num = lambda e: num_cm(e) * 10
    m = Bought(design.rootComponent, name)
    Z, flange, spots = (0, 0, 1), (1.27, 0, 4.0), []
    for i in range(LEDS):
        a = math.radians(22.5 + i * 360 / LEDS)
        c, s, rad = math.cos(a), math.sin(a), num(inner_r) - 0.2
        spots.append(((-s, c, 0), Z, flange, (rad * c, rad * s, -num('led_z'))))
    spots.append(((1, 0, 0), (0, -1, 0), flange, (0, 0, -num('floor_z'))))
    a = math.radians(PORT_ANGLE)
    spots.append(((1, 0, 0), (0, 1, 0), flange, (num('port_r') * math.cos(a), num('port_r') * math.sin(a), -3.05)))
    for count, start, tilt in rings:
        for i in range(count):
            a, e = math.radians(start + i * 360 / count), math.radians(tilt)
            side = V3(-math.sin(a), math.cos(a), 0)
            aim = V3(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
            d = ORB_SEAT + ORB_PROUD
            spots.append((side.asArray(), aim.crossProduct(side).asArray(), flange,
                          (aim.x * d, aim.y * d, aim.z * d - num('c_z'))))
    led = m.place(name + ' LED', 'ir_led.step', *spots)
    m.trim(led, m.box(1.27, 0, -30, 12, 12, 31))
    return m


def solids(occ):
    out = list(occ.bRepBodies)
    for c in occ.childOccurrences:
        out += solids(c)
    return out


def check_overlaps(design, occs, label):
    items, owner, copies = adsk.core.ObjectCollection.create(), {}, {}

    def claim(o, name):
        owner[o.component.id] = name
        for c in o.childOccurrences:
            claim(c, name)

    for o in occs:
        assert solids(o), f'{o.component.name} is empty'
        items.add(o)
        claim(o, o.component.name)
        copies[o.component.name] = copies.get(o.component.name, 0) + 1
    hits, n = design.analyzeInterference(design.createInterferenceInput(items)), 0
    for h in (hits.item(i) for i in range(hits.count)):
        a, b = (owner[e.parentComponent.id] for e in (h.entityOne, h.entityTwo))
        mm3 = h.interferenceBody.volume * 1000
        if (a == b and copies[a] == 1) or ('Perfboard' in (a, b) and mm3 < 5):
            continue
        n += 1
        q = h.interferenceBody.boundingBox.minPoint
        print(f'OVERLAP {a} with {b}: {mm3:.2f} mm3 near ({q.x * 10:.0f}, {q.y * 10:.0f}, {q.z * 10:.0f})')
    print(f'{label}: {items.count} parts, overlaps: {n}')
    return n


def check_swap(module_occ, num):
    """The module must stay in its envelope and slide past every boss."""
    tmp, bad = F.TemporaryBRepManager.get(), 0
    cyl = lambda x, y, r, z0, z1: tmp.createCylinderOrCone(P(x, y, z0), r, P(x, y, z1), r)
    env = cyl(0, 0, num('bore_d / 2'), -num('top_depth'), 0)
    tmp.booleanOperation(env, cyl(0, 0, num('low_d / 2'), -num('floor_z') + 0.2, 0), F.BooleanTypes.UnionBooleanType)
    tmp.booleanOperation(env, cyl(0, 0, num('plate_d / 2') + 0.001, 0, 6), F.BooleanTypes.UnionBooleanType)
    posts = [(a, 'screw_r', 'boss_d') for a in SCREW_ANGLES] + [(PORT_ANGLE, 'port_r', 'port_boss_d')]
    posts = [cyl(num(r) * math.cos(math.radians(a)), num(r) * math.sin(math.radians(a)), num(d) / 2 + 0.02, -num('floor_z'), -0.001)
             for a, r, d in posts]
    for b in solids(module_occ):
        name = b.assemblyContext.fullPathName.split('+')[-1] if b.assemblyContext else b.name
        t = tmp.copy(b)
        tmp.booleanOperation(t, env, F.BooleanTypes.DifferenceBooleanType)
        if t.faces.count and t.volume * 1000 > 0.05:
            bad += 1
            q, r = t.boundingBox.minPoint, t.boundingBox.maxPoint
            print(f'OUTSIDE ENVELOPE {name}: {t.volume * 1000:.1f} mm3 ({q.x*10:.1f},{q.y*10:.1f},{q.z*10:.1f})..({r.x*10:.1f},{r.y*10:.1f},{r.z*10:.1f})')
        for i, post in enumerate(posts):
            t = tmp.copy(b)
            if not t.boundingBox.intersects(post.boundingBox):
                continue
            tmp.booleanOperation(t, post, F.BooleanTypes.IntersectionBooleanType)
            if t.faces.count and t.volume * 1000 > 0.01:
                bad += 1
                print(f'BLOCKS SWAP {name} hits boss {i + 1}: {t.volume * 1000:.2f} mm3')
    print(f'envelope and slide-in problems: {bad}')
    return bad


def build(export_dir):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = F.Design.cast(app.activeProduct)
    design.designType = F.DesignTypes.ParametricDesignType
    for name, value, comment in PARAMS + DERIVED:
        design.userParameters.add(name, val(value), 'mm', comment)
    root = design.rootComponent
    mod = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    mod.component.name = 'Electronics module'
    core = make_core(design, mod.component)
    kit = make_kit(design)
    bodies = [make_classic(design, kit), make_barrel(design, kit), make_orb(design, kit)]
    for p in [core, *kit, *bodies]:
        assert p.comp.bRepBodies.count == 1, f'{p.comp.name} has {p.comp.bRepBodies.count} bodies'
        p.body = p.comp.bRepBodies.item(0)
        bb = p.body.boundingBox
        print(p.comp.name + ':', ' x '.join(f'{(getattr(bb.maxPoint, k) - getattr(bb.minPoint, k)) * 10:.1f}' for k in 'xyz'),
              f'mm, {p.body.volume:.1f} cm3')
    tl = design.timeline
    bad = [tl.item(i).name for i in range(tl.count) if tl.item(i).healthState != F.FeatureHealthStates.HealthyFeatureHealthState]
    assert not bad, f'unhealthy features: {bad}'

    place_electronics(mod.component, core.num)
    leds = [place_leds(design, 'Body A', core.num, 'bore_d / 2'), place_leds(design, 'Body B', core.num, 'b_r - b_wall'),
            place_leds(design, 'Body C', core.num, 'c_in', ORB_RINGS)]
    mod = [o for o in root.occurrences if o.component.name == 'Electronics module'][0]
    inside = [c for o in mod.childOccurrences for c in (o.childOccurrences if o.component.name == 'Electronics' else [o])]
    problems = check_swap(mod, core.num)
    for b, l in zip(bodies, leds):
        problems += check_overlaps(design, inside + [b.occ] + list(l.root.childOccurrences), b.comp.name)
    for p in kit:
        p.occ.isLightBulbOn = False
    for b, l in zip(bodies[:-1], leds):  # show the last one
        b.occ.isLightBulbOn = l.root.isLightBulbOn = False
    assert problems == 0, 'see the list above'

    if export_dir:
        em, path = design.exportManager, lambda n: os.path.join(export_dir, n)
        assert em.execute(em.createFusionArchiveExportOptions(path('modular_grenade.f3d')))
        for p, n in ((kit[0], 'mount_cut'), (kit[1], 'mount_join')):
            assert em.execute(em.createSTEPExportOptions(path(n + '.step'), p.comp))
        assert em.execute(em.createSTEPExportOptions(path('electronics_module.step'), mod.component))
        for p, n in ((core, 'core'), (bodies[0], 'body_a_classic'), (bodies[1], 'body_b_barrel'), (bodies[2], 'body_c_orb')):
            shown, p.occ.isLightBulbOn = p.occ.isLightBulbOn, True  # Fusion writes no STL for a hidden body
            f = path(n + '.stl')
            if os.path.exists(f):
                os.remove(f)
            o = em.createSTLExportOptions(p.comp, f)
            o.meshRefinement, o.sendToPrintUtility = F.MeshRefinementSettings.MeshRefinementHigh, False
            assert em.execute(o) and os.path.exists(f), f'{n}.stl was not written'
            p.occ.isLightBulbOn = shown
        print('exported to', export_dir)


def run(_context: str):
    build(HERE)
