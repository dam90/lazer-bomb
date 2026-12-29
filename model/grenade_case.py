"""Laser tag grenade case for Autodesk Fusion.

Run it from Utilities > Scripts and Add-Ins. It opens a new design, so nothing
you have open is changed. Every size below becomes a user parameter: edit them
later in Modify > Change Parameters and the model follows.

Files are exported next to this script. Measure your own parts before printing.
"""
import math
import os

import adsk.core
import adsk.fusion

PARAMS = [
    # name, value, comment
    ('body_d', '64 mm', 'Outside diameter of the body'),
    ('wall', '4 mm', 'Body wall'),
    ('ledge', '1.5 mm', 'Step the lid rests on'),
    ('floor_t', '9 mm', 'Floor, including the bottom LED pocket'),
    ('inner_h', '82 mm', 'Space between the floor and the lid'),
    ('crown_h', '18 mm', 'Rim above the lid that guards the controls'),
    ('lid_t', '3 mm', 'Lid plate'),
    ('lip_h', '8 mm', 'Lid skirt height'),
    ('lip_t', '2.5 mm', 'Lid skirt thickness'),
    ('fit', '0.25 mm', 'Clearance per side between printed parts'),
    ('led_d', '5.2 mm', 'IR LED hole, for 5 mm LEDs'),
    ('led_count', '8', 'IR LEDs around the middle'),
    ('led_z', '45 mm', 'Height of the LED ring'),
    ('led_pocket_d', '16 mm', 'Recess that protects the bottom LED'),
    ('led_seat', '3 mm', 'Material the bottom LED sits in'),
    ('rib_out', '6 mm', 'How far the bumpers stick out'),
    ('rib_h', '14 mm', 'Bumper height at its base'),
    ('rib_offset', '13 mm', 'Bumper distance from the LED ring'),
    ('screw_d', '3.3 mm', 'M3 clearance hole in the body'),
    ('pilot_d', '2.6 mm', 'M3 pilot hole in the lid posts'),
    ('post_d', '7 mm', 'Lid screw posts'),
    ('post_r', '25 mm', 'Lid screw post distance from the centre'),
    ('top_led_x', '1.5 mm', 'Top LED position, clear of the knob terminals'),
    ('top_led_y', '4 mm', 'Top LED position'),
    ('pot_d', '7.2 mm', 'Delay knob bushing'),
    ('pot_y', '-17 mm', 'Delay knob position'),
    ('btn_d', '16.2 mm', 'Arm button'),
    ('btn_x', '13 mm', 'Arm button position'),
    ('btn_y', '11 mm', 'Arm button position'),
    ('sw_d', '6.4 mm', 'Power switch bushing'),
    ('sw_x', '-6 mm', 'Power switch position'),
    ('sw_y', '17 mm', 'Power switch position'),
    ('usb_x', '-12 mm', 'USB-C position'),
    ('usb_y', '5 mm', 'USB-C position'),
    ('usb_w', '13 mm', 'USB-C plug opening width'),
    ('usb_h', '8 mm', 'USB-C plug opening height'),
    ('rgb_d', '8 mm', 'Status light window'),
    ('rgb_x', '17.5 mm', 'Status light position, mirrored'),
    ('rgb_y', '-9 mm', 'Status light position'),
    ('rgb_skin', '0.6 mm', 'Thin layer the status light shines through'),
    ('sled_t', '3 mm', 'Electronics sled thickness'),
    ('sled_w', '53 mm', 'Sled width'),
    ('sled_h', '50 mm', 'Sled height'),
    ('rail_h', '40 mm', 'Height of the sled rails'),
    ('tab_w', '17 mm', 'Width of the XIAO tab'),
    ('xiao_l', '22.5 mm', 'XIAO length including the USB connector'),
    ('tie_w', '2.5 mm', 'Zip-tie slot width'),
    ('tie_h', '5 mm', 'Zip-tie slot height'),
    ('tie_x', '18.5 mm', 'Zip-tie slot position'),
    ('notch_w', '14 mm', 'Sled notch that clears the bottom LED'),
    ('notch_h', '8 mm', 'Sled notch height'),
]
DERIVED = [
    ('bore_d', 'body_d - 2 * wall', 'Main bore'),
    ('top_d', 'bore_d + 2 * ledge', 'Bore at the lid'),
    ('lid_z', 'floor_t + inner_h', 'Underside of the lid'),
    ('body_h', 'lid_z + lid_t + crown_h', 'Overall height'),
]
SCREW_ANGLES = (85, 180, 310)
PARTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts')
POT_SEAT = 2.0  # mm, potentiometer face that rests against the lid

F = adsk.fusion
JOIN, CUT, NEW = (F.FeatureOperations.JoinFeatureOperation, F.FeatureOperations.CutFeatureOperation,
                  F.FeatureOperations.NewBodyFeatureOperation)
P = adsk.core.Point3D.create


def val(expr):
    return adsk.core.ValueInput.createByString(str(expr))


class Part:
    """A component with one body, built from fully dimensioned sketches."""

    def __init__(self, design, name):
        self.units = design.unitsManager
        occ = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        self.comp = occ.component
        self.comp.name = name
        self.body = None

    def num(self, expr):
        return self.units.evaluateExpression(expr, 'mm')

    def _place(self, sk, pt, x, y):
        """Ties a sketch point to the origin at (x, y), both expressions."""
        o, dims, geo = sk.originPoint, sk.sketchDimensions, sk.geometricConstraints
        g = pt.geometry
        if abs(self.num(x)) < 1e-6:
            geo.addVerticalPoints(o, pt)
        else:
            d = dims.addDistanceDimension(o, pt, F.DimensionOrientations.HorizontalDimensionOrientation, P(g.x / 2, g.y - 1, 0))
            d.parameter.expression = f'abs({x})'
        if abs(self.num(y)) < 1e-6:
            geo.addHorizontalPoints(o, pt)
        else:
            d = dims.addDistanceDimension(o, pt, F.DimensionOrientations.VerticalDimensionOrientation, P(g.x - 1, g.y / 2, 0))
            d.parameter.expression = f'abs({y})'

    def _circle(self, sk, x, y, d):
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(P(self.num(x), self.num(y), 0), self.num(d) / 2)
        self._place(sk, c.centerSketchPoint, x, y)
        dim = sk.sketchDimensions.addDiameterDimension(c, P(self.num(x) + 1, self.num(y) + 1, 0))
        dim.parameter.expression = str(d)

    def _rect(self, sk, x, y, w, h):
        x0, y0, wn, hn = self.num(x) - self.num(w) / 2, self.num(y) - self.num(h) / 2, self.num(w), self.num(h)
        L = sk.sketchCurves.sketchLines
        a = L.addByTwoPoints(P(x0, y0, 0), P(x0 + wn, y0, 0))
        b = L.addByTwoPoints(a.endSketchPoint, P(x0 + wn, y0 + hn, 0))
        c = L.addByTwoPoints(b.endSketchPoint, P(x0, y0 + hn, 0))
        d = L.addByTwoPoints(c.endSketchPoint, a.startSketchPoint)
        geo = sk.geometricConstraints
        geo.addHorizontal(a); geo.addVertical(b); geo.addHorizontal(c); geo.addVertical(d)
        H, V = F.DimensionOrientations.HorizontalDimensionOrientation, F.DimensionOrientations.VerticalDimensionOrientation
        sk.sketchDimensions.addDistanceDimension(a.startSketchPoint, a.endSketchPoint, H, P(x0, y0 - 1, 0)).parameter.expression = str(w)
        sk.sketchDimensions.addDistanceDimension(b.startSketchPoint, b.endSketchPoint, V, P(x0 + wn + 1, y0, 0)).parameter.expression = str(h)
        self._place(sk, a.startSketchPoint, f'(({x}) - ({w}) / 2)', f'(({y}) - ({h}) / 2)')

    def extrude(self, name, shape, args, z, height, op):
        """Extrudes a circle or rect from height z. Expressions throughout."""
        sk = self.comp.sketches.add(self.comp.xYConstructionPlane)
        sk.name = name
        getattr(self, '_' + shape)(sk, *args)
        assert sk.isFullyConstrained, name
        ext = self.comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), op)
        inp.startExtent = F.OffsetStartDefinition.create(val(z))
        inp.setOneSideExtent(F.DistanceExtentDefinition.create(val(height)), F.ExtentDirections.PositiveExtentDirection)
        if self.body:
            inp.participantBodies = [self.body]
        f = ext.add(inp)
        f.name = name
        if not self.body:
            self.body = f.bodies.item(0)
            self.body.name = self.comp.name
        sk.isVisible = False
        return f

    def cyl(self, name, x, y, d, z, h, op):
        return self.extrude(name, 'circle', (x, y, d), z, h, op)

    def block(self, name, x, y, w, d, z, h, op):
        return self.extrude(name, 'rect', (x, y, w, d), z, h, op)

    def radial_hole(self, name, angle, z, d):
        """Cuts a hole outward from the centre axis, at an angle in degrees."""
        planes = self.comp.constructionPlanes
        pi = planes.createInput()
        pi.setByAngle(self.comp.zConstructionAxis, val(f'{angle + 90} deg'), self.comp.xZConstructionPlane)
        plane = planes.add(pi)
        plane.name = name + ' plane'
        plane.isLightBulbOn = False
        sk = self.comp.sketches.add(plane)
        sk.name = name
        c = sk.modelToSketchSpace(P(0, 0, self.num(z)))
        sx = f'{1 if c.x > 0 else -1} * ({z})' if abs(c.x) > 1e-6 else '0 mm'
        sy = f'{1 if c.y > 0 else -1} * ({z})' if abs(c.y) > 1e-6 else '0 mm'
        self._circle(sk, sx, sy, d)
        assert sk.isFullyConstrained, name
        ext = self.comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), CUT)
        n = plane.geometry.normal
        a = math.radians(angle)
        out = n.x * math.cos(a) + n.y * math.sin(a)
        assert abs(out) > 0.999, f'{name}: plane is not square to the hole ({out:.3f})'
        side = F.ExtentDirections.PositiveExtentDirection if out > 0 else F.ExtentDirections.NegativeExtentDirection
        # A fixed length, because through-all cuts ignored the direction in testing.
        inp.setOneSideExtent(F.DistanceExtentDefinition.create(val('body_d')), side)
        inp.participantBodies = [self.body]
        f = ext.add(inp)
        f.name = name
        sk.isVisible = False
        return f


def make_body(design):
    b = Part(design, 'Body')
    b.cyl('Shell', '0 mm', '0 mm', 'body_d', '0 mm', 'body_h', NEW)
    for name, sign in (('Lower bumper', '-'), ('Upper bumper', '+')):
        f = b.cyl(name, '0 mm', '0 mm', 'body_d + 2 * rib_out', f'led_z {sign} rib_offset - rib_h / 2', 'rib_h', JOIN)
        edges = adsk.core.ObjectCollection.create()
        r = b.num('body_d / 2 + rib_out')
        for e in b.body.edges:
            g = e.geometry
            z0 = b.num(f'led_z {sign} rib_offset')
            if isinstance(g, adsk.core.Circle3D) and abs(g.radius - r) < 1e-4 and abs(g.center.z - z0) < b.num('rib_h'):
                edges.add(e)
        assert edges.count == 2, f'{name}: {edges.count} edges'
        ch = b.comp.features.chamferFeatures
        ci = ch.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, val('rib_out - 0.4 mm'), False)
        ch.add(ci).name = name + ' slope'
    b.cyl('Main bore', '0 mm', '0 mm', 'bore_d', 'floor_t', 'body_h', CUT)
    b.cyl('Lid seat', '0 mm', '0 mm', 'top_d', 'lid_z - lip_h', 'body_h', CUT)
    b.cyl('Bottom LED pocket', '0 mm', '0 mm', 'led_pocket_d', '0 mm', 'floor_t - led_seat', CUT)
    b.cyl('Bottom LED hole', '0 mm', '0 mm', 'led_d', '0 mm', 'floor_t + 1 mm', CUT)
    for name, s in (('Left rail', '-'), ('Right rail', '')):
        b.block(name, f'{s}(bore_d / 2 - 1.5 mm)', '0 mm', '5 mm', 'sled_t + 5.4 mm', 'floor_t', 'rail_h', JOIN)
    b.block('Sled slot', '0 mm', '0 mm', 'sled_w + 0.6 mm', 'sled_t + 0.4 mm', 'floor_t', 'rail_h', CUT)
    hole = b.radial_hole('LED ring', 22.5, 'led_z', 'led_d')
    items = adsk.core.ObjectCollection.create()
    items.add(hole)
    pats = b.comp.features.circularPatternFeatures
    pi = pats.createInput(items, b.comp.zConstructionAxis)
    pi.quantity = val('led_count')
    pi.totalAngle = val('360 deg')
    pats.add(pi).name = 'LED ring pattern'
    for i, a in enumerate(SCREW_ANGLES, 1):
        b.radial_hole(f'Lid screw {i}', a, 'lid_z - lip_h / 2', 'screw_d')
    return b


def make_lid(design):
    b = Part(design, 'Lid')
    b.cyl('Plate', '0 mm', '0 mm', 'top_d - 2 * fit', 'lid_z', 'lid_t', NEW)
    b.cyl('Skirt', '0 mm', '0 mm', 'top_d - 2 * fit', 'lid_z - lip_h', 'lip_h', JOIN)
    b.cyl('Skirt bore', '0 mm', '0 mm', 'top_d - 2 * fit - 2 * lip_t', 'lid_z - lip_h', 'lip_h', CUT)
    for i, a in enumerate(SCREW_ANGLES, 1):
        x, y = f'post_r * cos({a} deg)', f'post_r * sin({a} deg)'
        b.cyl(f'Post {i}', x, y if a != 180 else '0 mm', 'post_d', 'lid_z - lip_h', 'lip_h', JOIN)
    for i, a in enumerate(SCREW_ANGLES, 1):
        b.radial_hole(f'Pilot {i}', a, 'lid_z - lip_h / 2', 'pilot_d')
    through = ('lid_z - 0.1 mm', 'lid_t + 0.2 mm', CUT)
    b.cyl('Top LED', 'top_led_x', 'top_led_y', 'led_d', *through)
    b.cyl('Delay knob', '0 mm', 'pot_y', 'pot_d', *through)
    b.cyl('Arm button', 'btn_x', 'btn_y', 'btn_d', *through)
    b.cyl('Power switch', 'sw_x', 'sw_y', 'sw_d', *through)
    b.block('USB-C', 'usb_x', 'usb_y', 'usb_w', 'usb_h', *through)
    for name, s in (('Left light', '-'), ('Right light', '')):
        b.cyl(name, f'{s}rgb_x', 'rgb_y', 'rgb_d', 'lid_z', 'lid_t - rgb_skin', CUT)
    return b


def make_sled(design):
    b = Part(design, 'Sled')
    b.block('Plate', '0 mm', '0 mm', 'sled_w', 'sled_t', 'floor_t + 0.3 mm', 'sled_h', NEW)
    b.block('XIAO tab', 'usb_x', '0 mm', 'tab_w', 'sled_t', 'floor_t + sled_h', 'inner_h - sled_h - 0.5 mm', JOIN)
    b.block('XIAO stop', 'usb_x', 'sled_t / 2 + 2 mm', 'tab_w', '4 mm', 'lid_z - 0.5 mm - xiao_l - 3 mm', '3 mm', JOIN)
    b.block('LED notch', '0 mm', '0 mm', 'notch_w', 'sled_t + 1 mm', 'floor_t', 'notch_h', CUT)
    # Slots run front to back, so they are sketched on XZ, where sketch y is -z.
    for n, (sx, z) in enumerate((s, z) for z in ('floor_t + 10 mm', 'floor_t + 28 mm', 'floor_t + 44 mm') for s in ('-', '')):
        sk = b.comp.sketches.add(b.comp.xZConstructionPlane)
        sk.name = f'Tie slot {n + 1}'
        b._rect(sk, f'{sx}tie_x', f'-({z})', 'tie_w', 'tie_h')
        assert sk.isFullyConstrained, sk.name
        ext = b.comp.features.extrudeFeatures
        inp = ext.createInput(sk.profiles.item(0), CUT)
        inp.setSymmetricExtent(val('sled_t + 2 mm'), True)
        inp.participantBodies = [b.body]
        ext.add(inp).name = sk.name
        sk.isVisible = False
    return b


class Electronics:
    """The bought parts, to show the layout and check that everything fits.

    Real CAD files come from the parts folder (see parts/SOURCES.md). They are
    placed from the parameters when the script runs, so unlike the printed parts
    they do not move if you edit parameters later. All lengths here are in mm.
    """

    def __init__(self, design):
        self.root = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        self.root.component.name = 'Electronics'
        self.tmp = F.TemporaryBRepManager.get()

    def box(self, x, y, z, w, d, h):
        """Centred on x and y, sitting on z."""
        V = adsk.core.Vector3D.create
        return self.tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
            P(x / 10, y / 10, (z + h / 2) / 10), V(1, 0, 0), V(0, 1, 0), w / 10, d / 10, h / 10))

    def place(self, name, filename, *spots):
        """Imports a STEP file once and puts a copy at each spot.

        A spot is (x axis, y axis, local point, where that point goes). The
        axes say which way the part's own x and y point in the grenade.
        """
        im = adsk.core.Application.get().importManager
        path = os.path.join(PARTS_DIR, filename)
        assert os.path.exists(path), f'missing {path}'
        opts = im.createSTEPImportOptions(path)
        opts.isViewFit = False
        first = adsk.fusion.Occurrence.cast(im.importToTarget2(opts, self.root.component).item(0))
        comp = first.component
        comp.name = name
        for ax, ay, local, at in spots:
            V = adsk.core.Vector3D.create
            ex, ey = V(*ax), V(*ay)
            ez = ex.crossProduct(ey)
            o = [at[k] - (ex.asArray()[k] * local[0] + ey.asArray()[k] * local[1] + ez.asArray()[k] * local[2]) for k in range(3)]
            mat = adsk.core.Matrix3D.create()
            mat.setWithCoordinateSystem(P(*(v / 10 for v in o)), ex, ey, ez)
            self.root.component.occurrences.addExistingComponent(comp, mat)
        first.deleteMe()
        return comp

    def trim(self, comp, box):
        """Cuts away part of an imported model, such as leads that get snipped."""
        base = comp.features.baseFeatures.add()
        base.startEdit()
        comp.bRepBodies.add(box, base)
        base.finishEdit()
        tools = adsk.core.ObjectCollection.create()
        tools.add(base.bodies.item(0))
        target = [b for b in comp.bRepBodies if b != base.bodies.item(0)][0]
        ci = comp.features.combineFeatures.createInput(target, tools)
        ci.operation = CUT
        comp.features.combineFeatures.add(ci)


def make_electronics(design, num_cm):
    num = lambda e: num_cm(e) * 10  # mm
    m = Electronics(design)
    X, Z, NX = (1, 0, 0), (0, 0, 1), (-1, 0, 0)
    lid, top, face = num('lid_z'), num('lid_z + lid_t'), num('sled_t / 2')
    floor, tape = num('floor_t'), 1.0

    # XIAO: on the sled tab, resting on the stop, USB up.
    m.place('XIAO ESP32C3', 'seeed-studio-xiao-esp32-c3.step',
            (Z, (0, 1, 0), (-8.7, 0, -6.1), (num('usb_x'), face + tape, num('lid_z - 0.5 mm - xiao_l'))))

    # Battery and motion sensor behind the sled.
    m.place('LiPo battery', 'battery.step', (Z, X, (0, 14.5, 4.75), (0, -face - 0.1, floor + 1)))
    m.place('Motion sensor', 'motion_sensor.step', (X, Z, (12.7, 0, 0), (0, -face - tape, floor + 38)))

    # Driver board in front, 2 mm off the sled so the solder joints clear it.
    y = face + 2.0
    m.place('Perfboard', 'perfboard.step', (Z, X, (-26.7, 0, 0), (0, y, floor + 1)))
    y += 1.6
    q1 = m.place('Q1 MOSFET', 'mosfet_to220.step', (NX, Z, (2.54, 0, 0), (-9, y, floor + 10)))
    m.trim(q1, m.box(2.5, 0, -10, 20, 10, 7))  # snip the leads 3 mm below the board
    m.place('C1 capacitor', 'capacitor.step', (NX, Z, (2.5, 0, 0), (8, y, floor + 17)))
    m.place('Resistor', 'resistor.step', *(
        (NX, Z, (5.08, 0, 0), (-7 if i % 2 else 7, y, floor + 31.3 + 2.7 * (i // 2))) for i in range(14)))

    # IR LEDs: flange against the inside wall, dome outside.
    spots, n = [], round(num_cm('led_count * 1 cm'))
    flange = (1.27, 0, 4.0)
    for i in range(n):
        a = math.radians(22.5 + i * 360 / n)
        c, s, rad = math.cos(a), math.sin(a), num('bore_d / 2') - 0.2  # flat flange, curved wall
        spots.append(((-s, c, 0), Z, flange, (rad * c, rad * s, num('led_z'))))
    spots.append((X, (0, -1, 0), flange, (0, 0, floor)))
    spots.append((X, (0, 1, 0), flange, (num('top_led_x'), num('top_led_y'), lid)))
    m.place('IR LED', 'ir_led.step', *spots)

    # Controls in the lid.
    a = math.radians(70 + 90)  # terminals point between the top LED and the button
    m.place('Delay knob', 'potentiometer.step',
            ((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, POT_SEAT), (0, num('pot_y'), lid)))
    m.place('Arm button', 'arm_button.step', (X, (0, 1, 0), (0, 0, 13), (num('btn_x'), num('btn_y'), top)))
    sw = m.place('Power switch', 'power_switch.step', ((0, -1, 0), X, (0, 0, 0), (num('sw_x'), num('sw_y'), lid)))
    # Spare nut, drawn where the lid goes. deleteMe() would delete the whole import.
    sw.features.removeFeatures.add(sw.bRepBodies.itemByName('Body3'))
    spots = []  # upside down, so the light faces up and the wires leave below
    for s in (-1, 1):
        x, y = s * num('rgb_x'), num('rgb_y')
        r = math.hypot(x, y)
        spots.append(((-y / r, x / r, 0), (x / r, y / r, 0), (0, 0, 0), (x, y, lid)))
    m.place('RGB light', 'rgb_light.step', *spots)


def check_overlaps(design):
    """Lists separate parts that occupy the same space."""
    items = adsk.core.ObjectCollection.create()
    owner, copies = {}, {}  # component id -> the bought or printed part it belongs to

    def claim(occ, name):
        owner[occ.component.id] = name
        for c in occ.childOccurrences:
            claim(c, name)

    def bodies(occ):
        return occ.bRepBodies.count + sum(bodies(c) for c in occ.childOccurrences)

    for o in design.rootComponent.occurrences:
        for c in (o.childOccurrences if o.component.name == 'Electronics' else [o]):
            assert bodies(c), f'{c.component.name} is empty'
            items.add(c)
            claim(c, c.component.name)
            copies[c.component.name] = copies.get(c.component.name, 0) + 1
    hits = design.analyzeInterference(design.createInterferenceInput(items))
    n = 0
    for i in range(hits.count):
        h = hits.item(i)
        names = [owner[e.parentComponent.id] for e in (h.entityOne, h.entityTwo)]
        if names[0] == names[1] and copies[names[0]] == 1:
            continue  # pieces inside one bought part, such as USB contacts
        mm3 = h.interferenceBody.volume * 1000
        if 'Perfboard' in names and mm3 < 5:
            continue  # leads through the board's holes, which are not drawn
        n += 1
        c = h.interferenceBody.boundingBox.minPoint
        print(f'OVERLAP {names[0]} with {names[1]}: {mm3:.2f} mm3 near ({c.x * 10:.0f}, {c.y * 10:.0f}, {c.z * 10:.0f})')
    print(f'checked {items.count} parts, overlaps: {n}')
    return n


def build(export_dir):
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = F.Design.cast(app.activeProduct)
    design.designType = F.DesignTypes.ParametricDesignType
    for name, value, comment in PARAMS + DERIVED:
        design.userParameters.add(name, val(value), '' if name == 'led_count' else 'mm', comment)

    parts = [make_body(design), make_lid(design), make_sled(design)]

    # Self-checks: healthy timeline, single solid bodies, nothing overlapping.
    tl = design.timeline
    bad = [tl.item(i).name for i in range(tl.count)
           if tl.item(i).healthState != F.FeatureHealthStates.HealthyFeatureHealthState]
    assert not bad, f'unhealthy features: {bad}'
    for p in parts:
        assert p.comp.bRepBodies.count == 1, f'{p.comp.name} has {p.comp.bRepBodies.count} bodies'
        bb = p.body.boundingBox
        size = ' x '.join(f'{(getattr(bb.maxPoint, k) - getattr(bb.minPoint, k)) * 10:.1f}' for k in 'xyz')
        print(f'{p.comp.name}: {size} mm, {p.body.volume:.1f} cm3')
    # Screw holes must point at the lid posts, not away from them.
    body, lid, _ = parts
    z = body.num('lid_z - lip_h / 2')
    solid = lambda part, r, a: part.body.pointContainment(
        P(part.num(r) * math.cos(math.radians(a)), part.num(r) * math.sin(math.radians(a)), z)
    ) == F.PointContainment.PointInsidePointContainment
    for a in SCREW_ANGLES:
        assert not solid(body, 'body_d / 2 - 1 mm', a), f'no screw hole in the body at {a} deg'
        assert solid(body, 'body_d / 2 - 1 mm', a + 180), f'stray hole in the body at {a + 180} deg'
        assert not solid(lid, 'post_r', a), f'no pilot hole in the lid post at {a} deg'
    make_electronics(design, body.num)
    assert check_overlaps(design) == 0, 'parts overlap, see the list above'

    if export_dir:
        em = design.exportManager
        path = lambda n: os.path.join(export_dir, n)
        assert em.execute(em.createFusionArchiveExportOptions(path('grenade_case.f3d')))
        assert em.execute(em.createSTEPExportOptions(path('grenade_case.step')))
        for p in parts:
            o = em.createSTLExportOptions(p.comp, path(p.comp.name.lower() + '.stl'))
            o.meshRefinement = F.MeshRefinementSettings.MeshRefinementHigh
            o.sendToPrintUtility = False
            assert em.execute(o)
        print('exported to', export_dir)
    return design, parts


def run(_context: str):
    build(os.path.dirname(PARTS_DIR))
