"""
LAST EXIT - modular asset pack builder (Blender 4.2+ / 5.x)

Run any of these ways:
  * Blender > Scripting tab > open this file > Run
  * blender --background --python blender/build_assets.py
  * pip install bpy && python blender/build_assets.py

Writes ../models/player_car.glb, police_car.glb and city_props.glb (binary glTF, Draco).
WARNING: it clears the current scene, so run it in an empty .blend file.

Authoring space is (x, f, z): x = car's left, f = forward, z = up. The glTF
exporter turns that into Three.js space (x, y-up, +Z forward).
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else bpy.path.abspath("//")
OUT = os.path.normpath(os.path.join(HERE, "..", "models"))
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def image(name, arr):
    """arr: H x W x 3, sRGB 0..1, row 0 = bottom. Packed into the file."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.update()
    img.pack()
    return img


def mat(name, color=(1, 1, 1), metal=0.0, rough=0.6, emit=None, strength=0.0,
        tex=None, emit_tex=None, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.06
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if tex:
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = tex
        nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    if emit_tex:
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = emit_tex
        nt.links.new(n.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = strength
    m.use_backface_culling = True
    return m


class Build:
    """Tiny mesh builder. Everything is baked into the vertices, so object
    transforms are always 'applied' (rotation 0, scale 1)."""

    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def v(self, p):
        return self.bm.verts.new((p[0], -p[1], p[2]))

    def poly(self, pts, m, uvs=None):
        """Counter-clockwise from outside in (x, f, z) space."""
        vs = [self.v(p) for p in pts]
        return self.face(vs, m, uvs)

    def face(self, vs, m, uvs=None):
        f = self.bm.faces.new(list(reversed(vs)))
        f.material_index = self.slot(m)
        if uvs:
            for loop, uv in zip(f.loops, reversed(uvs)):
                loop[self.uv].uv = uv
        return f

    def hull8(self, b, t, m, skip=()):
        """b, t: 4 bottom / 4 top points, counter-clockwise seen from above."""
        vb, vt = [self.v(p) for p in b], [self.v(p) for p in t]
        if "bottom" not in skip:
            self.face(vb[::-1], m)
        if "top" not in skip:
            self.face(vt, m)
        for i in range(4):
            j = (i + 1) % 4
            self.face([vb[i], vb[j], vt[j], vt[i]], m)

    def box(self, c, s, m, taper=1.0, skip=()):
        x, f, z = c
        a, b, h = s[0] / 2, s[1] / 2, s[2] / 2
        q = lambda k, zz: [(x - a * k, f - b * k, zz), (x + a * k, f - b * k, zz),
                           (x + a * k, f + b * k, zz), (x - a * k, f + b * k, zz)]
        self.hull8(q(1, z - h), q(taper, z + h), m, skip)

    def beam(self, p, q, w, h, m, up=(0, 0, 1)):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        s = d.cross(Vector(up))
        if s.length < 1e-4:
            s = d.cross(Vector((1, 0, 0)))
        s.normalize()
        u = s.cross(d).normalized()
        s, u = s * w / 2, u * h / 2
        ring = lambda o: [o - s - u, o + s - u, o + s + u, o - s + u]
        a, b = [self.v(r) for r in ring(p)], [self.v(r) for r in ring(q)]
        self.face(a, m); self.face(b[::-1], m)
        for i in range(4):
            j = (i + 1) % 4
            self.face([a[j], a[i], b[i], b[j]], m)

    def cyl(self, p, q, r0, r1, m, n=12, caps=True):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        s = d.cross(Vector((0, 0, 1)))
        if s.length < 1e-4:
            s = Vector((1, 0, 0))
        s.normalize()
        u = s.cross(d)
        A, B = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            o = s * math.cos(a) + u * math.sin(a)
            A.append(self.v(p + o * r0)); B.append(self.v(q + o * r1))
        for i in range(n):
            j = (i + 1) % n
            self.face([A[j], A[i], B[i], B[j]], m)
        if caps:
            self.face(A, m); self.face(B[::-1], m)

    def finish(self, parent=None, loc=(0, 0, 0), smooth=35, bevel=0, recalc=False):
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me); self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (loc[0], -loc[1], loc[2])
        if bevel:
            add_bevel(ob, bevel)
        shade(ob, smooth)
        if parent:
            ob.parent = parent
        return ob


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def add_bevel(ob, w, angle=38):
    activate(ob)
    md = ob.modifiers.new("Bevel", "BEVEL")
    md.width, md.segments, md.limit_method = w, 1, "ANGLE"
    md.angle_limit = math.radians(angle)
    bpy.ops.object.modifier_apply(modifier="Bevel")


def shade(ob, angle):
    me = ob.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(angle))
    me.update()


def empty(name):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    return e


def export(filename):
    for o in bpy.context.scene.objects:        # everything is already applied; make sure
        assert tuple(round(s, 5) for s in o.scale) == (1, 1, 1)
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=True,
        export_image_format="JPEG", export_jpeg_quality=88,
        export_animations=False, export_cameras=False, export_lights=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12)
    with open(path, "rb") as fh:
        if b"KHR_draco_mesh_compression" not in fh.read():
            print("NOTE: this Blender build has no Draco library; run compress_draco.mjs on the output")
    tris = 0
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            n = sum(len(p.vertices) - 2 for p in o.data.polygons)
            tris += n
    print(f"== {filename}: {tris} tris, {os.path.getsize(path)/1024:.0f} KB")


# -------------------------------------------------------------------- cars
WHEEL_R = 0.36


def loft(b, stations, pick):
    """stations: (f, half width, z bottom, z belt, z top). Returns top-surface sampler."""
    rings = []
    for f, w, zb, zs, zt in stations:
        half = [(w * .84, zb), (w * .97, zb + .10), (w, zb + (zs - zb) * .62),
                (w * .955, zs), (w * .80, zt - .015), (w * .32, zt + .012)]
        ring = [(x, f, z) for x, z in half] + [(-x, f, z) for x, z in reversed(half)]
        rings.append([b.v(p) for p in ring])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            b.face([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]],
                   pick(stations[i][0], stations[i + 1][0], j))
    b.face(rings[0], pick(None, None, 0)); b.face(rings[-1][::-1], pick(None, None, 0))

    def top(f, x):
        s = sorted(stations)
        for p, q in zip(s, s[1:]):
            if p[0] <= f <= q[0]:
                t = (f - p[0]) / (q[0] - p[0])
                w, zt = p[1] + (q[1] - p[1]) * t, p[4] + (q[4] - p[4]) * t
                a, c = w * .32, w * .80
                k = min(max((abs(x) - a) / (c - a), 0), 1)
                return zt + .012 - .027 * k
        return s[0][4]
    return top


def cut_arches(ob, axles, r, dark):
    """Boolean the wheel wells out of the shell, then darken the well faces."""
    ob.data.materials.append(dark)
    di = len(ob.data.materials) - 1
    for f in axles:
        for side in (1, -1):
            c = Build("cut")
            c.cyl((side * .60, f, WHEEL_R + .02), (side * 1.3, f, WHEEL_R + .02), r, r, dark, n=20)
            cut = c.finish(recalc=True)
            activate(ob)
            md = ob.modifiers.new("Arch", "BOOLEAN")
            md.operation, md.object, md.solver = "DIFFERENCE", cut, "EXACT"
            bpy.ops.object.modifier_apply(modifier="Arch")
            bpy.data.objects.remove(cut, do_unlink=True)
    vs = ob.data.vertices
    for p in ob.data.polygons:
        for f in axles:
            d = [math.hypot(-vs[i].co.y - f, vs[i].co.z - WHEEL_R - .02) for i in p.vertices]
            inner = all(abs(abs(vs[i].co.x) - .60) < 1e-3 for i in p.vertices)
            if all(x < r + 2e-3 for x in d) and (inner or all(x > r - 2e-3 for x in d)):
                p.material_index = di


def wheel(name, parent, x, f, tyre, rim, disc, spokes=5):
    b = Build(name)
    o = 1 if x > 0 else -1
    R, W, n = WHEEL_R, .27, 20
    prof = [(-.5, .66), (-.5, .93), (-.36, 1.0), (.36, 1.0), (.5, .93), (.5, .68), (.36, .64)]
    rings = []
    for t, rr in prof:
        rings.append([b.v((o * t * W, R * rr * math.sin(2 * math.pi * i / n),
                           R * rr * math.cos(2 * math.pi * i / n))) for i in range(n)])
    for a, c in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            q = [a[i], a[j], c[j], c[i]]
            b.face(q if o > 0 else q[::-1], tyre)
    back = rings[0]
    b.face(back if o < 0 else back[::-1], tyre)
    # dish, brake disc, spokes, hub
    b.cyl((o * .02, 0, 0), (o * .045, 0, 0), R * .60, R * .60, disc, n=16)
    b.cyl((o * .115, 0, 0), (o * .13, 0, 0), R * .69, R * .66, rim, n=n, caps=False)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        d = Vector((0, math.sin(a), math.cos(a)))
        b.beam(Vector((o * .105, 0, 0)) + d * R * .08, Vector((o * .12, 0, 0)) + d * R * .67,
               .075, .035, rim, up=(1, 0, 0))
    b.cyl((o * .07, 0, 0), (o * .135, 0, 0), R * .17, R * .13, rim, n=8)
    return b.finish(parent, (x, f, R), smooth=30)


def greenhouse(b, base, roof, zb, zr, wb, wr, paint, glass, roof_mat=None, pillar=.075, sail=0.0, bpil=()):
    """Tinted glass volume + painted roof skin and pillars."""
    f0, f1 = base      # windshield base, rear glass base
    r0, r1 = roof      # roof front, roof rear
    b.hull8([(-wb, f1, zb), (wb, f1, zb), (wb, f0, zb), (-wb, f0, zb)],
            [(-wr, r1, zr), (wr, r1, zr), (wr, r0, zr), (-wr, r0, zr)], glass, skip=("bottom",))
    e = .035
    b.hull8([(-wr - e, r1 - e, zr - .015), (wr + e, r1 - e, zr - .015), (wr + e, r0 + e, zr - .015), (-wr - e, r0 + e, zr - .015)],
            [(-wr + .05, r1 + .03, zr + .035), (wr - .05, r1 + .03, zr + .035), (wr - .05, r0 - .05, zr + .035), (-wr + .05, r0 - .05, zr + .035)],
            roof_mat or paint)
    for s in (1, -1):
        b.beam((s * wb, f0, zb - .02), (s * wr, r0, zr), pillar, .05, paint, up=(s, .6, .3))
        b.beam((s * wb, f1, zb - .02), (s * wr, r1, zr), pillar, .05, paint, up=(s, -.5, .3))
        if sail:   # broad fastback C-pillar
            t = .012
            P = [(s * (wb + t), f1, zb), (s * (wb + t), f1 + sail * 1.7, zb),
                 (s * (wr + t), r1 + sail * .35, zr), (s * (wr + t), r1, zr)]
            b.poly(P if s > 0 else P[::-1], paint)
        for f in bpil:
            k = .985
            b.beam((s * (wb + .004), f, zb - .02), (s * (wr + .008), f * k - .02, zr), .07, .03, paint, up=(s, 0, .4))


def player_car():
    reset()
    paint = mat("Paint_Gold", (.86, .40, .012), .55, .24, coat=1.0)
    black = mat("Stripe_Black", (.012, .012, .014), .3, .35)
    trim = mat("Trim_Dark", (.02, .021, .024), .2, .55)
    glass = mat("Glass_Tint", (.012, .016, .022), .85, .06)
    chrome = mat("Chrome", (.72, .72, .74), 1.0, .18)
    tyre = mat("Tyre", (.018, .018, .02), 0, .85)
    rim = mat("Rim", (.32, .33, .35), 1.0, .28)
    head = mat("Headlight", (1, .95, .85), 0, .2, (1, .90, .70), 5)
    tail = mat("TailLight", (.6, .01, .01), 0, .3, (1, .02, .015), 2.2)
    root = empty("PlayerCar")
    axles = (1.46, -1.38)
    st = [(2.42, .80, .40, .66, .69), (2.34, .90, .27, .72, .765), (1.98, .945, .22, .80, .83),
          (1.46, .985, .22, .855, .865), (.86, .945, .20, .855, .895), (.0, .93, .20, .85, .87),
          (-.80, .955, .20, .875, .88), (-1.38, 1.0, .22, .945, .935), (-1.95, .975, .26, .94, .955),
          (-2.30, .93, .34, .92, .945), (-2.38, .89, .46, .88, .90)]
    b = Build("Body")
    top = loft(b, st, lambda f0, f1, j: trim if j == 11 else paint)
    shell = b.finish(root, recalc=True)
    cut_arches(shell, axles, .445, trim)
    add_bevel(shell, .018)
    shade(shell, 32)

    d = Build("Details")
    greenhouse(d, (.80, -1.72), (.12, -.62), .865, 1.255, .80, .60, paint, glass, sail=.30, pillar=.07)
    # twin racing stripes that hug the hood, roof and deck
    def stripe(f0, f1, zf, n=6):
        for s in (1, -1):
            for i in range(n):
                a, c = f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n
                lo, hi = (.07, .27) if s > 0 else (-.27, -.07)
                d.poly([(lo, a, zf(a, lo)), (hi, a, zf(a, hi)), (hi, c, zf(c, hi)), (lo, c, zf(c, lo))], black)
    stripe(.82, 2.33, lambda f, x: top(f, x) + .008, 8)
    stripe(-2.29, -1.74, lambda f, x: top(f, x) + .008, 3)
    stripe(-.58, .07, lambda f, x: 1.255 + .042, 1)
    # hood scoop
    d.hull8([(-.30, .98, .885), (.30, .98, .885), (.26, 1.62, .86), (-.26, 1.62, .86)],
            [(-.24, 1.02, .955), (.24, 1.02, .955), (.21, 1.56, .965), (-.21, 1.56, .965)], black)
    d.box((0, 1.60, .905), (.40, .06, .06), trim)
    # nose: deep grille, quad lamps, bumper, splitter
    d.box((0, 2.385, .575), (1.50, .10, .19), trim)
    for z in (.53, .575, .62):
        d.box((0, 2.44, z), (.66, .02, .012), chrome)
    for s in (1, -1):
        for x in (.44, .63):
            d.cyl((s * x, 2.38, .578), (s * x, 2.452, .578), .082, .075, chrome, n=12)
            d.cyl((s * x, 2.44, .578), (s * x, 2.462, .578), .064, .058, head, n=12)
        d.box((s * .58, 2.40, .36), (.26, .06, .07), trim)
        d.box((s * .58, 2.435, .36), (.18, .02, .035), head)
    d.box((0, 2.36, .455), (1.72, .16, .07), chrome)
    d.hull8([(-.84, 1.98, .19), (.84, 1.98, .19), (.78, 2.47, .22), (-.78, 2.47, .22)],
            [(-.86, 1.98, .26), (.86, 1.98, .26), (.80, 2.44, .33), (-.80, 2.44, .33)], trim)
    # tail: full-width lamp bar, ducktail, bumper, diffuser, pipes
    d.box((0, -2.375, .77), (1.62, .07, .17), trim)
    for s in (1, -1):
        for x in (.26, .46, .66):
            d.box((s * x, -2.415, .77), (.165, .02, .105), tail)
    d.hull8([(-.90, -2.44, .925), (.90, -2.44, .925), (.93, -2.12, .935), (-.93, -2.12, .935)],
            [(-.88, -2.50, 1.035), (.88, -2.50, 1.035), (.90, -2.38, 1.02), (-.90, -2.38, 1.02)], paint)
    d.box((0, -2.36, .545), (1.70, .14, .08), chrome)
    d.box((0, -2.30, .33), (1.50, .20, .16), trim)
    for s in (1, -1):
        for x in (.40, .54):
            d.cyl((s * x, -2.20, .29), (s * x, -2.46, .29), .048, .052, chrome, n=10)
        d.box((s * .875, .03, .245), (.09, 1.92, .10), trim)                     # sills
        d.box((s * .955, .66, .965), (.17, .10, .10), paint)                     # mirrors
        d.beam((s * .82, .68, .90), (s * .93, .66, .95), .05, .03, trim)
        d.box((s * .942, .05, .74), (.03, .16, .022), chrome)                    # handles
        d.box((s * .952, .60, .56), (.012, .010, .52), trim)                     # shut lines
        d.box((s * .952, -.62, .58), (.012, .010, .50), trim)
        d.hull8([(s * .945 - .03, -.98, .60), (s * .945 + .03, -.98, .60), (s * .945 + .02, -.74, .62), (s * .945 - .03, -.74, .62)],
                [(s * .945 - .03, -.98, .72), (s * .945 + .03, -.98, .72), (s * .945 + .02, -.74, .70), (s * .945 - .03, -.74, .70)], trim)
    d.finish(root, smooth=30)
    for n, x, f in (("Wheel_FL", .855, axles[0]), ("Wheel_FR", -.855, axles[0]),
                    ("Wheel_RL", .865, axles[1]), ("Wheel_RR", -.865, axles[1])):
        wheel(n, root, x, f, tyre, rim, chrome, 5)
    export("player_car.glb")


GLYPHS = {   # block letters as rectangles on a 5 x 7 grid: x0, y0, x1, y1
    "P": [(0, 0, 1.4, 7), (1.4, 5.7, 5, 7), (1.4, 2.6, 5, 3.9), (3.6, 3.9, 5, 5.7)],
    "O": [(0, 0, 1.4, 7), (3.6, 0, 5, 7), (1.4, 5.7, 3.6, 7), (1.4, 0, 3.6, 1.3)],
    "L": [(0, 0, 1.4, 7), (1.4, 0, 4.6, 1.3)],
    "I": [(0, 0, 1.4, 7)],
    "C": [(0, 0, 1.4, 7), (1.4, 5.7, 4.8, 7), (1.4, 0, 4.8, 1.3)],
    "E": [(0, 0, 1.4, 7), (1.4, 5.7, 4.6, 7), (1.4, 2.85, 4.2, 4.15), (1.4, 0, 4.6, 1.3)],
}


def lettering(b, word, h, place, m):
    """place(x, y) -> (x, f, z); x runs in reading direction, centred on 0."""
    k = h / 7
    adv = [max(r[2] for r in GLYPHS[c]) + 1.1 for c in word]
    x = -(sum(adv) - 1.1) / 2
    for c, a in zip(word, adv):
        for x0, y0, x1, y1 in GLYPHS[c]:
            b.poly([place((x + u) * k, v * k) for u, v in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))], m)
        x += a


def police_car():
    reset()
    blk = mat("Paint_Black", (.014, .015, .018), .45, .25, coat=1.0)
    wht = mat("Paint_White", (.80, .81, .82), .1, .28, coat=1.0)
    trim = mat("Trim_Dark", (.022, .023, .026), .2, .55)
    glass = mat("Glass_Tint", (.012, .016, .022), .85, .06)
    steel = mat("Steel", (.42, .43, .45), 1.0, .34)
    tyre = mat("Tyre", (.018, .018, .02), 0, .85)
    head = mat("Headlight", (.9, .95, 1), 0, .2, (.80, .90, 1), 5)
    tail = mat("TailLight", (.6, .01, .01), 0, .3, (1, .02, .015), 2.0)
    red = mat("LightRed", (.7, .01, .01), 0, .25, (1, .03, .03), 6)
    blue = mat("LightBlue", (.01, .05, .8), 0, .25, (.05, .20, 1), 6)
    root = empty("PoliceCar")
    axles = (1.50, -1.42)
    st = [(2.44, .82, .38, .68, .71), (2.34, .91, .26, .74, .79), (1.95, .94, .22, .82, .86),
          (1.50, .965, .22, .87, .90), (.92, .945, .20, .89, .945), (.0, .945, .20, .90, .92),
          (-.93, .95, .20, .915, .93), (-1.42, .97, .22, .945, .955), (-1.95, .95, .26, .95, .975),
          (-2.34, .92, .32, .93, .955), (-2.42, .88, .44, .88, .90)]

    def pick(f0, f1, j):
        if j == 11:
            return trim
        door = f0 is not None and max(f0, f1) <= .93 and min(f0, f1) >= -.94
        return wht if door and j in (1, 2, 3, 7, 8, 9, 0, 10) else blk
    b = Build("Body")
    top = loft(b, st, pick)
    shell = b.finish(root, recalc=True)
    cut_arches(shell, axles, .44, trim)
    add_bevel(shell, .018)
    shade(shell, 32)

    d = Build("Details")
    greenhouse(d, (.98, -1.78), (.22, -.96), .915, 1.375, .81, .61, blk, glass, roof_mat=wht, bpil=(-.30,), pillar=.075)
    # nose
    d.box((0, 2.40, .56), (.92, .10, .20), trim)
    for z in (.50, .55, .60):
        d.box((0, 2.452, z), (.86, .015, .014), steel)
    for s in (1, -1):
        d.hull8([(s * .68 - .19, 2.30, .60), (s * .68 + .19, 2.30, .60), (s * .68 + .16, 2.445, .60), (s * .68 - .19, 2.455, .60)],
                [(s * .68 - .19, 2.24, .73), (s * .68 + .19, 2.22, .73), (s * .68 + .15, 2.40, .705), (s * .68 - .19, 2.42, .705)], trim)
        d.box((s * .66, 2.445, .655), (.27, .03, .055), head)
        d.box((s * .70, 2.42, .37), (.20, .05, .06), trim)
    d.box((0, 2.22, .265), (1.60, .40, .11), trim)
    # push bar
    for s in (1, -1):
        d.beam((s * .30, 2.38, .30), (s * .30, 2.66, .34), .07, .07, trim)
        d.beam((s * .30, 2.66, .28), (s * .30, 2.62, .80), .08, .10, trim, up=(0, 1, 0))
        d.beam((s * .30, 2.65, .68), (s * .74, 2.55, .68), .06, .06, trim)
        d.beam((s * .30, 2.65, .42), (s * .74, 2.55, .42), .06, .06, trim)
        d.beam((s * .74, 2.55, .39), (s * .74, 2.55, .71), .06, .06, trim, up=(0, 1, 0))
    for z in (.42, .55, .68):
        d.beam((-.30, 2.65, z), (.30, 2.65, z), .05, .06, steel)
    # tail
    for s in (1, -1):
        d.box((s * .66, -2.40, .76), (.36, .06, .13), trim)
        d.box((s * .66, -2.435, .76), (.31, .02, .085), tail)
        d.cyl((s * .55, -2.2, .28), (s * .55, -2.45, .28), .05, .05, steel, n=8)
        d.box((s * .885, .04, .245), (.09, 2.0, .10), trim)
        d.box((s * .965, .80, 1.0), (.18, .11, .11), blk)
        d.beam((s * .82, .82, .93), (s * .93, .80, .99), .05, .03, trim)
        for f in (.10, -.72):
            d.box((s * .952, f, .79), (.025, .15, .022), trim)
        for f in (.78, -.28):
            d.box((s * .952, f, .57), (.012, .010, .52), trim)
        d.cyl((s * .70, .92, 1.0), (s * .70, 1.02, 1.0), .055, .06, steel, n=8)          # spot lamps
    d.box((0, -2.40, .52), (1.66, .10, .10), trim)
    d.hull8([(-.86, -2.40, .955), (.86, -2.40, .955), (.88, -2.20, .96), (-.88, -2.20, .96)],
            [(-.85, -2.44, 1.0), (.85, -2.44, 1.0), (.86, -2.34, .995), (-.86, -2.34, .995)], blk)
    d.beam((.35, -1.95, .96), (.35, -2.05, 1.55), .012, .012, trim, up=(0, 1, 0))
    # livery
    # reading direction runs rearward on the car's left side, forward on its right
    lettering(d, "POLICE", .20, lambda x, y: (.957, -(x + .02), y + .50), blk)
    lettering(d, "POLICE", .20, lambda x, y: (-.957, x - .02, y + .50), blk)
    # light bar base
    d.box((0, -.32, 1.432), (1.16, .26, .045), trim)
    d.box((0, -.32, 1.49), (.16, .22, .09), steel)
    d.finish(root, smooth=30)
    for n, s, m in (("Light_Red", 1, red), ("Light_Blue", -1, blue)):
        l = Build(n)
        l.box((0, 0, 0), (.46, .24, .105), m, taper=.86)
        l.finish(root, (s * .325, -.32, 1.505), bevel=.012)
    for n, x, f in (("Wheel_FL", .835, axles[0]), ("Wheel_FR", -.835, axles[0]),
                    ("Wheel_RL", .84, axles[1]), ("Wheel_RR", -.84, axles[1])):
        wheel(n, root, x, f, tyre, steel, trim, 7)
    export("police_car.glb")


# ---------------------------------------------------------------- textures
def noise(n, lo=16):
    out, s = np.zeros((n, n)), lo
    amp = 1.0
    while s <= n:
        g = rng.random((s, s))
        t = np.arange(n) * s / n                                # smooth, tiling upsample
        i, f = t.astype(int), t % 1
        f = f * f * (3 - 2 * f)
        r = g[:, i] * (1 - f) + g[:, (i + 1) % s] * f
        out += amp * (r[i] * (1 - f)[:, None] + r[(i + 1) % s] * f[:, None])
        amp *= .6; s *= 2
    out -= out.min()
    return out / out.max()


def facade(wall, win, frame, glass, lit, x=(12, 52), y=(12, 52), mull=0, band=None, warm=.7, brick=False):
    N, C = 512, 64
    base = np.ones((N, N, 3)) * wall
    base *= (0.90 + .16 * noise(N))[..., None]
    if brick:
        for r in range(0, N, 8):
            base[r] *= .80
            base[r + 1:r + 8, (0 if (r // 8) % 2 else 8)::16] *= .84
    em = np.zeros((N, N, 3))
    if band is not None:
        for r in range(8):
            base[r * C + y[1]:r * C + C] = np.array(band) * (.95 + .1 * rng.random())
    for r in range(8):
        for c in range(8):
            X0, X1, Y0, Y1 = c * C + x[0], c * C + x[1], r * C + y[0], r * C + y[1]
            base[Y0 - 3:Y1 + 3, max(X0 - 3, 0):X1 + 3] = frame
            grad = np.linspace(.7, 1.35, Y1 - Y0)[:, None, None]
            base[Y0:Y1, X0:X1] = np.array(glass) * grad * (.85 + .3 * rng.random())
            if rng.random() < lit:
                col = np.array([1, .72, .38]) if rng.random() < warm else np.array([.70, .86, 1.0])
                k = .55 + .45 * rng.random()
                cut = Y0 + int((Y1 - Y0) * (1 if rng.random() < .6 else rng.uniform(.4, .8)))
                g2 = np.linspace(1.0, .75, cut - Y0)[:, None, None]
                em[Y0:cut, X0:X1] = col * k * g2
                base[Y0:cut, X0:X1] = col * .5
            for m in range(1, mull + 1):
                xm = X0 + (X1 - X0) * m // (mull + 1)
                base[Y0:Y1, xm - 1:xm + 1] = frame; em[Y0:Y1, xm - 1:xm + 1] = 0
    return base, em


def storefront():
    N = 512
    base = np.ones((N, N, 3)) * (.16, .16, .17); em = np.zeros((N, N, 3))
    cols = [(1, .78, .45), (.55, .9, 1), (1, .5, .35), (.95, .9, .75)]
    for c in range(4):
        a, b = c * 128 + 8, c * 128 + 120
        col = np.array(cols[c])
        base[40:330, a:b] = col * .35
        g = np.linspace(1, .55, 290)[:, None, None]
        em[40:330, a:b] = col * .55 * g
        for _ in range(7):                                      # shelves and silhouettes
            x, w, h = rng.integers(a + 4, b - 24), rng.integers(8, 22), rng.integers(40, 130)
            em[40:40 + h, x:x + w] *= .35
        base[40:330, a + 54:a + 58] = .1; em[40:330, a + 54:a + 58] = 0
        base[350:450, a - 4:b + 4] = col * .55                   # sign panel
        for i in range(5):
            em[385:415, a + 14 + i * 18:a + 26 + i * 18] = col * .95
    return base, em


def road(kind):
    N = 512; m = N / 20
    base = np.ones((N, N, 3)) * (.200, .203, .215)
    base *= (.84 + .30 * noise(N, 32))[..., None]
    xs = (np.arange(N) + .5) / m - 10
    X, Y = np.meshgrid(xs, xs)
    wear = 1 - .10 * sum(np.exp(-((np.abs(np.abs(X) - c)) / .45) ** 2) for c in (1.7, 3.6, 6.4, 8.2))
    if kind == "straight":
        base *= wear[..., None]
    white, yel = np.array((.80, .80, .77)), np.array((.88, .62, .12))
    grit = noise(N, 128) > .17
    def paint(mask, col):
        base[mask & grit] = col
    if kind == "straight":
        paint((np.abs(np.abs(X) - .20) < .09), yel)
        paint((np.abs(np.abs(X) - 9.3) < .09), white)
        paint((np.abs(np.abs(X) - 4.9) < .08) & ((Y + 10) % 10 < 4), white)
    else:
        for A, B in ((X, Y), (Y, X)):
            paint((np.abs(B) > 7.0) & (np.abs(B) < 9.4) & (np.abs(A) < 8.6) & ((A + 100) % 1.25 < .62), white)
    return base


def pavement():
    N = 256
    base = np.ones((N, N, 3)) * (.47, .455, .43) * (.88 + .2 * noise(N))[..., None]
    for k in range(0, N, 64):
        base[k:k + 2] *= .72; base[:, k:k + 2] *= .72
    return base


# ------------------------------------------------------------------- props
def city_props():
    reset()
    T = lambda n, a: image(n, a)
    def fac(name, rough, metal, *a, **k):
        b, e = facade(*a, **k)
        return mat(name, (1, 1, 1), metal, rough, (1, 1, 1), 1.6, T(name + "_c", b), T(name + "_e", e))
    brick = fac("Facade_Brick", .85, 0, (.44, .20, .14), 1, (.62, .57, .50), (.10, .13, .17), .30, x=(18, 46), y=(12, 50), mull=1, brick=True)
    conc = fac("Facade_Concrete", .8, 0, (.60, .57, .52), 1, (.30, .29, .28), (.12, .16, .20), .32, x=(8, 56), y=(16, 48), mull=2)
    office = fac("Facade_Office", .5, .1, (.30, .33, .37), 1, (.14, .15, .17), (.12, .18, .24), .42, x=(2, 62), y=(16, 52), mull=1, warm=.45)
    gls = fac("Facade_Glass", .16, .55, (.10, .13, .17), 1, (.07, .09, .12), (.17, .27, .36), .24, x=(2, 62), y=(3, 61), mull=1, warm=.55)
    sb, se = storefront()
    shop = mat("Storefront", (1, 1, 1), 0, .5, (1, 1, 1), 1.5, T("shop_c", sb), T("shop_e", se))
    roof = mat("Roof", (.13, .13, .14), 0, .95)
    stone = mat("Stone", (.42, .40, .37), 0, .85)
    dark = mat("Metal_Dark", (.06, .065, .075), .6, .5)
    steel = mat("Metal_Steel", (.38, .40, .42), .8, .4)
    asphalt = mat("Road_Asphalt", (1, 1, 1), 0, .88, tex=T("road_s", road("straight")))
    cross = mat("Road_Junction", (1, 1, 1), 0, .88, tex=T("road_x", road("cross")))
    pave = mat("Pavement", (1, 1, 1), 0, .9, tex=T("pave", pavement()))
    alley = mat("Alley", (.055, .055, .06), 0, .8)
    concrete = mat("Concrete", (.40, .39, .37), 0, .9)
    orange = mat("Safety_Orange", (.90, .17, .01), 0, .5)
    white = mat("White", (.82, .82, .80), 0, .5)
    yellow = mat("Hazard_Yellow", (.85, .50, .02), 0, .5)
    wood = mat("Wood", (.36, .19, .075), 0, .85)
    wood2 = mat("Wood_Dark", (.20, .10, .04), 0, .85)
    lamp = mat("Lamp", (1, .8, .5), 0, .4, (1, .66, .30), 6)
    amber = mat("Amber_Beacon", (1, .45, .05), 0, .4, (1, .40, .03), 5)
    tank = mat("Tank_Red", (.62, .018, .012), .35, .32, (.9, .03, .01), .35)
    glow = mat("Breaker_Glow", (1, .1, .05), 0, .4, (1, .06, .02), 7)
    tyre = mat("Tyre", (.02, .02, .022), 0, .85)
    glass = mat("Glass_Tint", (.012, .016, .022), .85, .08)
    leaf = mat("Leaf", (.07, .17, .045), 0, .8)
    bark = mat("Bark", (.17, .11, .07), 0, .95)
    cont = mat("Container", (.55, .55, .55), .3, .55)          # tinted per instance in game
    awn = mat("Awning", (.50, .09, .06), 0, .8)
    slot = [0]

    def done(b, **k):
        slot[0] += 1
        return b.finish(None, ((slot[0] % 6) * 66, -(slot[0] // 6) * 72, 0), **k)

    # --- road kit (20 m modules, 60 m blocks) ---
    for n, m in (("Road_Straight", asphalt), ("Road_Cross", cross)):
        b = Build(n)
        b.poly([(-10, -10, 0), (10, -10, 0), (10, 10, 0), (-10, 10, 0)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
        done(b)
    b = Build("Sidewalk_Block")
    H, e, k = .15, 30, .12
    uv = lambda x, f: (x / 8, f / 8)
    P = [(-e + k, -e + k), (e - k, -e + k), (e - k, e - k), (-e + k, e - k)]
    q = e - k
    for x0, x1 in ((-q, -4), (4, q)):
        for f0, f1 in ((-q, -4), (4, q)):
            c = [(x0, f0), (x1, f0), (x1, f1), (x0, f1)]
            b.poly([(*p, H) for p in c], pave, [uv(*p) for p in c])
    O = [(-e, -e), (e, -e), (e, e), (-e, e)]
    for i in range(4):
        j = (i + 1) % 4
        b.poly([(*O[i], 0), (*O[j], 0), (*P[j], H), (*P[i], H)], stone)
    for x0, x1, f0, f1 in ((-4, 4, -q, q), (-q, -4, -4, 4), (4, q, -4, 4)):
        b.poly([(x0, f0, H), (x1, f0, H), (x1, f1, H), (x0, f1, H)], alley)
    done(b)

    # --- buildings (22 m lots) ---
    def walls(b, w, d, z0, h, m, cell=2.75, floor=3.4, uvrow=8, u0=0):
        c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        for i in range(4):
            j = (i + 1) % 4
            L = w if i % 2 == 0 else d
            u, v = round(L / cell) / uvrow, round(h / floor) / uvrow
            s = u0 + i * .25
            b.poly([(*c[i], z0), (*c[j], z0), (*c[j], z0 + h), (*c[i], z0 + h)], m,
                   [(s, 0), (s + u, 0), (s + u, v), (s, v)])

    def store(b, w, d, h):
        c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        for i in range(4):
            j = (i + 1) % 4
            b.poly([(*c[i], 0), (*c[j], 0), (*c[j], h), (*c[i], h)], shop, [(i * .25, 0), (1 + i * .25, 0), (1 + i * .25, .93), (i * .25, .93)])

    def cap(b, w, d, z, m=stone, p=.9, over=.25):
        """Roof deck with a parapet lip."""
        b.box((0, 0, z + .2), (w + over * 2, d + over * 2, .4), m)
        t = .35
        for s in (1, -1):
            b.box((s * (w / 2 - t / 2), 0, z + .4 + p / 2), (t, d, p), m, skip=("bottom",))
            b.box((0, s * (d / 2 - t / 2), z + .4 + p / 2), (w - 2 * t, t, p), m, skip=("bottom",))
        b.poly([(-w / 2, -d / 2, z + .7), (w / 2, -d / 2, z + .7), (w / 2, d / 2, z + .7), (-w / 2, d / 2, z + .7)], roof)

    def hvac(b, x, f, z, s=1):
        b.box((x, f, z + 1.0 * s), (3.2 * s, 2.4 * s, 1.6 * s), steel)
        b.cyl((x, f, z + 1.8 * s), (x, f, z + 2.05 * s), .8 * s, .8 * s, dark, n=10)

    b = Build("Building_Shops")                               # low-rise strip
    store(b, 22, 22, 4.6); b.box((0, 0, 4.75), (22.5, 22.5, .3), stone)
    walls(b, 22, 22, 4.9, 3.4, brick); cap(b, 22, 22, 8.3)
    for s in (1, -1):
        for x in (-7.4, 0, 7.4):
            b.hull8([(x - 2.8, s * 11 - .9 + s * .55 - .35, 2.9), (x + 2.8, s * 11 - .9 + s * .55 - .35, 2.9), (x + 2.8, s * 11 + .9 + s * .55 + .35, 2.9), (x - 2.8, s * 11 + .9 + s * .55 + .35, 2.9)],
                    [(x - 2.8, s * 10.9 - .1, 3.6), (x + 2.8, s * 10.9 - .1, 3.6), (x + 2.8, s * 10.9 + .1, 3.6), (x - 2.8, s * 10.9 + .1, 3.6)], awn)
    hvac(b, 5, 4, 8.7); hvac(b, -5, -3, 8.7, .8)
    done(b, smooth=25)

    b = Build("Building_Brick")                               # low-rise walk-up
    store(b, 22, 20, 4.6); b.box((0, 0, 4.75), (22.6, 20.6, .3), stone)
    walls(b, 22, 20, 4.9, 13.6, brick); cap(b, 22, 20, 18.5, over=.5)
    for z in (8.3, 11.7, 15.1):                               # fire escape
        b.box((3, 10.7, z), (6, 1.4, .1), dark)
        b.box((3, 11.35, z + .5), (6, .06, .9), dark)
    b.cyl((-5, -3, 18.9), (-5, -3, 20.4), .12, .12, dark, n=6)
    b.cyl((-5, -3, 20.4), (-5, -3, 23.4), 1.7, 1.7, wood, n=12)
    b.cyl((-5, -3, 23.4), (-5, -3, 24.6), 1.9, .1, dark, n=12)
    for a in range(4):
        x, f = -5 + 1.3 * math.cos(a * math.pi / 2 + .8), -3 + 1.3 * math.sin(a * math.pi / 2 + .8)
        b.box((x, f, 19.7), (.18, .18, 1.6), dark)
    done(b, smooth=25)

    b = Build("Building_Concrete")                            # mid-rise
    store(b, 22, 22, 4.6); b.box((0, 0, 4.8), (23, 23, .4), stone)
    walls(b, 21, 21, 5.0, 27.2, conc); cap(b, 21, 21, 32.2)
    for s in (1, -1):
        for x in (-10.6, -3.5, 3.5, 10.6):
            b.box((x, s * 10.7, 18.6), (.7, .7, 27.2), stone)
            b.box((s * 10.7, x, 18.6), (.7, .7, 27.2), stone)
    hvac(b, 4, 4, 32.6, 1.2); b.box((-4, -3, 34.6), (6, 6, 4), stone)
    done(b, smooth=25)

    b = Build("Building_Office")                              # mid-rise, stepped
    store(b, 22, 22, 4.6); b.box((0, 0, 4.8), (22.6, 22.6, .4), dark)
    walls(b, 22, 22, 5.0, 23.8, office); cap(b, 22, 22, 28.8, dark, .5)
    walls(b, 16.5, 16.5, 29.2, 13.6, office); cap(b, 16.5, 16.5, 42.8, dark, .7)
    hvac(b, 3, -3, 43.2, 1.2); hvac(b, -3, 3, 43.2)
    done(b, smooth=25)

    b = Build("Building_Tower")                               # art-deco setbacks
    store(b, 22, 22, 4.6); b.box((0, 0, 4.8), (22.8, 22.8, .4), stone)
    walls(b, 22, 22, 5, 27.2, conc); b.box((0, 0, 32.4), (22.6, 22.6, .5), stone)
    walls(b, 16.5, 16.5, 32.6, 27.2, conc); b.box((0, 0, 60), (17.1, 17.1, .5), stone)
    walls(b, 11, 11, 60.2, 13.6, conc); cap(b, 11, 11, 73.8)
    b.box((0, 0, 76.5), (6, 6, 5), stone, taper=.7)
    b.cyl((0, 0, 79), (0, 0, 92), .3, .06, steel, n=6)
    b.box((0, 0, 92.2), (.5, .5, .5), glow)
    done(b, smooth=25)

    b = Build("Building_Glass")                               # high-rise curtain wall
    store(b, 22, 22, 4.6); b.box((0, 0, 4.8), (22.5, 22.5, .4), dark)
    walls(b, 19.25, 22, 5, 68, gls)
    for s in (1, -1):
        b.box((s * 10.1, 0, 38), (.9, 5, 68), dark)
    cap(b, 19.25, 22, 73, dark, 1.6)
    b.box((0, 0, 76), (10, 12, 5), dark); hvac(b, 0, 0, 78.4, 1.3)
    done(b, smooth=25)

    b = Build("Building_Warehouse")                           # dock shed
    rib = mat("Corrugated", (.34, .40, .43), .35, .6)
    b.box((0, 0, 3.5), (30, 22, 7), rib)
    b.poly([(-15.4, -11.4, 7), (15.4, -11.4, 7), (15.4, 0, 10), (-15.4, 0, 10)], roof)
    b.poly([(-15.4, 0, 10), (15.4, 0, 10), (15.4, 11.4, 7), (-15.4, 11.4, 7)], roof)
    for s in (1, -1):
        b.poly([(s * 15, -11 * s, 7), (s * 15, 11 * s, 7), (s * 15, 0, 9.9)], rib)
        for x in (-9, 0, 9):
            b.box((x, s * 11.05, 2.3), (5.4, .2, 4.6), dark)
            b.box((x, s * 11.15, 5.3), (1.6, .3, .25), lamp)
    done(b, smooth=25)

    # --- pursuit breakers ---
    b = Build("PursuitBreaker")                               # fuel tanker, 11 m
    b.cyl((0, -5.2, 2.05), (0, 1.9, 2.05), 1.15, 1.15, tank, n=16)
    b.cyl((0, 1.9, 2.05), (0, 2.25, 2.05), 1.15, .75, tank, n=16)
    b.cyl((0, -5.2, 2.05), (0, -5.55, 2.05), 1.15, .75, tank, n=16)
    for f in (-4.6, -2.8, -.9, 1.1):
        b.cyl((0, f - .09, 2.05), (0, f + .09, 2.05), 1.19, 1.19, glow, n=16)
    b.box((0, -1.7, 3.22), (.8, 6.4, .08), steel)
    for f in (-3.6, -1.7, .2):
        b.cyl((0, f, 3.2), (0, f, 3.42), .3, .3, steel, n=8)
    b.box((0, -1.5, .82), (1.1, 8.0, .22), dark)
    b.box((0, 3.6, .75), (1.2, 3.8, .3), dark)
    b.hull8([(-1.1, 2.75, .8), (1.1, 2.75, .8), (1.1, 4.9, .8), (-1.1, 4.9, .8)],
            [(-1.05, 2.75, 3.0), (1.05, 2.75, 3.0), (1.05, 4.35, 3.0), (-1.05, 4.35, 3.0)], white)
    b.poly([(-.95, 4.80, 1.92), (-.95, 4.42, 2.85), (.95, 4.42, 2.85), (.95, 4.80, 1.92)], glass)
    b.box((0, 5.0, .85), (2.2, .3, .5), dark)
    for s in (1, -1):
        b.box((s * .8, 5.16, .95), (.32, .05, .18), lamp)
        b.box((s * .8, -5.35, 1.0), (.3, .1, .16), glow)
        b.box((s * 1.16, -1.7, 2.05), (.06, 5.6, .14), glow)
        for f in (4.1, 2.6, -3.3, -4.5):
            b.cyl((s * .72, f, .5), (s * 1.12, f, .5), .5, .5, tyre, n=12)
            b.cyl((s * 1.12, f, .5), (s * 1.14, f, .5), .24, .24, steel, n=8)
        b.cyl((s * .95, 2.62, 1.2), (s * .95, 2.62, 3.5), .09, .09, steel, n=6)
    done(b)

    b = Build("PursuitBreaker_Scaffold")                      # drive-through, 9 x 4 x 9.6
    for z0 in (0, 3.2, 6.4):
        for x in (-4.4, 4.4):
            for f in (-1.8, 1.8):
                b.beam((x, f, z0), (x, f, z0 + 3.2), .12, .12, yellow, up=(0, 1, 0))
        z1 = z0 + 3.2
        for f in (-1.8, 1.8):
            b.beam((-4.4, f, z1), (4.4, f, z1), .1, .1, yellow)
            b.beam((-4.4, f, z1 + .9 if z0 < 6 else z1), (4.4, f, z1 + .9 if z0 < 6 else z1), .07, .07, steel)
            if z0:
                b.beam((-4.4, f, z0), (0, f, z1), .06, .06, steel); b.beam((4.4, f, z0), (0, f, z1), .06, .06, steel)
        for x in (-4.4, 4.4):
            b.beam((x, -1.8, z1), (x, 1.8, z1), .1, .1, yellow)
            b.beam((x, -1.8, z0), (x, 1.8, z1), .06, .06, steel)
        for f in (-1.2, 0, 1.2):
            b.box((0, f, z1 + .09), (8.8, 1.05, .08), wood)
    for x in (-2.6, .6, 2.9):
        b.box((x, 0, 3.8), (1.3, 1.1, 1.0), concrete)
    b.box((0, 1.95, 3.05), (8.6, .1, .34), glow); b.box((0, -1.95, 3.05), (8.6, .1, .34), glow)
    for x in (-4.4, 4.4):
        for f in (-1.8, 1.8):
            b.box((x, f, 1.5), (.26, .26, .3), glow)
    done(b)

    # --- breakable street furniture ---
    b = Build("Streetlight")
    b.cyl((0, 0, 0), (0, 0, .5), .2, .14, dark, n=8)
    b.cyl((0, 0, .5), (0, 0, 7), .09, .06, dark, n=6)
    b.beam((0, 0, 6.95), (0, 2.6, 7.35), .08, .08, dark)
    b.box((0, 2.75, 7.35), (.34, .95, .14), dark); b.box((0, 2.75, 7.265), (.26, .8, .05), lamp)
    done(b)
    b = Build("TrafficBarrier")
    for x in (-1.0, 1.0):
        b.beam((x, -.32, 0), (x, 0, 1.05), .08, .06, white); b.beam((x, .32, 0), (x, 0, 1.05), .08, .06, white)
    for z in (.55, .9):
        for i in range(6):
            b.box((-1.1 + i * .44, 0, z), (.44, .06, .24), orange if i % 2 else white)
    for x in (-1.0, 1.0):
        b.cyl((x, 0, 1.05), (x, 0, 1.24), .09, .09, amber, n=8)
    done(b)
    b = Build("TrafficCone")
    b.box((0, 0, .03), (.52, .52, .06), orange)
    b.cyl((0, 0, .06), (0, 0, .30), .19, .135, orange, n=10); b.cyl((0, 0, .30), (0, 0, .48), .135, .09, white, n=10)
    b.cyl((0, 0, .48), (0, 0, .74), .09, .03, orange, n=10)
    done(b)
    b = Build("Crate")
    b.box((0, 0, .6), (1.12, 1.12, 1.12), wood)
    for s in (1, -1):
        for t in (1, -1):
            b.box((s * .55, t * .55, .6), (.14, .14, 1.2), wood2)
            b.box((s * .55, 0, .6 + t * .53), (.14, .98, .14), wood2)
            b.box((0, s * .55, .6 + t * .53), (.98, .14, .14), wood2)
    done(b)
    b = Build("Dumpster")
    b.hull8([(-1.1, -.6, .15), (1.1, -.6, .15), (1.1, .6, .15), (-1.1, .6, .15)],
            [(-1.25, -.75, 1.25), (1.25, -.75, 1.25), (1.25, .75, 1.25), (-1.25, .75, 1.25)], mat("Dumpster_Green", (.05, .16, .11), .2, .6))
    b.box((0, 0, 1.31), (2.55, 1.55, .1), dark)
    done(b)
    b = Build("Palm")
    b.cyl((0, 0, 0), (.25, .1, 3.4), .22, .16, bark, n=7, caps=False); b.cyl((.25, .1, 3.4), (.7, .2, 6.8), .16, .11, bark, n=7)
    for i in range(9):
        a = i * 2 * math.pi / 9
        c = Vector((.7, .2, 6.8)); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
        p = [c, c + d * 1.3 + Vector((0, 0, .55)), c + d * 2.5 + Vector((0, 0, .15)), c + d * 3.2 - Vector((0, 0, .9))]
        w = [.08, .42, .36, .02]
        for q in range(3):
            A = [p[q] - s * w[q], p[q] + s * w[q], p[q + 1] + s * w[q + 1], p[q + 1] - s * w[q + 1]]
            b.poly(A, leaf); b.poly(A[::-1], leaf)
    done(b)

    # --- docks, ramps, highway ---
    b = Build("Container")
    b.box((0, 0, 1.3), (2.44, 6.06, 2.6), cont)
    for i in range(9):
        f = -2.64 + i * .66
        for s in (1, -1):
            b.box((s * 1.24, f, 1.3), (.06, .3, 2.3), cont)
    for s in (1, -1):
        b.box((s * .3, 3.06, 1.3), (.05, .06, 2.4), steel)
    done(b)
    b = Build("Dock_Crane")
    cr = mat("Crane_Paint", (.62, .20, .04), .3, .5)
    for x in (-7, 7):
        for f in (-6, 6):
            b.beam((x, f, 0), (x, f, 26), 1, 1, cr, up=(0, 1, 0))
        b.beam((x, -6, 13), (x, 6, 13), .7, .7, cr); b.beam((x, -6, 25.5), (x, 6, 25.5), .9, .9, cr)
        b.beam((x, -6, 13), (x, 6, 25), .4, .4, cr)
    for x in (-1.6, 1.6):
        b.beam((x, -16, 26.5), (x, 30, 26.5), .8, 1.2, cr)
    for f in (-6, 6):
        b.beam((-7, f, 25.5), (7, f, 25.5), .9, .9, cr)
    b.beam((0, 0, 27), (0, 0, 38), .8, .8, cr, up=(0, 1, 0))
    b.beam((0, 0, 38), (0, 27, 27), .2, .2, steel); b.beam((0, 0, 38), (0, -15, 27), .2, .2, steel)
    b.box((0, -11, 28.5), (6, 7, 3.4), white); b.box((0, 4, 24.4), (2.4, 2.6, 2.4), glass); b.box((0, 0, 38.2), (.5, .5, .5), glow)
    done(b, smooth=20)

    def chevrons(b, w, L, h, n):
        zf = lambda f: (f + L / 2) / L * h + .015
        for i in range(n):
            f = -L / 2 + L * (i + .35) / n
            for s in (1, -1):
                q = [(0, f + .9), (0, f + 1.5), (s * w * .36, f + .6), (s * w * .36, f)]
                if s > 0: q = q[::-1]
                if max(p[1] for p in q) < L / 2:
                    b.poly([(x, y, zf(y)) for x, y in q], yellow)
    b = Build("Ramp_Jump")                                    # 8 x 12, 2.4 high, rises forward
    W, L, h = 4, 6, 2.4
    b.hull8([(-W, -L, 0), (W, -L, 0), (W, L, 0), (-W, L, 0)], [(-W, -L, .02), (W, -L, .02), (W, L, h), (-W, L, h)], concrete)
    chevrons(b, 8, 12, h, 4)
    for s in (1, -1):
        b.beam((s * 3.9, -5.8, .12), (s * 3.9, 5.95, h + .06), .16, .16, yellow)
    done(b, smooth=20)

    rail = lambda b, x0, f0, z0, x1, f1, z1: b.beam((x0, f0, z0), (x1, f1, z1), .35, .9, concrete)
    b = Build("Highway_Deck")                                 # 14 x 20 module, top at z = 0
    b.box((0, 0, -.6), (14, 20, 1.2), concrete, skip=("top",))
    b.poly([(-7, -10, 0), (7, -10, 0), (7, 10, 0), (-7, 10, 0)], asphalt, [(.0, 0), (1, 0), (1, 1), (.0, 1)])
    for s in (1, -1):
        rail(b, s * 6.8, -10, .45, s * 6.8, 10, .45); b.box((s * 6.8, 0, 1.0), (.12, 20, .08), steel)
        b.box((s * 6.6, 0, .45), (.04, 1.2, .14), amber)
    done(b, smooth=20)
    b = Build("Highway_Ramp")                                 # 14 x 60, rises 7 forward
    L, h = 60, 7
    b.hull8([(-7, -30, -.1), (7, -30, -.1), (7, 30, 0), (-7, 30, 0)], [(-7, -30, 0), (7, -30, 0), (7, 30, h), (-7, 30, h)], concrete, skip=("top",))
    for i in range(3):
        a, c = -30 + i * 20, -10 + i * 20
        za, zc = (a + 30) / 60 * h, (c + 30) / 60 * h
        b.poly([(-7, a, za), (7, a, za), (7, c, zc), (-7, c, zc)], asphalt, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for s in (1, -1):
        rail(b, s * 6.8, -26, .45 + 4 / 60 * h, s * 6.8, 30, h + .45)
        b.box((s * 6.8, -26.2, .7), (.5, .3, 1.4), yellow)
    done(b, smooth=20)
    b = Build("Highway_Pillar")                               # carries deck at 7 m
    for s in (1, -1):
        b.box((s * 5.6, 0, 2.7), (1.2, 1.2, 5.4), concrete)
        b.box((s * 5.6, 0, .5), (1.3, 1.3, .25), yellow)
    b.box((0, 0, 5.5), (13.4, 1.5, .6), concrete)
    done(b, smooth=20)
    export("city_props.glb")


if __name__ == "__main__":
    player_car()
    police_car()
    city_props()
    print("Done ->", OUT)
