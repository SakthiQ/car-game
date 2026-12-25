"""
CAR GAME - one police vehicle per realm. Writes ../models/police_<name>.glb
    python blender/build_police.py [harbor|scrap|metro|dune|ember|frost|neon|maw|citadel ...]
    then: npm run compress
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


# ---- helpers for the open-frame vehicles
def tube(b, pts, r, m, n=6, caps=True):
    for p, q in zip(pts, pts[1:]):
        b.cyl(p, q, r, r, m, n=n, caps=caps)


def ring(b, c, R, r, m, axis="f", n=16):
    """A hoop of round tube. axis: the direction it faces."""
    P = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n; u, v = math.cos(a) * R, math.sin(a) * R
        P.append({"f": (c[0] + u, c[1], c[2] + v), "z": (c[0] + u, c[1] + v, c[2]), "x": (c[0], c[1] + u, c[2] + v)}[axis])
    tube(b, P, r, m, 4, caps=False)


def flares(d, s, x, axles, z, R, w, m):
    for f in axles:
        for a0, a1 in ((-1.35, -.62), (-.62, .62), (.62, 1.35)):
            p = lambda a: (s * x, f + math.sin(a) * R, z + math.cos(a) * R)
            d.beam(p(a0), p(a1), .06, w, m, up=(s, 0, 0))


def name_flat(d, x, f, z, h, m, lean=0.0):
    lettering(d, "POLICE", h, lambda u, v: (x - v * lean, f - u, z + v), m)
    lettering(d, "POLICE", h, lambda u, v: (-(x - v * lean), f + u, z + v), m)


# ------------------------------------------------------- Dune Sea: buggy, raises a sandstorm
def dune():
    reset(); M = police_mats(); trim, steel = M["trim"], M["steel"]
    sand = mat("Paint_Sand", (.62, .40, .17), .1, .5); wht = mat("Paint_White", (.80, .79, .74), .1, .4)
    turq = mat("Stripe_Turquoise", (.01, .40, .42), .1, .4); cage = mat("Cage", (.05, .052, .055), .6, .4)
    root, axles = empty("PoliceDune"), (1.42, -1.22)
    b = Build("Body")
    block(b, sand, .40, .80, (-1.05, 1.02, .60, .56), (-1.05, .98, .70, .62))
    shell = b.finish(root, recalc=True); add_bevel(shell, .03); shade(shell, 30)
    d = Build("Details")
    block(d, sand, .46, .84, (1.00, 2.12, .54, .30), (.98, 1.98, .60, .22))                    # wedge nose
    d.poly([(-.13, 1.02, .852), (.13, 1.02, .852), (.09, 1.96, .852), (-.09, 1.96, .852)][::1], turq)
    block(d, trim, .34, .42, (-1.5, 2.02, .56, .28), (-1.5, 2.05, .58, .30))                    # skid plate
    block(d, trim, .80, .86, (-.55, .55, .56, .52), (-.55, .55, .50, .46))
    for s in (1, -1):
        # side pods, seats
        d.hull8(*[[(s * .84 - .16, -.62, z), (s * .84 + .16, -.62, z), (s * .84 + .16, .62, z), (s * .84 - .16, .62, z)] for z in (.44, .74)], sand)
        d.box((s * .30, -.42, .98), (.42, .14, .56), trim); d.box((s * .30, -.18, .84), (.42, .46, .12), trim)
        # cage
        a, c, e, g = (s * .60, .92, .82), (s * .50, .30, 1.58), (s * .50, -.62, 1.62), (s * .58, -1.42, .86)
        tube(d, [a, c, e, g], .034, cage, 8); tube(d, [(s * .64, -.60, .76), e], .034, cage, 8)
        tube(d, [(s * .62, .30, .78), (s * .56, -.55, 1.18)], .026, cage)
        # arms, springs, mud flaps over the front wheels
        for f, x in ((axles[0], .30), (axles[1], .46)):
            for df in (-.20, .20):
                tube(d, [(s * x, f + df, .50), (s * .82, f, .44)], .028, steel)
            tube(d, [(s * .72, f, .50), (s * .42, f - .06, 1.04)], .055, turq, 8)
        d.box((s * .90, axles[0] - .06, .92), (.30, .62, .035), sand); tube(d, [(s * .60, 1.2, .74), (s * .88, 1.36, .90)], .022, cage)
        d.box((s * .92, axles[1] - .04, 1.06), (.36, .74, .035), sand); tube(d, [(s * .60, -.96, .74), (s * .90, -1.16, 1.04)], .022, cage)
        d.cyl((s * .20, 2.02, .70), (s * .20, 2.12, .69), .085, .085, trim, n=10); d.cyl((s * .20, 2.11, .69), (s * .20, 2.135, .69), .07, .065, M["head"], n=10)
        d.box((s * .46, -1.80, .80), (.16, .05, .10), M["tail"])
        # sand hoppers feeding the fan
        d.cyl((s * .46, -1.20, .86), (s * .46, -1.20, 1.30), .17, .20, wht, n=12); d.cyl((s * .46, -1.20, 1.30), (s * .46, -1.20, 1.36), .20, .12, trim, n=12)
    for f, z in ((.30, 1.58), (-.62, 1.62)):
        tube(d, [(-.50, f, z), (.50, f, z)], .034, cage, 8)
    tube(d, [(-.50, -.62, 1.62), (.58, -1.42, .86)], .024, cage); tube(d, [(.30, .88, .84), (-.30, .88, .84)], .03, cage)
    block(d, wht, 1.63, 1.67, (-.60, .30, .52, .52), (-.58, .27, .50, .50))                      # roof panel
    d.box((0, -1.02, .84), (.62, .64, .36), trim); d.box((0, -1.02, 1.06), (.44, .46, .10), steel)     # engine
    # the sand fan
    c = (0, -1.70, 1.10); ring(d, c, .56, .05, cage, n=20); ring(d, (0, -1.60, 1.10), .56, .03, turq, n=20)
    d.cyl((0, -1.58, 1.10), (0, -1.78, 1.10), .12, .09, steel, n=10)
    for i in range(7):
        a = 2 * math.pi * i / 7; u = (math.cos(a), math.sin(a))
        d.beam((u[0] * .10, -1.68, 1.10 + u[1] * .10), (u[0] * .50, -1.68, 1.10 + u[1] * .50), .15, .02, steel, up=(-u[1] * .5, 1, u[0] * .5))
    for x in (-.3, 0, .3):
        h = math.sqrt(.54 ** 2 - x * x); tube(d, [(x, -1.76, 1.10 - h), (x, -1.76, 1.10 + h)], .012, cage, 4)
    tube(d, [(-.40, -1.42, .70), (-.40, -1.70, .74)], .035, cage); tube(d, [(.40, -1.42, .70), (.40, -1.70, .74)], .035, cage)
    for x in (-.36, -.12, .12, .36):
        d.cyl((x, .30, 1.73), (x, .38, 1.73), .075, .08, trim, n=10); d.cyl((x, .375, 1.73), (x, .39, 1.73), .065, .06, M["head"], n=10)
    d.box((0, -.20, 1.69), (1.0, .22, .04), trim)
    name_flat(d, 1.006, .0, .505, .17, trim)
    d.finish(root, smooth=30)
    lights(root, M, .26, -.20, 1.755, (.42, .20, .09))
    wheels(root, M, .46, .36, axles, .98, steel, turq, 6)
    export("police_dune.glb")


# ------------------------------------------------------- Emberfall: fire truck, leaves burning trails
def ember():
    reset(); M = police_mats(); trim, steel, glass = M["trim"], M["steel"], M["glass"]
    red = mat("Paint_Fire", (.50, .018, .012), .2, .3, coat=1.0); wht = mat("Paint_White", (.80, .80, .78), .1, .35)
    hot = mat("Burner_Glow", (1, .30, .02), 0, .4, (1, .28, .02), 5); yel = mat("Stripe_Yellow", (.82, .55, .02), .1, .4)
    root, axles = empty("PoliceEmber"), (1.86, -1.60)
    b = Build("Body")
    block(b, red, .46, 1.28, (-2.90, 2.92, 1.08, 1.06), (-2.90, 2.92, 1.10, 1.08))
    A.WHEEL_R = .50; shell = b.finish(root, recalc=True); cut_arches(shell, axles, .62, trim); add_bevel(shell, .03); shade(shell, 30)
    d = Build("Details")
    # cab over the engine, big windscreen
    block(d, glass, 1.27, 2.02, (1.02, 2.90, 1.06, 1.04), (1.06, 2.66, .98, .94))
    block(d, wht, 2.01, 2.12, (.98, 2.74, 1.02, .98), (1.02, 2.68, .96, .92))
    for s in (1, -1):
        for f, g in ((2.90, 2.66), (1.90, 1.86), (1.02, 1.06)):
            d.beam((s * 1.055, f, 1.26), (s * .965, g, 2.04), .11, .06, red, up=(s, 0, .2))
        d.box((s * 1.09, 1.46, 1.05), (.03, .72, .035), steel); d.box((s * 1.10, 1.66, 1.16), (.03, .16, .03), steel)
        d.box((s * 1.20, 2.72, 1.72), (.10, .10, .34), trim); d.beam((s * 1.0, 2.70, 1.80), (s * 1.18, 2.72, 1.80), .04, .04, trim)
        d.cyl((s * .78, 2.90, .84), (s * .78, 2.965, .84), .13, .12, steel, n=12); d.cyl((s * .78, 2.95, .84), (s * .78, 2.98, .84), .10, .09, M["head"], n=12)
        # lockers with roller shutters, stripe, steps
        d.box((s * 1.075, -.95, 1.66), (.05, 3.60, .72), red)
        for f in (-.02, -1.02, -2.06):
            d.box((s * 1.105, f, 1.66), (.03, .84, .56), steel)
            for z in (1.50, 1.60, 1.70, 1.80):
                d.box((s * 1.122, f, z), (.01, .84, .014), trim)
        d.box((s * 1.098, .02, .98), (.02, 1.50, .10), yel); d.box((s * 1.105, -2.55, .98), (.02, .58, .10), yel)
        flares(d, s, 1.09, axles, .52, .67, .16, trim)
        d.box((s * 1.02, .14, .42), (.22, 2.0, .07), trim)
        d.box((s * .94, -2.93, 1.02), (.18, .05, .34), trim); d.box((s * .94, -2.96, 1.02), (.12, .02, .28), M["tail"])
        # the burners: two glowing nozzles behind the rear wheels
        d.box((s * .74, -2.98, .50), (.30, .26, .26), trim); d.cyl((s * .74, -3.02, .48), (s * .74, -3.26, .34), .10, .15, steel, n=12); d.cyl((s * .74, -3.20, .375), (s * .74, -3.262, .34), .12, .135, hot, n=12)
        tube(d, [(s * .74, -2.95, .62), (s * .74, -2.95, 1.20), (s * .40, -2.95, 1.40)], .035, steel)
        # ladder rails
        d.box((s * .34, -.72, 2.30), (.06, 4.10, .10), steel)
    block(d, red, 1.27, 2.06, (-2.88, .98, 1.05, 1.05), (-2.88, .98, 1.05, 1.05)); block(d, trim, 2.05, 2.09, (-2.80, .90, .98, .98), (-2.80, .90, .98, .98))
    for i in range(13):
        d.box((0, -2.62 + .32 * i, 2.30), (.64, .05, .05), steel)
    for f in (-2.3, .5):
        d.box((0, f, 2.17), (1.0, .12, .16), trim)
    # water cannon turned fuel cannon
    d.cyl((0, .55, 2.36), (0, .55, 2.52), .18, .15, trim, n=12); d.cyl((0, .42, 2.58), (0, 1.50, 2.70), .075, .055, steel, n=10); d.cyl((0, 1.46, 2.695), (0, 1.60, 2.71), .085, .09, hot, n=10)
    d.cyl((-.62, -2.2, 2.30), (-.62, -1.0, 2.30), .20, .20, wht, n=14); d.cyl((.62, -2.2, 2.30), (.62, -1.0, 2.30), .20, .20, wht, n=14)
    d.box((0, 2.95, .86), (1.02, .07, .40), trim)
    for z in (.74, .86, .98):
        d.box((0, 2.995, z), (.92, .02, .035), steel)
    d.box((0, 3.0, .54), (2.12, .20, .22), wht); d.box((0, -2.94, .66), (2.1, .10, .14), wht)
    d.box((0, -2.915, 1.60), (1.10, .05, .80), steel)
    for z in (1.36, 1.50, 1.64, 1.78):
        d.box((0, -2.945, z), (1.10, .012, .016), trim)
    name_flat(d, 1.106, .12, .62, .25, wht)
    d.box((0, 1.90, 2.15), (1.60, .30, .06), trim); d.box((0, 1.90, 2.23), (.20, .26, .12), steel)
    d.finish(root, smooth=30)
    lights(root, M, .46, 1.90, 2.25, (.62, .28, .15))
    wheels(root, M, .50, .34, axles, .94, steel, red, 8)
    export("police_ember.glb")


# ------------------------------------------------------- Frosthold: snow crawler, ices the road
def frost():
    reset(); M = police_mats(); trim, steel, glass = M["trim"], M["steel"], M["glass"]
    org = mat("Paint_Orange", (.80, .20, .012), .2, .35, coat=.6); wht = mat("Paint_White", (.82, .84, .86), .1, .35)
    rub = mat("Track", (.022, .022, .025), 0, .9); ice = mat("Ice_Glow", (.35, .80, 1), .1, .15, (.30, .75, 1), 2.2)
    root, axles = empty("PoliceFrost"), (1.24, -1.24)
    b = Build("Body")
    block(b, org, .52, 1.10, (-1.95, 1.90, .66, .64), (-1.98, 1.72, .78, .70))
    shell = b.finish(root, recalc=True); add_bevel(shell, .04); shade(shell, 30)
    d = Build("Details")
    # tall cab
    block(d, glass, 1.09, 1.86, (-.20, 1.42, .92, .84), (-.10, 1.00, .84, .74)); block(d, wht, 1.85, 1.97, (-.24, 1.14, .92, .82), (-.20, 1.06, .84, .74))
    for s in (1, -1):
        for f, g, x0, x1 in ((1.42, 1.00, .845, .745), (.62, .50, .885, .80), (-.20, -.10, .925, .845)):
            d.beam((s * x0, f, 1.08), (s * x1, g, 1.88), .10, .06, wht, up=(s, 0, .2))
        d.box((s * .86, .22, 1.02), (.18, 2.3, .16), org)
        # tracks: belt, cleats, frame
        x, R, L = s * .98, .46, 1.24; prof = [(L * k + math.sin(a) * (R + .04), R + .02 + math.cos(a) * (R + .02)) for k, a in [(1, .0), (1, .52), (1, 1.05), (1, 1.57), (1, 2.09), (1, 2.62), (1, 3.14), (-1, 3.14), (-1, 3.67), (-1, 4.19), (-1, 4.71), (-1, 5.24), (-1, 5.76), (-1, 6.283)]]
        P = prof + [prof[0]]
        for (f0, z0), (f1, z1) in zip(P, P[1:]):
            n = max(1, round(math.hypot(f1 - f0, z1 - z0) / .24)); nx = (z1 - z0, f0 - f1); q = math.hypot(*nx); nx = (nx[0] / q, nx[1] / q)
            d.beam((x, f0, z0), (x, f1, z1), .46, .045, rub, up=(0, nx[0], nx[1]))
            for i in range(n):
                t = (i + .5) / n; f, z = f0 + (f1 - f0) * t, z0 + (z1 - z0) * t
                if z > .05 or abs(f) < L + .1: d.beam((x - .23, f + nx[0] * -.03, max(z + nx[1] * -.03, .02)), (x + .23, f + nx[0] * -.03, max(z + nx[1] * -.03, .02)), .05, .04, steel, up=(0, nx[0], nx[1]))
        d.box((s * .80, 0, .50), (.10, 2.30, .16), trim)
        for f in (-.62, 0, .62):
            d.cyl((s * .84, f, .27), (s * 1.17, f, .27), .20, .20, trim, n=12); d.cyl((s * 1.165, f, .27), (s * 1.185, f, .27), .13, .11, org, n=10)
        d.box((s * .99, 0, 1.01), (.54, 3.36, .045), org)
        d.box((s * .99, 1.74, .93), (.54, .05, .20), org); d.box((s * .99, -1.74, .93), (.54, .05, .20), org)
        d.cyl((s * .44, 1.80, .88), (s * .44, 1.87, .87), .12, .12, trim, n=12); d.cyl((s * .44, 1.865, .87), (s * .44, 1.885, .87), .095, .09, M["head"], n=12)
        d.box((s * .56, -2.0, .92), (.20, .04, .12), M["tail"])
        d.box((s * .98, 1.06, 1.60), (.09, .09, .28), trim); d.beam((s * .80, 1.04, 1.62), (s * .96, 1.06, 1.62), .035, .035, trim)
    # snow blade
    for s in (1, -1):
        tube(d, [(s * .46, 1.80, .60), (s * .46, 2.28, .42)], .06, trim)
        lo = [(0, 2.40, .10), (s * 1.18, 2.18, .10), (s * 1.18, 2.26, .10), (0, 2.48, .10)]; hi = [(0, 2.34, .74), (s * 1.18, 2.10, .74), (s * 1.18, 2.20, .74), (0, 2.44, .74)]
        if s < 0: lo, hi = [lo[1], lo[0], lo[3], lo[2]], [hi[1], hi[0], hi[3], hi[2]]
        d.hull8(lo, hi, org)
        d.beam((0, 2.44, .115), (s * 1.18, 2.22, .115), .12, .07, steel)
    # ice tank and the sprayer bar at the back
    d.box((0, -1.14, 1.16), (1.50, 1.60, .12), trim)
    d.cyl((0, -1.86, 1.56), (0, -.34, 1.56), .40, .40, wht, n=16); d.cyl((0, -1.96, 1.56), (0, -1.86, 1.56), .24, .40, wht, n=16)
    for f in (-1.62, -1.10, -.58):
        ring(d, (0, f, 1.56), .405, .03, ice, n=16)
    tube(d, [(0, -1.94, 1.50), (0, -2.24, 1.10), (0, -2.24, .42)], .06, steel, 8); d.cyl((-1.05, -2.24, .40), (1.05, -2.24, .40), .06, .06, steel, n=8)
    for i in range(7):
        x = -.96 + .32 * i; d.cyl((x, -2.24, .38), (x, -2.30, .24), .035, .06, ice, n=8)
    for x in (-.45, -.15, .15, .45):
        d.box((x, 1.04, 2.05), (.22, .12, .14), trim); d.box((x, 1.105, 2.05), (.17, .02, .10), M["head"])
    d.beam((-.62, -.10, 1.94), (-.66, -.34, 2.86), .018, .018, trim, up=(0, 1, 0))
    for s in (1, -1):
        d.box((s * .77, -1.12, 1.36), (.03, 1.24, .30), wht)
    name_flat(d, .79, -1.12, 1.275, .17, org)
    d.box((0, .36, 1.99), (1.26, .28, .05), trim); d.box((0, .36, 2.05), (.18, .24, .10), steel)
    d.finish(root, smooth=30)
    lights(root, M, .37, .36, 2.07, (.50, .26, .12))
    wheels(root, M, .44, .34, axles, 1.02, org, trim, 6)
    export("police_frost.glb")


# ------------------------------------------------------- Neon Ward: riderless electric bike, drains nitro
def neon():
    reset(); M = police_mats(); trim, steel = M["trim"], M["steel"]
    blk = mat("Paint_Black", (.014, .014, .022), .6, .22, coat=1.0); wht = mat("Paint_White", (.80, .81, .84), .2, .25, coat=1.0)
    pink = mat("Neon_Pink", (1, .05, .45), 0, .3, (1, .04, .42), 5); cy = mat("Neon_Cyan", (.05, .8, 1), 0, .3, (.04, .75, 1), 5)
    root, axles = empty("PoliceNeon"), (.98, -.92)
    st = [(.98, .10, .78, .92, .96), (.72, .20, .60, .90, 1.04), (.36, .27, .42, .86, 1.12), (0, .27, .34, .80, 1.06), (-.34, .24, .36, .78, .92), (-.72, .20, .60, .90, 1.0), (-1.16, .12, .86, .98, 1.10), (-1.36, .06, .98, 1.04, 1.12)]
    b = Build("Body")
    loft(b, st, lambda f0, f1, j: trim if j == 11 else wht if f0 is not None and max(f0, f1) <= .37 and min(f0, f1) >= -.35 and j in (1, 2, 8, 9) else blk)
    shell = b.finish(root, recalc=True); add_bevel(shell, .012); shade(shell, 40); at = skin(shell)
    d = Build("Details")
    # front fairing with a visor where a rider would look out: this one drives itself
    d.hull8([(-.24, .60, .98), (.24, .60, .98), (.13, 1.14, .86), (-.13, 1.14, .86)], [(-.19, .34, 1.40), (.19, .34, 1.40), (.12, .60, 1.34), (-.12, .60, 1.34)], blk)
    d.hull8([(-.15, .985, 1.02), (.15, .985, 1.02), (.14, 1.02, 1.01), (-.14, 1.02, 1.01)], [(-.13, .66, 1.31), (.13, .66, 1.31), (.12, .69, 1.32), (-.12, .69, 1.32)], M["glass"])
    d.box((0, 1.135, .92), (.20, .03, .035), M["head"])
    for s in (1, -1):
        # fork blades and swing arm
        d.beam((s * .13, .70, .98), (s * .25, axles[0], .44), .10, .05, steel, up=(s, 0, 0)); d.cyl((s * .22, axles[0], .44), (s * .285, axles[0], .44), .08, .06, steel, n=10)
        d.beam((s * .18, -.10, .48), (s * .25, axles[1], .44), .12, .05, steel, up=(0, 0, 1)); d.cyl((s * .22, axles[1], .44), (s * .285, axles[1], .44), .08, .06, steel, n=10)
        # neon lines along the flank
        for f0, f1, z0, z1, m in ((.34, .10, .70, .60, pink), (.10, -.40, .60, .60, pink), (-.40, -1.10, .62, .99, pink)):
            p, q = at(s, f0, z0), at(s, f1, z1); d.beam((p[0], f0, z0), (q[0], f1, z1), .03, .03, m, up=(s, 0, 0))
        # drain arms with coils, folded forward
        d.beam((s * .22, .30, .66), (s * .46, .74, .60), .07, .07, trim)
        d.cyl((s * .46, .70, .60), (s * .46, 1.22, .60), .055, .055, trim, n=8)
        for f in (.78, .92, 1.06, 1.18):
            ring(d, (s * .46, f, .60), .085, .018, cy, n=10)
        d.cyl((s * .46, 1.22, .60), (s * .46, 1.32, .60), .05, .012, steel, n=8)
        d.box((s * .30, .52, 1.22), (.16, .06, .05), trim)
        d.box((s * .20, -.08, .33), (.12, .50, .06), trim)
        for f in axles:
            ring(d, (s * .205, f, .44), .345, .014, cy if f > 0 else pink, axis="x", n=18)
    # battery instead of a seat, mudguard, tail
    d.hull8([(-.17, -.62, .95), (.17, -.62, .95), (.20, .24, 1.05), (-.20, .24, 1.05)], [(-.12, -.56, 1.12), (.12, -.56, 1.12), (.15, .20, 1.20), (-.15, .20, 1.20)], trim)
    for f in (-.40, -.20, 0):
        d.box((0, f, 1.155 + f * .10), (.26, .05, .05), cy)
    d.box((0, -1.365, 1.06), (.14, .03, .05), M["tail"])
    d.beam((0, -.86, 1.08), (0, -1.10, 1.66), .02, .02, trim, up=(0, 1, 0))
    name_on(d, "POLICE", .10, lambda x, y: at(1, .06 - x * .8, y + .68), trim, rows=4); name_on(d, "POLICE", .10, lambda x, y: at(-1, x * .8 + .06, y + .68), trim, rows=4)
    d.box((0, -.92, 1.16), (.42, .16, .04), trim)
    d.finish(root, smooth=30)
    lights(root, M, .115, -.92, 1.21, (.20, .14, .08))
    wheels(root, M, .44, .15, axles, .10, steel, blk, 9)          # split wheels: two thin tyres side by side
    export("police_neon.glb")


# ------------------------------------------------------- Greenmaw: off-roader, waits in ambush
def maw():
    reset(); M = police_mats(); trim, steel, glass = M["trim"], M["steel"], M["glass"]
    grn = mat("Paint_Jungle", (.045, .115, .035), .1, .6); tan = mat("Camo_Tan", (.26, .21, .09), .1, .7); drk = mat("Camo_Dark", (.016, .040, .018), .1, .7)
    leaf = mat("Leaves", (.055, .20, .025), 0, .8); wood = mat("Vine", (.10, .055, .02), 0, .85); wht = mat("Stencil_White", (.66, .66, .58), 0, .7)
    root, axles = empty("PoliceMaw"), (1.42, -1.34)
    b = Build("Body")
    block(b, grn, .56, 1.16, (-2.05, 1.98, .90, .88), (-2.05, 1.94, .94, .90))
    A.WHEEL_R = .54; shell = b.finish(root, recalc=True); cut_arches(shell, axles, .66, trim); add_bevel(shell, .03); shade(shell, 30); at = skin(shell, .008)
    d = Build("Details")
    block(d, grn, 1.15, 1.30, (.62, 1.94, .82, .78), (.62, 1.86, .78, .72))                       # bonnet
    block(d, glass, 1.15, 1.80, (-1.10, .70, .90, .86), (-1.02, .42, .80, .78))
    block(d, grn, 1.79, 1.89, (-1.14, .50, .86, .84), (-1.10, .44, .80, .78))
    block(d, trim, 1.15, 1.18, (-2.0, -1.12, .84, .84), (-2.0, -1.12, .84, .84))                    # bed
    for s in (1, -1):
        for f, g, x in ((.70, .42, .87), (-.20, -.24, .895), (-1.10, -1.02, .905)):
            d.beam((s * x, f, 1.14), (s * (x - .085), g, 1.82), .10, .06, grn, up=(s, 0, .2))
        flares(d, s, 1.0, axles, .56, .72, .26, trim)
        # camouflage patches
        for f0, f1, z0, z1, m in ((.62, .10, .72, 1.06, tan), (.0, -.42, .84, 1.12, drk), (-.40, -.66, .64, .84, tan)):
            band(d, at, s, f1, f0, z0, z1, m, 1)
        # sill tube, snorkel, bumper horns, bull bar
        tube(d, [(s * .98, .70, .50), (s * 1.04, .60, .48), (s * 1.04, -.60, .48), (s * .98, -.70, .50)], .055, trim, 8)
        d.cyl((s * .62, 1.94, .98), (s * .62, 2.02, .98), .13, .13, steel, n=12); d.cyl((s * .62, 2.015, .98), (s * .62, 2.035, .98), .105, .10, M["head"], n=12)
        tube(d, [(s * .52, 2.02, .60), (s * .52, 2.30, .62), (s * .50, 2.24, 1.22)], .045, trim, 8)
        d.box((s * .84, -2.07, .96), (.12, .04, .24), M["tail"])
        d.box((s * 1.04, .56, 1.38), (.10, .08, .20), trim); d.beam((s * .86, .56, 1.34), (s * 1.02, .56, 1.36), .035, .035, trim)
        d.box((s * .74, -.36, 1.99), (.05, 1.50, .05), trim)
        # hanging branches down the sides of the roof
        for i, f in enumerate((.26, -.10, -.52, -.92)):
            z = 1.90 - .05 * (i % 2); d.beam((s * .62, f, 1.98), (s * .97, f - .08, z), .03, .03, wood)
            for k, (dx, df, dz) in enumerate(((.02, .10, -.10), (.10, -.06, -.20), (-.04, -.16, -.06), (.04, .02, -.34))):
                c = (s * (.90 + dx), f + df, z + dz); d.hull8([(c[0] - .10, c[1] - .13, c[2]), (c[0] + .10, c[1] - .13, c[2]), (c[0] + .10, c[1] + .13, c[2] + .02), (c[0] - .10, c[1] + .13, c[2] + .02)],
                    [(c[0] - .02, c[1] - .04, c[2] + .12), (c[0] + .02, c[1] - .04, c[2] + .12), (c[0] + .02, c[1] + .04, c[2] + .13), (c[0] - .02, c[1] + .04, c[2] + .13)], leaf if k % 2 else drk)
    tube(d, [(-.52, 2.29, .72), (.52, 2.29, .72)], .045, trim, 8); tube(d, [(-.50, 2.24, 1.20), (.50, 2.24, 1.20)], .045, trim, 8)
    d.box((0, 2.05, .66), (1.72, .20, .20), trim); d.cyl((-.20, 2.20, .66), (.20, 2.20, .66), .08, .08, steel, n=10); d.box((0, 2.32, .60), (.10, .07, .12), steel)
    d.box((0, 1.965, .96), (.76, .05, .30), trim)
    for i in range(6):
        d.box((-.30 + .12 * i, 1.995, .96), (.045, .02, .28), grn)
    tube(d, [(.92, .92, 1.16), (.96, .78, 1.24), (.93, .52, 1.88), (.93, .52, 2.06)], .05, trim, 8); d.cyl((.93, .50, 2.06), (.93, .66, 2.12), .08, .09, trim, n=10)
    # roof rack: camouflage net over kit
    for f in (-1.04, -.36, .32):
        d.box((0, f, 1.98), (1.50, .05, .05), trim)
    for x, f, w, l, h, m in ((-.34, -.72, .60, .52, .24, drk), (.34, -.66, .56, .62, .30, leaf), (.0, -.14, .84, .40, .20, tan), (-.10, -.98, .9, .20, .16, leaf)):
        d.box((x, f, 2.0 + h / 2), (w, l, h), m, taper=.62)
    # bed: spare wheel, canisters
    d.cyl((0, -1.62, 1.18), (0, -1.62, 1.42), .46, .46, M["tyre"], n=18); d.cyl((0, -1.62, 1.42), (0, -1.62, 1.44), .25, .23, steel, n=12)
    for x in (-.62, .62):
        d.box((x, -1.86, 1.36), (.30, .16, .40), tan); d.box((x, -1.86, 1.58), (.14, .08, .05), trim)
    d.box((0, -2.07, .62), (1.7, .14, .16), trim)
    name_flat(d, at(1, .1, .95)[0] + .012, .08, .885, .17, wht, lean=-.06)
    d.box((0, .30, 1.93), (1.16, .24, .05), trim)
    d.finish(root, smooth=30)
    lights(root, M, .34, .30, 2.0, (.44, .22, .10))
    wheels(root, M, .54, .38, axles, .90, steel, trim, 6)
    export("police_maw.glb")


# ------------------------------------------------------- The Citadel: black elite car, EMP
def citadel():
    reset(); M = police_mats(); trim, steel = M["trim"], M["steel"]
    blk = mat("Paint_Obsidian", (.008, .008, .012), .7, .16, coat=1.0); gold = mat("Royal_Gold", (.72, .46, .12), 1.0, .28)
    vio = mat("Violet_Glow", (.45, .15, 1), 0, .3, (.42, .12, 1), 5)
    root, axles = empty("PoliceCitadel"), (1.74, -1.58)
    st = [(2.78, .82, .30, .60, .70), (2.66, .92, .22, .72, .82), (2.20, .97, .19, .84, .92), (1.74, .99, .19, .90, .96), (1.16, .97, .18, .91, .985),
          (0, .965, .18, .92, .97), (-1.0, .97, .18, .93, .975), (-1.58, .995, .20, .96, .99), (-2.20, .97, .26, .95, .985), (-2.62, .92, .34, .92, .95), (-2.70, .86, .46, .86, .90)]
    b = Build("Body")
    top = loft(b, st, lambda f0, f1, j: trim if j == 11 else blk); shell = b.finish(root, recalc=True); cut_arches(shell, axles, .455, trim); add_bevel(shell, .016); shade(shell, 32); at = skin(shell)
    d = Build("Details")
    greenhouse(d, (1.10, -2.10), (.36, -1.24), .955, 1.36, .82, .62, blk, M["glass"], sail=.30, pillar=.07, bpil=(-.42,))
    # face: tall split grille with gold bars, one violet blade of light
    for s in (1, -1):
        d.hull8([(s * .22 - .15, 2.72, .34), (s * .22 + .15, 2.72, .34), (s * .22 + .15, 2.80, .34), (s * .22 - .15, 2.80, .34)], [(s * .20 - .13, 2.62, .66), (s * .20 + .13, 2.62, .66), (s * .20 + .13, 2.80, .66), (s * .20 - .13, 2.80, .66)], trim)
        for i in range(4):
            x = s * (.10 + .08 * i); d.beam((x, 2.812, .36), (x * .94, 2.812, .64), .018, .02, gold, up=(0, 1, 0))
        d.box((s * .57, 2.785, .575), (.36, .03, .11), trim); d.box((s * .57, 2.805, .60), (.32, .02, .03), M["head"]); d.box((s * .57, 2.805, .548), (.32, .02, .018), vio)
        d.box((s * .60, 2.755, .39), (.26, .07, .09), trim)
        # flanks: gold sill line, violet underglow, flush handles
        d.box((s * .93, .06, .20), (.12, 2.40, .08), trim); d.box((s * .945, .06, .155), (.03, 2.36, .02), vio)
        band(d, at, s, -1.08, 1.20, .50, .52, gold, 12)
        for f in (1.02, -.38, -1.06):
            shut(d, at, s, f, .32, .86, trim)
        for f in (.10, -.62):
            d.box((s * .972, f, .80), (.02, .17, .02), gold)
        d.box((s * .99, .86, 1.03), (.17, .13, .09), blk); d.beam((s * .84, .88, .96), (s * .95, .86, 1.0), .04, .025, trim)
        d.box((s * .60, -2.44, .30), (.30, .40, .08), trim); d.cyl((s * .60, -2.5, .36), (s * .60, -2.74, .36), .06, .065, gold, n=10)
    block(d, blk, .93, .975, (-2.70, -2.52, .84, .86), (-2.76, -2.60, .82, .84)); d.box((0, -2.735, .968), (1.56, .012, .014), gold)
    d.box((0, -2.70, .76), (1.60, .04, .10), trim); d.box((0, -2.725, .77), (1.54, .02, .035), M["tail"])
    # the pulse emitter: a crown of coils on the boot
    zt = top(-2.28, 0); d.cyl((0, -2.26, zt - .02), (0, -2.26, zt + .06), .40, .36, trim, n=20)
    for i, (R, z) in enumerate(((.34, .10), (.27, .18), (.20, .26))):
        ring(d, (0, -2.26, zt + z), R, .026, vio if i % 2 == 0 else gold, axis="z", n=20)
    d.cyl((0, -2.26, zt + .05), (0, -2.26, zt + .36), .07, .045, steel, n=10); d.cyl((0, -2.26, zt + .36), (0, -2.26, zt + .44), .06, .012, vio, n=10)
    for i in range(6):
        a = i * math.pi / 3 + .3; u = (math.cos(a), math.sin(a)); d.beam((u[0] * .36, -2.26 + u[1] * .36, zt + .02), (u[0] * .20, -2.26 + u[1] * .20, zt + .30), .025, .025, gold)
    name_on(d, "POLICE", .15, lambda x, y: at(1, .33 - x, y + .60), gold); name_on(d, "POLICE", .15, lambda x, y: at(-1, x + .33, y + .60), gold)
    d.box((0, -.34, 1.402), (1.04, .16, .025), trim)
    d.finish(root, smooth=30)
    lights(root, M, .26, -.34, 1.43, (.48, .14, .045))
    wheels(root, M, .38, .29, axles, .85, gold, trim, 12)
    export("police_citadel.glb")


if __name__ == "__main__":
    for k in sys.argv[1:] or ("harbor", "scrap", "metro", "dune", "ember", "frost", "neon", "maw", "citadel"):
        globals()[k]()
