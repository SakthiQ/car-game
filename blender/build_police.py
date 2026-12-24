"""
CAR GAME - one police vehicle per realm. Writes ../models/police_harbor.glb, police_scrap.glb, police_metro.glb
    python blender/build_police.py [harbor|scrap|metro ...]
Each file has the same part names as police_car.glb (Body, Details, Wheel_FL/FR/RL/RR, Light_Red, Light_Blue),
so the game can draw any of them the same way. Original designs, no real makes or brands.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "."
sys.path.append(HERE)
import build_assets as A
from mathutils import Vector
from build_assets import Build, mat, empty, reset, export, loft, cut_arches, add_bevel, shade, greenhouse, wheel, lettering


def block(b, m, z0, z1, bot, top, skip=()):
    """Tapered box. bot, top = (rear f, front f, rear half width, front half width)."""
    q = lambda r, z: [(-r[2], r[0], z), (r[2], r[0], z), (r[3], r[1], z), (-r[3], r[1], z)]
    b.hull8(q(bot, z0), q(top, z1), m, skip)


def side(b, s, x, pts, m):
    """Flat panel on one flank; pts = (f, z) going rearward along the bottom, then forward along the top."""
    P = [(s * x, f, z) for f, z in pts]
    b.poly(P if s < 0 else P[::-1], m)


def skin(shell, lift=.006):
    """Returns at(s, f, z): the point on flank s of the shell, so decals sit on the panel instead of floating."""
    def at(s, f, z, up=0):
        hit, co, _, _ = shell.ray_cast(Vector((s * 2, -f, z)), Vector((-s, 0, 0)))
        assert hit, (s, f, z)
        return (co.x + s * (lift + up), f, z)
    return at


def band(b, at, s, f0, f1, z0, z1, m, n=10, up=0):
    """A stripe or shut line that follows the flank."""
    for i in range(n):
        a, c = f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n
        P = [at(s, a, z0, up), at(s, c, z0, up), at(s, c, z1, up), at(s, a, z1, up)]
        b.poly(P if s < 0 else P[::-1], m)


def shut(b, at, s, f, z0, z1, m, n=5):
    for i in range(n):
        band(b, at, s, f - .007, f + .007, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, m, 1)


def name_on(b, word, h, place, m, rows=8):
    """Like lettering(), but sliced into rows so the letters bend with the panel."""
    k = h / 7
    adv = [max(q[2] for q in A.GLYPHS[c]) + 1.1 for c in word]
    x = -(sum(adv) - 1.1) / 2
    for c, a in zip(word, adv):
        for x0, y0, x1, y1 in A.GLYPHS[c]:
            n = max(1, round(rows * (y1 - y0) / 7))
            for i in range(n):
                p, q = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                b.poly([place((x + u) * k, v * k) for u, v in ((x0, p), (x0, q), (x1, q), (x1, p))], m)
        x += a


def police_mats():
    return dict(
        trim=mat("Trim_Dark", (.022, .023, .026), .2, .55), glass=mat("Glass_Tint", (.012, .016, .022), .85, .06),
        steel=mat("Steel", (.42, .43, .45), 1.0, .34), tyre=mat("Tyre", (.018, .018, .02), 0, .85),
        head=mat("Headlight", (.9, .95, 1), 0, .2, (.80, .90, 1), 5), tail=mat("TailLight", (.6, .01, .01), 0, .3, (1, .02, .015), 2.0),
        red=mat("LightRed", (.7, .01, .01), 0, .25, (1, .03, .03), 6), blue=mat("LightBlue", (.01, .05, .8), 0, .25, (.05, .20, 1), 6))


def lights(root, M, x, f, z, size):
    for n, s, m in (("Light_Red", 1, M["red"]), ("Light_Blue", -1, M["blue"])):
        l = Build(n)
        l.box((0, 0, 0), size, m, taper=.86)
        l.finish(root, (s * x, f, z), bevel=.012)


def wheels(root, M, R, width, axles, x, rim, disc, spokes):
    A.WHEEL_R = R
    for n, s, f in (("Wheel_FL", 1, axles[0]), ("Wheel_FR", -1, axles[0]), ("Wheel_RL", 1, axles[1]), ("Wheel_RR", -1, axles[1])):
        w = wheel(n, root, s * x, f, M["tyre"], rim, disc, spokes)
        for v in w.data.vertices:
            v.co.x *= width / .27
    A.WHEEL_R = .36


# ------------------------------------------------------- Harbor City: patrol cruiser, calls backup
def harbor():
    reset(); M = police_mats(); trim, steel = M["trim"], M["steel"]
    navy = mat("Paint_Navy", (.010, .030, .085), .45, .25, coat=1.0)
    wht = mat("Paint_White", (.80, .81, .82), .1, .28, coat=1.0)
    teal = mat("Stripe_Teal", (.01, .42, .46), .1, .35)
    root, axles = empty("PoliceHarbor"), (1.52, -1.46)
    st = [(2.50, .84, .40, .74, .78), (2.40, .92, .28, .82, .87), (2.0, .955, .24, .90, .95), (1.52, .975, .24, .94, .985),
          (.98, .96, .22, .955, 1.01), (0, .96, .22, .965, .985), (-.96, .965, .22, .975, .99), (-1.46, .98, .24, 1.0, 1.01),
          (-2.0, .965, .28, 1.0, 1.025), (-2.42, .93, .34, .98, 1.0), (-2.50, .89, .46, .92, .94)]
    b = Build("Body")
    pick = lambda f0, f1, j: trim if j == 11 else wht if f0 is not None and max(f0, f1) <= .99 and min(f0, f1) >= -.97 and j in (0, 1, 2, 3, 7, 8, 9, 10) else navy
    loft(b, st, pick); shell = b.finish(root, recalc=True)
    cut_arches(shell, axles, .455, trim); add_bevel(shell, .018); shade(shell, 32); at = skin(shell)

    d = Build("Details")
    greenhouse(d, (1.02, -1.90), (.32, -1.16), .98, 1.47, .83, .65, navy, M["glass"], roof_mat=wht, bpil=(-.30,), pillar=.08)
    # face: wide grille with a steel frame, tall lamps
    d.box((0, 2.47, .62), (1.02, .10, .22), trim)
    for z in (.545, .62, .695):
        d.box((0, 2.525, z), (.94, .015, .018), steel)
    d.box((0, 2.32, .29), (1.66, .38, .12), trim)
    for s in (1, -1):
        d.box((s * .70, 2.455, .68), (.33, .07, .17), trim)
        d.box((s * .70, 2.495, .715), (.27, .02, .05), M["head"]); d.box((s * .70, 2.495, .645), (.27, .02, .035), M["head"])
        # push bar
        d.beam((s * .34, 2.42, .34), (s * .34, 2.72, .36), .07, .07, trim)
        d.beam((s * .34, 2.72, .30), (s * .34, 2.69, .86), .08, .10, trim, up=(0, 1, 0))
        for z in (.45, .74):
            d.beam((s * .34, 2.71, z), (s * .80, 2.60, z), .06, .06, trim)
        d.beam((s * .80, 2.60, .42), (s * .80, 2.60, .77), .06, .06, trim, up=(0, 1, 0))
        # flanks
        d.box((s * .90, .03, .265), (.09, 2.06, .10), trim)
        d.box((s * .985, .84, 1.07), (.18, .12, .13), navy); d.beam((s * .84, .86, 1.0), (s * .95, .84, 1.05), .05, .03, trim)
        for f in (.12, -.74):
            d.box((s * .967, f, .86), (.025, .16, .024), trim)
        for f in (.84, -.28, -.955):
            shut(d, at, s, f, .36, .92, trim)
        band(d, at, s, -.94, .96, .43, .50, teal)
        d.cyl((s * .72, .98, 1.07), (s * .72, 1.10, 1.07), .06, .068, steel, n=10); d.cyl((s * .72, 1.09, 1.07), (s * .72, 1.106, 1.07), .055, .055, M["head"], n=10)
        # tail
        d.box((s * .74, -2.47, .80), (.30, .07, .24), trim); d.box((s * .74, -2.51, .80), (.24, .02, .19), M["tail"])
        d.cyl((s * .58, -2.28, .30), (s * .58, -2.54, .30), .05, .05, steel, n=8)
    d.box((0, -2.48, .54), (1.70, .12, .12), trim)
    d.box((0, -2.506, .80), (.98, .012, .16), wht)
    name_on(d, "POLICE", .20, lambda x, y: at(1, .28 - x, y + .575), navy)
    name_on(d, "POLICE", .20, lambda x, y: at(-1, x + .28, y + .575), navy)
    # the backup radio: a white dome and tall whip aerials on the rear of the roof
    d.cyl((0, -.98, 1.49), (0, -.98, 1.56), .20, .20, trim, n=16); d.cyl((0, -.98, 1.56), (0, -.98, 1.66), .19, .16, wht, n=16); d.cyl((0, -.98, 1.66), (0, -.98, 1.71), .16, .07, wht, n=16)
    for s in (1, -1):
        d.cyl((s * .55, -2.12, 1.02), (s * .55, -2.12, 1.09), .035, .025, trim, n=8)
        d.beam((s * .55, -2.12, 1.08), (s * .57, -2.40, 2.02), .016, .016, trim, up=(0, 1, 0))
    # light bar: full width, with a steel siren in the middle
    d.box((0, -.30, 1.528), (1.30, .30, .05), trim); d.box((0, -.30, 1.595), (.20, .25, .10), steel)
    d.finish(root, smooth=30)
    lights(root, M, .375, -.30, 1.61, (.52, .27, .115))
    wheels(root, M, .37, .28, axles, .84, steel, trim, 6)
    export("police_harbor.glb")


# ------------------------------------------------------- The Scrapyard: armoured truck, ramming
def scrap():
    reset(); M = police_mats(); trim, steel, glass = M["trim"], M["steel"], M["glass"]
    hull = mat("Armour_Olive", (.135, .125, .075), .35, .62)
    plate = mat("Armour_Plate", (.075, .072, .066), .7, .52)
    rust = mat("Rust", (.23, .075, .022), .35, .82)
    yel = mat("Hazard_Yellow", (.78, .40, .015), .1, .5)
    blk = mat("Hazard_Black", (.014, .014, .015), .1, .6)
    wht = mat("Stencil_White", (.66, .64, .58), 0, .7)
    root, axles = empty("PoliceScrap"), (1.72, -1.62)
    b = Build("Body")                                     # one closed lower hull, so the wheel wells cut cleanly
    block(b, hull, .50, 1.42, (-2.80, 2.42, 1.02, 1.00), (-2.80, 2.42, 1.10, 1.02))
    A.WHEEL_R = .54
    shell = b.finish(root, recalc=True); cut_arches(shell, axles, .66, trim)
    add_bevel(shell, .03); shade(shell, 30)

    d = Build("Details")
    # cab, sloped bonnet, armoured box
    block(d, hull, 1.41, 1.60, (1.12, 2.40, 1.00, .96), (1.12, 2.28, .98, .90))
    block(d, hull, 1.41, 2.20, (-.02, 1.22, 1.07, 1.01), (-.02, .84, .94, .90))
    block(d, hull, 1.41, 2.42, (-2.82, .04, 1.12, 1.12), (-2.72, -.06, .98, .98))
    block(d, plate, 2.41, 2.47, (-2.62, -.16, .90, .90), (-2.58, -.20, .86, .86))
    # windscreen: two slits behind a steel visor
    for s in (1, -1):
        d.hull8([(s * .44 - .36, 1.075, 1.70), (s * .44 + .36, 1.075, 1.70), (s * .44 + .36, 1.105, 1.70), (s * .44 - .36, 1.105, 1.70)],
                [(s * .43 - .34, .88, 2.09), (s * .43 + .34, .88, 2.09), (s * .43 + .34, .91, 2.09), (s * .43 - .34, .91, 2.09)], glass)
        for x in (.22, .44, .66):
            d.beam((s * x, 1.125, 1.68), (s * x, .925, 2.10), .035, .03, plate, up=(0, 1, .4))
    d.hull8([(-.92, .82, 2.13), (.92, .82, 2.13), (.90, 1.12, 2.10), (-.90, 1.12, 2.10)], [(-.92, .82, 2.19), (.92, .82, 2.19), (.90, 1.10, 2.13), (-.90, 1.10, 2.13)], plate)
    # the ram: a V plough of thick plate with hazard stripes and teeth
    for s in (1, -1):
        d.beam((s * .62, 2.30, .70), (s * .62, 2.92, .72), .16, .18, trim); d.beam((s * .62, 2.30, 1.12), (s * .62, 2.88, 1.02), .12, .12, trim)
        n = 5
        for i in range(n):
            x0, x1 = 1.22 * i / n, 1.22 * (i + 1) / n
            F = lambda x, z: 3.32 - x * .42 - (z - .30) * .16
            lo = [(s * x0, F(x0, .30) - .10, .30), (s * x1, F(x1, .30) - .10, .30), (s * x1, F(x1, .30), .30), (s * x0, F(x0, .30), .30)]
            hi = [(s * x0, F(x0, 1.16) - .10, 1.16), (s * x1, F(x1, 1.16) - .10, 1.16), (s * x1, F(x1, 1.16), 1.16), (s * x0, F(x0, 1.16), 1.16)]
            if s < 0: lo, hi = [lo[1], lo[0], lo[3], lo[2]], [hi[1], hi[0], hi[3], hi[2]]
            d.hull8(lo, hi, plate)
            G = lambda x, z: (s * x, F(x, z) + .012, z)      # slanted stripe on each segment
            a = (x1 - x0) * .5
            for k, m in ((0, yel), (1, blk)):
                P = [G(x0 + a * k, .72), G(x0 + a * (k + 1), .72), G(min(x0 + a * (k + 1) + .10, 1.22), 1.08), G(min(x0 + a * k + .10, 1.22), 1.08)]
                d.poly(P[::-1] if s > 0 else P, m)
            xm = (x0 + x1) / 2; f = F(xm, .36)
            d.cyl((s * xm, f - .05, .40), (s * xm, f + .20, .36), .075, .012, steel, n=6)
        d.beam((s * .02, 3.20, 1.18), (s * 1.22, 2.69, 1.18), .16, .07, steel)
        # lamps in cages, on the wings
        d.box((s * .74, 2.40, 1.27), (.34, .10, .24), trim); d.cyl((s * .74, 2.44, 1.27), (s * .74, 2.475, 1.27), .095, .09, M["head"], n=12)
        for x in (-.05, .05):
            d.beam((s * .74 + x, 2.49, 1.15), (s * .74 + x, 2.49, 1.39), .02, .02, steel, up=(0, 1, 0))
        # arch flares
        for f in axles:
            for a0, a1 in ((-1.35, -.62), (-.62, .62), (.62, 1.35)):
                p = lambda a: (s * 1.10, f + math.sin(a) * .72, .56 + math.cos(a) * .72)
                d.beam(p(a0), p(a1), .07, .20, plate, up=(s, 0, 0))
        # cab side: door, slit window, step
        d.hull8([(s * 1.02 - .03, .18, 1.68), (s * 1.02 + .03, .18, 1.68), (s * 1.00 + .03, .82, 1.68), (s * 1.00 - .03, .82, 1.68)],
                [(s * .965 - .03, .18, 2.02), (s * .965 + .03, .18, 2.02), (s * .95 + .03, .66, 2.02), (s * .95 - .03, .66, 2.02)], glass)
        d.box((s * 1.09, .52, 1.12), (.05, .82, .50), plate); d.box((s * 1.125, .24, 1.26), (.03, .16, .035), steel)
        d.box((s * 1.06, .05, .50), (.26, 1.90, .07), trim)
        d.box((s * 1.20, 1.02, 1.86), (.10, .10, .32), trim); d.beam((s * .98, 1.0, 1.80), (s * 1.18, 1.02, 1.82), .04, .04, trim)
        # bolted-on scrap plates and gun-slit windows on the box
        side(d, s, 1.118, [(-.10, 1.02), (-.92, 1.02), (-.92, 1.40), (-.10, 1.40)], rust)
        for f0, f1, m in ((-.14, -.98, plate), (-1.06, -1.86, rust), (-1.94, -2.66, plate)):
            x0, x1 = 1.125, 1.035
            lo = [(s * x0 - .02, f1, 1.50), (s * x0 + .02, f1, 1.50), (s * x0 + .02, f0, 1.50), (s * x0 - .02, f0, 1.50)]
            hi = [(s * x1 - .02, f1, 2.02), (s * x1 + .02, f1, 2.02), (s * x1 + .02, f0, 2.02), (s * x1 - .02, f0, 2.02)]
            d.hull8(lo, hi, m)
            for f in (f0 - .07, f1 + .07):
                for z, x in ((1.56, 1.137), (1.96, 1.066)):
                    d.cyl((s * x, f, z), (s * (x + .022), f, z), .026, .02, steel, n=6)
            d.box((s * 1.022, (f0 + f1) / 2, 2.14), (.06, .46, .10), glass)
        # exhaust stacks behind the cab
        d.cyl((s * .99, -.02, 1.55), (s * .99, -.02, 2.72), .075, .075, rust, n=10); d.cyl((s * .99, -.02, 2.72), (s * .99, -.10, 2.88), .078, .07, trim, n=10)
        d.box((s * .92, -2.83, 1.10), (.16, .05, .30), trim); d.box((s * .92, -2.86, 1.10), (.11, .02, .24), M["tail"])
    # grille
    d.box((0, 2.42, 1.16), (.98, .08, .42), trim)
    for i in range(7):
        d.box((-.42 + .14 * i, 2.47, 1.16), (.05, .04, .40), steel)
    # tail: double doors, bumper, ladder
    d.box((0, -2.86, .66), (2.16, .16, .22), plate)
    for s in (1, -1):
        d.hull8([(s * .39 - .36, -2.86, 1.46), (s * .39 + .36, -2.86, 1.46), (s * .39 + .36, -2.78, 1.46), (s * .39 - .36, -2.78, 1.46)],
                [(s * .38 - .34, -2.775, 2.28), (s * .38 + .34, -2.775, 2.28), (s * .38 + .34, -2.70, 2.28), (s * .38 - .34, -2.70, 2.28)], plate)
        d.box((s * .10, -2.86, 1.80), (.04, .05, .30), steel)
    # stencilled name, roof bar, spare wheel
    lettering(d, "POLICE", .27, lambda x, y: (1.150 - (y + .06) * .173, -(x + 1.40), y + 1.62), wht)
    lettering(d, "POLICE", .27, lambda x, y: (-(1.150 - (y + .06) * .173), x - 1.40, y + 1.62), wht)
    d.cyl((0, -1.55, 2.46), (0, -1.55, 2.68), .50, .50, M["tyre"], n=18); d.cyl((0, -1.55, 2.68), (0, -1.55, 2.70), .27, .25, rust, n=12)
    d.box((0, .42, 2.225), (1.50, .30, .06), trim); d.box((0, .42, 2.30), (.18, .26, .12), steel)
    for x in (-.60, -.20, .20, .60):
        d.box((x, -.16, 2.55), (.22, .10, .16), trim); d.box((x, -.10, 2.55), (.17, .03, .11), M["head"])
    d.finish(root, smooth=30)
    lights(root, M, .42, .42, 2.32, (.58, .28, .14))
    wheels(root, M, .54, .40, axles, .93, plate, rust, 6)
    export("police_scrap.glb")


# ------------------------------------------------------- Old Metro: interceptor, drops spike strips
def metro():
    reset(); M = police_mats(); trim, steel = M["trim"], M["steel"]
    gra = mat("Paint_Graphite", (.060, .066, .078), .75, .27, coat=1.0)
    blk = mat("Paint_Black", (.012, .013, .016), .45, .25, coat=1.0)
    wht = mat("Paint_White", (.80, .81, .82), .1, .28, coat=1.0)
    acid = mat("Stripe_Acid", (.62, .80, .02), .1, .4, (.55, .75, .02), .35)
    root, axles = empty("PoliceMetro"), (1.46, -1.36)
    st = [(2.46, .74, .24, .44, .47), (2.30, .90, .18, .54, .57), (1.98, .97, .16, .74, .70), (1.72, .995, .16, .85, .77), (1.46, 1.0, .16, .88, .80), (1.18, .99, .16, .86, .81),
          (.90, .97, .16, .76, .80), (.0, .94, .16, .78, .82), (-.75, .98, .16, .84, .86), (-1.36, 1.03, .18, .92, .905),
          (-1.90, 1.01, .24, .93, .93), (-2.24, .97, .34, .92, .93), (-2.32, .93, .44, .88, .90)]
    b = Build("Body")
    top = loft(b, st, lambda f0, f1, j: trim if j == 11 else wht if f0 is not None and max(f0, f1) <= .91 and min(f0, f1) >= -.76 and j in (1, 2, 8, 9) else gra)
    shell = b.finish(root, recalc=True); cut_arches(shell, axles, .415, trim); add_bevel(shell, .016); shade(shell, 32); at = skin(shell)

    d = Build("Details")
    greenhouse(d, (1.12, -1.62), (.10, -.66), .775, 1.145, .78, .56, gra, M["glass"], roof_mat=blk, sail=.34, pillar=.06)
    # nose: blade splitter, slim lamps, big intakes
    block(d, trim, .13, .17, (1.95, 2.60, .98, .70), (1.95, 2.56, .97, .68))
    d.box((0, 2.42, .33), (.70, .12, .13), trim)
    for s in (1, -1):
        d.hull8([(s * .70 - .22, 2.24, .44), (s * .70 + .20, 2.10, .44), (s * .70 + .17, 2.335, .44), (s * .70 - .22, 2.455, .44)] if s > 0 else
                [(s * .70 - .20, 2.10, .44), (s * .70 + .22, 2.24, .44), (s * .70 + .22, 2.455, .44), (s * .70 - .17, 2.335, .44)],
                [(s * .70 - .22, 2.20, .56), (s * .70 + .20, 2.06, .60), (s * .70 + .17, 2.24, .575), (s * .70 - .22, 2.39, .535)] if s > 0 else
                [(s * .70 - .20, 2.06, .60), (s * .70 + .22, 2.20, .56), (s * .70 + .22, 2.39, .535), (s * .70 - .17, 2.24, .575)], trim)
        d.beam((s * .49, 2.452, .50), (s * .87, 2.325, .525), .04, .035, M["head"])
        d.box((s * .60, 2.36, .30), (.30, .14, .12), trim)
        # side: skirts, intake, mirrors, acid flash
        d.box((s * .93, .04, .20), (.14, 1.96, .09), trim)
        d.hull8([(s * .965 - .03, -.92, .46), (s * .965 + .03, -.92, .46), (s * .955 + .02, -.40, .52), (s * .955 - .03, -.40, .52)],
                [(s * .955 - .03, -.92, .76), (s * .955 + .035, -.92, .76), (s * .95 + .012, -.40, .66), (s * .95 - .03, -.40, .66)], trim)
        d.box((s * .98, .78, .90), (.17, .13, .08), blk); d.beam((s * .80, .80, .82), (s * .92, .78, .88), .04, .025, trim)
        shut(d, at, s, .76, .34, .72, trim); shut(d, at, s, -.34, .34, .74, trim)
        band(d, at, s, -.72, .88, .285, .33, acid)
        # hood vents and stripe
        for f in (1.30, 1.42, 1.54):                         # hood louvres that hug the panel
            def on(x, g):
                hit, co, _, _ = shell.ray_cast(Vector((x, -g, 2)), Vector((0, 0, -1)))
                return (x, g, co.z + .008)
            for i in range(6):
                x0, x1 = s * .46 - .13 + .26 * i / 6, s * .46 - .13 + .26 * (i + 1) / 6
                d.poly([on(x0, f), on(x1, f), on(x1, f + .06), on(x0, f + .06)], trim)
        for i in range(14):
            f0, f1 = 1.14 + 1.12 * i / 14, 1.14 + 1.12 * (i + 1) / 14
            z0, z1 = top(f0, .1) + .012, top(f1, .1) + .012
            d.poly([(s * .10 - .03, f0, z0), (s * .10 + .03, f0, z0), (s * .10 + .03, f1, z1), (s * .10 - .03, f1, z1)], acid)
        # wing uprights, tail lamps, pipes
        d.beam((s * .62, -1.98, .92), (s * .62, -2.16, 1.18), .035, .20, trim, up=(0, 1, 0))
        d.box((s * .52, -2.335, .78), (.74, .02, .045), M["tail"])
        d.cyl((s * .78, -2.1, .34), (s * .78, -2.40, .34), .06, .065, steel, n=10)
    d.box((0, -2.315, .78), (1.82, .03, .11), trim)
    block(d, blk, 1.17, 1.21, (-2.42, -2.04, .96, .96), (-2.44, -2.06, .96, .96))
    for s in (1, -1):
        d.box((s * .965, -2.22, 1.16), (.025, .44, .18), blk)
    # the spike dispenser: a drum of steel teeth in an open box under the tail
    d.box((0, -2.30, .52), (1.24, .26, .06), trim); d.box((0, -2.22, .40), (1.24, .10, .22), trim)
    d.box((0, -2.445, .52), (1.24, .03, .05), acid)
    for s in (1, -1):
        d.box((s * .62, -2.32, .40), (.05, .26, .28), trim)
    d.cyl((-.59, -2.36, .39), (.59, -2.36, .39), .062, .062, steel, n=10)
    for i in range(9):
        for a in (0, 1.57, 3.14, 4.71):
            a += i * .5; x = -.52 + .13 * i; u = (math.sin(a), math.cos(a))
            d.cyl((x, -2.36 + u[0] * .05, .39 + u[1] * .05), (x, -2.36 + u[0] * .125, .39 + u[1] * .125), .020, .003, steel, n=4)
    d.box((0, -2.18, .24), (1.40, .34, .05), trim)
    for x in (-.45, -.15, .15, .45):
        d.box((x, -2.24, .21), (.025, .36, .12), trim)
    name_on(d, "POLICE", .165, lambda x, y: at(1, .21 - x, y + .43), blk)
    name_on(d, "POLICE", .165, lambda x, y: at(-1, x + .21, y + .43), blk)
    d.box((0, -.24, 1.192), (1.02, .17, .03), trim)
    d.finish(root, smooth=30)
    lights(root, M, .255, -.24, 1.225, (.48, .15, .05))
    wheels(root, M, .36, .30, axles, .87, steel, acid, 10)
    export("police_metro.glb")


if __name__ == "__main__":
    for k in sys.argv[1:] or ("harbor", "scrap", "metro"):
        globals()[k]()
