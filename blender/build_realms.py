"""
LAST EXIT - realm pack for the Patchwork world. Writes ../models/realms.glb
    python blender/build_realms.py      (or run inside Blender, like build_assets.py)
Building-sized pieces fit a 22 m lot. Everything stands on z = 0.
"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import build_assets as A
from build_assets import Build, mat, image, noise, facade, reset, export
from mathutils import Vector

rng = np.random.default_rng(11)
R = lambda a, b: float(rng.uniform(a, b))
TAU = 2 * math.pi


def rings(b, cx, cf, levels, m, n=8, jitter=.12, cap=None, lean=(0, 0)):
    """Faceted rock: levels = [(z, radius)]. cap = material of the top face."""
    j = [1 + R(-jitter, jitter) for _ in range(n)]
    off = R(0, TAU)
    rs = []
    for k, (z, r) in enumerate(levels):
        t = k / max(1, len(levels) - 1)
        rs.append([b.v((cx + lean[0] * t + r * j[i] * (1 + R(-.05, .05)) * math.cos(off + TAU * i / n),
                        cf + lean[1] * t + r * j[i] * (1 + R(-.05, .05)) * math.sin(off + TAU * i / n), z)) for i in range(n)])
    for k in range(len(rs) - 1):
        mm = m[k] if isinstance(m, (list, tuple)) else m
        for i in range(n):
            q = (i + 1) % n
            b.face([rs[k][i], rs[k][q], rs[k + 1][q], rs[k + 1][i]], mm)
    b.face(rs[-1], cap or (m[-1] if isinstance(m, (list, tuple)) else m))


def crystal(b, x, f, r, h, m, lean=(0, 0), n=6):
    rings(b, x, f, [(-.4, r * .8), (h * .2, r), (h * .72, r * .8), (h, r * .06)], m, n, .08, lean=lean)


def spike(b, x, f, z, r, h, m, n=4):
    b.cyl((x, f, z), (x, f, z + h), r, r * .04, m, n=n, caps=False)


def lava_tex():
    N = 256
    n = noise(N, 8)
    crack = np.exp(-(np.abs(n - .5) / .055) ** 2) + .55 * np.exp(-(np.abs(noise(N, 16) - .5) / .035) ** 2)
    hot = np.clip(crack + .16, 0, 1)[..., None]
    em = hot * np.array([1, .30, .04]) + np.clip(hot - .75, 0, 1) * np.array([0, 1.2, .5])
    return np.ones((N, N, 3)) * (.05, .035, .03) + .1 * hot, np.clip(em, 0, 1)


def ground_tex():
    N = 512
    g = .82 + .20 * noise(N, 8) + .10 * (noise(N, 64) - .5)
    return np.repeat(g[..., None], 3, 2) * .80


def realms():
    reset()
    lb, le = lava_tex()
    lava = mat("Lava", (1, 1, 1), 0, .7, (1, 1, 1), 2.6, image("lava_c", lb), image("lava_e", le))
    ground = mat("Realm_Ground", (1, 1, 1), 0, .95, tex=image("ground", ground_tex()))
    cb, ce = facade((.115, .11, .14), 1, (.05, .05, .065), (.05, .045, .075), .42, x=(24, 40), y=(8, 56), warm=1)
    ce = ce @ np.array([[.75, .35, 1.0], [.10, .15, .2], [0, 0, 0]])            # recolour the lit windows violet
    citadel = mat("Facade_Citadel", (1, 1, 1), .25, .5, (1, 1, 1), 2.0, image("cit_c", cb), image("cit_e", ce))
    nb, ne = facade((.075, .08, .11), 1, (.03, .035, .05), (.05, .07, .10), .55, x=(4, 60), y=(18, 48), mull=2, warm=.25)
    neon = mat("Facade_Neon", (1, 1, 1), .35, .32, (1, 1, 1), 1.7, image("neo_c", nb), image("neo_e", ne))
    obsid = mat("Obsidian", (.045, .042, .06), .4, .38)
    obsid2 = mat("Obsidian_Light", (.12, .115, .15), .3, .5)
    violet = mat("Glow_Violet", (.5, .2, 1), 0, .4, (.48, .16, 1), 6)
    pink = mat("Glow_Pink", (1, .1, .5), 0, .4, (1, .06, .42), 5)
    cyan = mat("Glow_Cyan", (.1, .9, 1), 0, .4, (.05, .75, 1), 4.5)
    amber = mat("Glow_Amber", (1, .6, .1), 0, .4, (1, .48, .06), 5)
    sand = mat("Sandstone", (.52, .29, .14), 0, .95)
    sand2 = mat("Sandstone_Band", (.62, .40, .22), 0, .95)
    adobe = mat("Adobe", (.66, .47, .30), 0, .9)
    snow = mat("Snow", (.80, .86, .93), 0, .75)
    ice = mat("Ice", (.30, .58, .74), .1, .12, (.05, .22, .34), .55)
    log = mat("Timber", (.17, .095, .055), 0, .9)
    warm = mat("Window_Warm", (1, .7, .35), 0, .5, (1, .60, .24), 3)
    pine = mat("Pine", (.055, .13, .095), 0, .9)
    basalt = mat("Basalt", (.055, .048, .05), 0, .85)
    ash = mat("Ash", (.12, .10, .10), 0, .95)
    moss = mat("Moss", (.10, .20, .055), 0, .95)
    mstone = mat("Temple_Stone", (.30, .31, .25), 0, .95)
    leaf = mat("Canopy", (.055, .17, .05), 0, .9)
    leaf2 = mat("Canopy_Light", (.12, .27, .06), 0, .9)
    bark = mat("Bark", (.15, .10, .065), 0, .95)
    rust = mat("Rust", (.34, .13, .055), .45, .75)
    rust2 = mat("Rust_Dark", (.16, .075, .045), .4, .8)
    steel = mat("Metal_Steel", (.38, .40, .42), .8, .4)
    dark = mat("Metal_Dark", (.06, .065, .075), .6, .5)
    teal = mat("Faded_Teal", (.10, .27, .27), .3, .65)
    slot = [0]

    def done(b, smooth=12, **k):
        slot[0] += 1
        return b.finish(None, ((slot[0] % 6) * 90, -(slot[0] // 6) * 110, 0), smooth=smooth, **k)

    def walls(b, w, d, z0, h, m, cell=2.75, floor=3.4):
        c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        for i in range(4):
            j = (i + 1) % 4
            u, v, s = round((w if i % 2 == 0 else d) / cell) / 8, round(h / floor) / 8, i * .25
            b.poly([(*c[i], z0), (*c[j], z0), (*c[j], z0 + h), (*c[i], z0 + h)], m, [(s, 0), (s + u, 0), (s + u, v), (s, v)])

    # ---- shared ground ----
    b = Build("Realm_Block")
    e, k, H = 30, .5, .15
    P = [(-e + k, -e + k), (e - k, -e + k), (e - k, e - k), (-e + k, e - k)]
    O = [(-e, -e), (e, -e), (e, e), (-e, e)]
    b.poly([(*p, H) for p in P], ground, [(x / 24, f / 24) for x, f in P])
    for i in range(4):
        j = (i + 1) % 4
        b.poly([(*O[i], 0), (*O[j], 0), (*P[j], H), (*P[i], H)], ground, [(0, 0), (1, 0), (1, .02), (0, .02)])
    done(b)

    # ---- borders ----
    b = Build("Rift_Wall")                                    # 24 m of torn crust with a glowing seam
    x = -11
    while x < 12:
        r = R(1.0, 1.35)
        rings(b, x, R(-.15, .15), [(0, r), (R(2.5, 4), r * .95), (R(5.5, 9), r * .35)], obsid2 if rng.random() < .3 else obsid, 6, .15, lean=(R(-.8, .8), 0))
        x += R(1.5, 1.9)
    for f in (-1.02, 1.02):
        for i in range(8):
            z0, z1 = R(1.2, 2.6), R(1.2, 2.6)
            b.beam((-12 + i * 3, f, z0), (-9 + i * 3, f, z1), .12, .16, violet)
    done(b)
    b = Build("Realm_Gate")                                   # spans a 20 m road
    for s in (1, -1):
        b.hull8([(s * 12.2 - 1.6, -1.8, 0), (s * 12.2 + 1.6, -1.8, 0), (s * 12.2 + 1.6, 1.8, 0), (s * 12.2 - 1.6, 1.8, 0)],
                [(s * 12.0 - 1.0, -1.2, 15), (s * 12.0 + 1.0, -1.2, 15), (s * 12.0 + 1.0, 1.2, 15), (s * 12.0 - 1.0, 1.2, 15)], obsid)
        spike(b, s * 12, 0, 17.4, 1.0, 6, obsid)
        for f in (-1.72, 1.72):
            b.beam((s * 12.15, f, 1), (s * 12.02, f * .76, 14), .28, .12, violet, up=(0, 1, 0))
    b.box((0, 0, 16.2), (26.6, 2.4, 2.6), obsid)
    b.box((0, 1.24, 16.2), (22, .1, .5), violet); b.box((0, -1.24, 16.2), (22, .1, .5), violet)
    for x in (-6, 0, 6):
        spike(b, x, 0, 17.4, .7, 3 + (x == 0) * 3, obsid)
    done(b)

    # ---- the citadel ----
    b = Build("Citadel_Spire")                                # stands over a junction; legs in the four corner blocks
    for sx in (1, -1):
        for sf in (1, -1):
            q = lambda a, c, z: sorted_ccw([(sx * a, sf * a, z), (sx * c, sf * a, z), (sx * c, sf * c, z), (sx * a, sf * c, z)])
            b.hull8(q(13, 40, 0), q(13, 34, 26), obsid)
            b.hull8(q(13, 34, 26), q(6, 24, 58), obsid, skip=("bottom",))
            for a, c in ((13.2, 39), (39, 13.2)):
                b.beam((sx * (a if a > 20 else 26), sf * (c if c > 20 else 26), 2), (sx * (a * .86 if a > 20 else 23), sf * (c * .86 if c > 20 else 23), 26), .8, .5, violet, up=(sx, sf, 0))
            spike(b, sx * 31, sf * 31, 25, 5, 40, obsid2)
            spike(b, sx * 21, sf * 21, 66, 3.5, 34, obsid2)
    b.hull8([(-24, -24, 58), (24, -24, 58), (24, 24, 58), (-24, 24, 58)], [(-25, -25, 67), (25, -25, 67), (25, 25, 67), (-25, 25, 67)], obsid2)
    b.box((0, 0, 57.8), (14, 14, .5), violet)
    walls(b, 33, 33, 67, 34, citadel); b.box((0, 0, 102), (36, 36, 2), obsid2)
    walls(b, 22, 22, 103, 47.6, citadel); b.box((0, 0, 151.6), (25, 25, 2), obsid2)
    walls(b, 13.75, 13.75, 152.6, 34, citadel); b.box((0, 0, 187.6), (17, 17, 2), obsid2)
    for s in (1, -1):
        for t in (1, -1):
            spike(b, s * 16, t * 16, 103, 2.4, 30, obsid); spike(b, s * 11, t * 11, 152, 1.8, 26, obsid); spike(b, s * 7.4, t * 7.4, 188, 1.4, 24, obsid)
    b.hull8([(-5, -5, 188.6), (5, -5, 188.6), (5, 5, 188.6), (-5, 5, 188.6)], [(-.4, -.4, 252), (.4, -.4, 252), (.4, .4, 252), (-.4, .4, 252)], obsid)
    for a in range(4):                                        # broken halo around the crown
        for i in range(5):
            t0, t1 = a * TAU / 4 + i * .24, a * TAU / 4 + (i + 1) * .24
            b.beam((20 * math.cos(t0), 20 * math.sin(t0), 214), (20 * math.cos(t1), 20 * math.sin(t1), 214), 1.2, 1.2, violet)
    done(b)
    b = Build("Citadel_Tower")
    b.hull8([(-10.5, -10.5, 0), (10.5, -10.5, 0), (10.5, 10.5, 0), (-10.5, 10.5, 0)], [(-9, -9, 6), (9, -9, 6), (9, 9, 6), (-9, 9, 6)], obsid)
    walls(b, 16.5, 16.5, 6, 34, citadel); b.box((0, 0, 40.6), (18.5, 18.5, 1.2), obsid2)
    walls(b, 11, 11, 41.2, 20.4, citadel); b.box((0, 0, 62), (13, 13, 1), obsid2)
    for s in (1, -1):
        for t in (1, -1):
            b.beam((s * 8.6, t * 8.6, 5), (s * 8.6, t * 8.6, 41), 1.3, 1.3, obsid, up=(0, 1, 0)); spike(b, s * 8.6, t * 8.6, 41, 1.2, 13, obsid)
    b.hull8([(-5.5, -5.5, 62.4), (5.5, -5.5, 62.4), (5.5, 5.5, 62.4), (-5.5, 5.5, 62.4)], [(-.2, -.2, 84), (.2, -.2, 84), (.2, .2, 84), (-.2, .2, 84)], obsid)
    done(b)
    b = Build("Citadel_Hall")
    b.box((0, 0, 1), (21.5, 21.5, 2), obsid2); walls(b, 19.25, 19.25, 2, 13.6, citadel); b.box((0, 0, 16), (21, 21, 1), obsid2)
    b.hull8([(-9.5, -9.5, 16.5), (9.5, -9.5, 16.5), (9.5, 9.5, 16.5), (-9.5, 9.5, 16.5)], [(-.4, -9, 27), (.4, -9, 27), (.4, 9, 27), (-.4, 9, 27)], obsid)
    for s in (1, -1):
        for t in (-7, 0, 7):
            b.beam((s * 11, t, 0), (s * 9.8, t, 15), 1.2, 1.0, obsid, up=(0, 1, 0)); spike(b, s * 10, t, 16, .7, 7, obsid)
        b.box((0, s * 9.7, 6), (3.2, .3, 8), violet)
    done(b)

    # ---- neon ward ----
    b = Build("Neon_Tower")
    b.box((0, 0, 2.3), (21.5, 21.5, 4.6), dark); b.box((0, 0, 4.7), (22, 22, .35), pink)
    walls(b, 19.25, 19.25, 5, 40.8, neon); b.box((0, 0, 46), (20.6, 20.6, .5), cyan)
    walls(b, 13.75, 13.75, 46.2, 23.8, neon); b.box((0, 0, 70.4), (15, 15, .8), dark)
    for s in (1, -1):
        b.box((s * 9.75, 9.75, 25.4), (.3, .3, 40.8), pink); b.box((s * 9.75, -9.75, 25.4), (.3, .3, 40.8), cyan)
        b.box((s * 10.6, -3, 21), (1.7, .5, 17), dark); b.box((s * 10.6, -2.7, 21), (1.3, .1, 16), pink); b.box((s * 10.6, -3.3, 21), (1.3, .1, 16), cyan)
    b.cyl((0, 0, 70), (0, 0, 88), .35, .08, dark, n=6); b.box((0, 0, 88), (.7, .7, .7), pink)
    done(b)
    b = Build("Neon_Block")
    b.box((0, 0, 2.3), (22, 22, 4.6), dark)
    for f in (1, -1):
        for x in (-7.2, 0, 7.2):
            b.box((x, f * 11.02, 1.9), (5, .12, 3), [amber, pink, cyan][int(x / 7.2) + 1])
    b.box((0, 0, 4.75), (22.6, 22.6, .3), cyan); walls(b, 22, 22, 4.9, 20.4, neon); b.box((0, 0, 25.6), (22.6, 22.6, .7), dark)
    b.box((0, 0, 26.05), (22.8, 22.8, .2), pink)
    b.box((2, 9.5, 31), (14, .5, 7), dark); b.box((2, 9.8, 31), (13.2, .1, 6.2), amber); b.box((2, 9.2, 31), (13.2, .1, 6.2), cyan)
    for x in (-3, 7):
        b.box((x, 9.5, 27), (.4, .4, 2.5), dark)
    b.cyl((-6, -5, 26), (-6, -5, 30), 2.6, 2.6, dark, n=10)
    done(b)

    # ---- dune sea ----
    b = Build("Mesa")
    rings(b, 0, 0, [(-.5, 11), (5, 9.6), (5.8, 10), (13, 8.6), (13.8, 9), (22, 7.6), (23, 7.2)], [sand, sand2, sand, sand2, sand, sand2], 10, .12, sand2)
    rings(b, 6.5, -5.5, [(-.5, 4.6), (6, 3.6), (10, 2.8)], [sand, sand2], 7, .15, sand2)
    done(b)
    b = Build("Rock_Arch")                                    # natural arch you can drive through (gap runs along f)
    for s in (1, -1):
        rings(b, s * 7.6, 0, [(-.5, 3.4), (5, 2.8), (10, 3.4)], [sand, sand2], 8, .12, lean=(-s * 1.6, 0))
    b.hull8([(-9, -3, 9), (9, -3, 9), (9, 3, 9), (-9, 3, 9)], [(-7, -2, 13), (6, -2.4, 13), (7, 2, 13), (-6, 2.4, 13)], sand2)
    done(b)
    b = Build("Dune_House")
    for x, f, r, h in ((-4, -3, 6, 5), (5, 4, 5, 4.4), (4, -6, 3.6, 3.4)):
        b.cyl((x, f, 0), (x, f, h), r, r * .95, adobe, n=12, caps=False)
        for i in range(3):
            t0, t1 = i / 3 * math.pi / 2, (i + 1) / 3 * math.pi / 2
            b.cyl((x, f, h + r * .7 * math.sin(t0)), (x, f, h + r * .7 * math.sin(t1)), r * .95 * math.cos(t0), max(.02, r * .95 * math.cos(t1)), adobe, n=12, caps=False)
        b.box((x, f + r * .97, 1.3), (1.6, .5, 2.6), log)
        for a in (.6, 2.5, 4, 5.4):
            b.box((x + r * .96 * math.cos(a), f + r * .96 * math.sin(a), h * .62), (.8, .8, .9), warm)
    b.box((-4, -3, 11), (.25, .25, 5), log)
    done(b, smooth=30)
    b = Build("Cactus")
    g = mat("Cactus_Green", (.10, .22, .09), 0, .8)
    b.cyl((0, 0, 0), (0, 0, 4), .34, .28, g, n=8); b.cyl((0, 0, 4), (0, 0, 4.3), .28, .08, g, n=8)
    for s, z in ((1, 1.7), (-1, 2.3)):
        b.cyl((0, 0, z), (s * 1.0, 0, z + .1), .2, .2, g, n=7); b.cyl((s * 1.0, 0, z), (s * 1.0, 0, z + 1.5), .21, .12, g, n=7)
    done(b, smooth=40)

    # ---- frosthold ----
    b = Build("Ice_Crystals")
    crystal(b, 0, 0, 4.2, 25, ice, (2, 1)); crystal(b, 5, 3, 2.7, 15, ice, (4, 2)); crystal(b, -5, -3, 3, 17, ice, (-4, -2)); crystal(b, 2, -6, 2.2, 10, ice, (1, -4)); crystal(b, -4, 6, 2, 9, ice, (-2, 4))
    rings(b, 0, 0, [(-.4, 9.6), (.9, 7.5), (1.3, 5)], snow, 10, .12)
    done(b)
    b = Build("Frost_Lodge")
    b.box((0, 0, 1.2), (15, 18, 2.4), log)
    b.hull8([(-9.4, -10, 2.2), (9.4, -10, 2.2), (9.4, 10, 2.2), (-9.4, 10, 2.2)], [(-.2, -10, 15), (.2, -10, 15), (.2, 10, 15), (-.2, 10, 15)], snow)
    for f in (1, -1):
        b.hull8([(-7.4, f * 10 - .15, 2.4), (7.4, f * 10 - .15, 2.4), (7.4, f * 10 + .15, 2.4), (-7.4, f * 10 + .15, 2.4)],
                [(-.3, f * 10 - .15, 13), (.3, f * 10 - .15, 13), (.3, f * 10 + .15, 13), (-.3, f * 10 + .15, 13)], log)
        b.box((0, f * 10.2, 7.6), (2.6, .15, 2.4), warm)
        for x in (-3, 3):
            b.box((x, f * 10.2, 4), (2.2, .15, 1.8), warm)
    b.box((3.5, 3, 12.5), (1.8, 1.8, 7), basalt); b.box((3.5, 3, 16.2), (2.1, 2.1, .5), snow)
    done(b)
    b = Build("Snow_Pine")
    b.cyl((0, 0, 0), (0, 0, 1.6), .28, .22, log, n=6, caps=False)
    for i, (z, r, h) in enumerate(((1.2, 2.2, 2.6), (2.9, 1.7, 2.3), (4.5, 1.15, 2.2))):
        b.cyl((0, 0, z), (0, 0, z + h), r, .05, pine, n=7); b.cyl((0, 0, z + h * .42), (0, 0, z + h * 1.03), r * .62, .04, snow, n=7, caps=False)
    done(b)

    # ---- emberfall ----
    b = Build("Volcano")                                      # fills a whole block
    rings(b, 0, 0, [(-.5, 27), (8, 21), (20, 14.5), (34, 9), (42, 6.6)], [ash, basalt, basalt, basalt], 14, .07, lava)
    for i in range(7):                                        # lava runs
        a = i * TAU / 7 + R(-.2, .2)
        pts = [(6.9, 42.2), (9.6, 34), (15.4, 20), (22.2, 8), (27.5, .4)]
        for (r0, z0), (r1, z1) in zip(pts, pts[1:][: int(rng.integers(2, 5))]):
            a1 = a + R(-.10, .10)
            b.beam((r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a1), r1 * math.sin(a1), z1), 1.5, .9, amber if i % 2 else lava, up=(math.cos(a), math.sin(a), .6)); a = a1
    done(b)
    b = Build("Basalt_Columns")
    for i in range(24):
        a, r = i * 2.4, 1.75 * math.sqrt(i)
        h = max(2, 19 - r * 1.5 + R(-3, 3))
        b.cyl((r * math.cos(a), r * math.sin(a), -.3), (r * math.cos(a), r * math.sin(a), h), 1.5, 1.42, basalt if i % 3 else ash, n=6)
    for i in range(6):
        a = i * TAU / 6
        b.beam((8.6 * math.cos(a), 8.6 * math.sin(a), .2), (7.2 * math.cos(a), 7.2 * math.sin(a), R(4, 8)), .5, .4, amber, up=(0, 1, 0))
    done(b)
    b = Build("Lava_Pool")
    pts = [((9.6 + R(-1.2, .9)) * math.cos(TAU * i / 14), (9.6 + R(-1.2, .9)) * math.sin(TAU * i / 14)) for i in range(14)]
    b.poly([(x, f, .24) for x, f in pts], lava, [(x / 14, f / 14) for x, f in pts])
    for i, (x, f) in enumerate(pts):
        rings(b, x * 1.03, f * 1.03, [(0, R(.9, 1.4)), (R(.3, .7), .6)], basalt, 5, .2)
    done(b)
    b = Build("Dead_Tree")
    b.cyl((0, 0, 0), (.2, .1, 3.2), .32, .2, basalt, n=6, caps=False)
    for a, z, l in ((.4, 2.2, 2.0), (2.4, 2.7, 2.2), (4.3, 3.1, 1.8), (5.6, 3.1, 2.3)):
        b.cyl((.15, .08, z), (.15 + l * .7 * math.cos(a), .08 + l * .7 * math.sin(a), z + l * .9), .14, .03, basalt, n=5, caps=False)
    done(b)

    # ---- greenmaw ----
    b = Build("Giant_Tree")
    rings(b, 0, 0, [(-.5, 3.4), (2.5, 2.1), (12, 1.6), (21, 1.3)], bark, 9, .12)
    for i in range(6):
        a = i * TAU / 6
        b.beam((1.2 * math.cos(a), 1.2 * math.sin(a), 3.2), (5 * math.cos(a), 5 * math.sin(a), -.3), .9, 1.1, bark)
        c = (7.2 * math.cos(a + .4), 7.2 * math.sin(a + .4), 19 + 2.6 * (i % 2))
        b.beam((0, 0, 14 + i % 3), c, .7, .7, bark)
        rings(b, c[0], c[1], [(c[2] - 2, 2.8), (c[2] + .2, 5.2), (c[2] + 2.8, 4), (c[2] + 4, 1.4)], leaf if i % 2 else leaf2, 8, .16)
    rings(b, 0, 0, [(20, 4), (23, 7.2), (27, 5.4), (29.5, 1.8)], leaf2, 9, .16)
    done(b)
    b = Build("Temple")
    for i in range(5):
        w = 21.5 - i * 3.9
        b.box((0, 0, 1.4 + i * 2.8), (w, w, 2.8), mstone, taper=.96); b.box((R(-1, 1), R(-1, 1), 2.86 + i * 2.8), (w * .97, w * .97, .14), moss)
    for s in (1, -1):
        b.hull8([(-2.2, min(s * 11.4, s * 3), 0), (2.2, min(s * 11.4, s * 3), 0), (2.2, max(s * 11.4, s * 3), 0), (-2.2, max(s * 11.4, s * 3), 0)],
                [(-2.2, min(s * 3.6, s * 3), 14), (2.2, min(s * 3.6, s * 3), 14), (2.2, max(s * 3.6, s * 3), 14), (-2.2, max(s * 3.6, s * 3), 14)], mstone)
    b.box((0, 0, 16.4), (5, 5, 4.6), mstone); b.box((0, 0, 19), (6.4, 6.4, .8), moss)
    b.box((0, 2.55, 16), (1.7, .1, 2.6), amber); b.box((0, -2.55, 16), (1.7, .1, 2.6), amber)
    done(b)
    b = Build("Fern_Tree")
    b.cyl((0, 0, 0), (.3, .2, 4.2), .2, .13, bark, n=6, caps=False)
    for i in range(8):
        a = i * TAU / 8
        c, d = Vector((.3, .2, 4.2)), Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        p, w = [c, c + d * 1.4 + Vector((0, 0, .7)), c + d * 2.8 - Vector((0, 0, .2))], [.1, .55, .04]
        for q in range(2):
            F = [p[q] - s * w[q], p[q] + s * w[q], p[q + 1] + s * w[q + 1], p[q + 1] - s * w[q + 1]]
            b.poly(F, leaf2); b.poly(F[::-1], leaf)
    done(b)

    # ---- scrapyard ----
    b = Build("Scrap_Heap")
    rings(b, 0, 0, [(-.4, 9.4), (2.4, 7.4), (5, 4)], rust2, 11, .18)
    for i in range(34):
        a, r = R(0, TAU), 8.6 * math.sqrt(R(0, 1))
        z = max(.4, 5.6 - r * .62) + R(-.4, .7)
        b.beam((r * math.cos(a) - R(.6, 2), r * math.sin(a) - R(-1, 1), z), (r * math.cos(a) + R(.6, 2), r * math.sin(a) + R(-1, 1), z + R(-.8, 1.1)), R(.7, 2.2), R(.3, 1.2), [rust, rust2, steel, teal][int(rng.integers(0, 4))])
    b.beam((1, 0, 4), (4, 2, 14), .6, .6, rust, up=(0, 1, 0)); b.beam((-3, 1, 3), (-5, -1, 10), .5, .5, steel, up=(0, 1, 0))
    done(b)
    b = Build("Scrap_Rig")                                    # drive-under pumpjack tower
    for s in (1, -1):
        for t in (1, -1):
            b.beam((s * 8.5, t * 8.5, 0), (s * 2.2, t * 2.2, 30), .7, .7, rust, up=(0, 1, 0))
        for z, w in ((8, 6.8), (16, 5.2), (24, 3.5)):
            b.beam((-w, s * w, z), (w, s * w, z), .35, .35, rust2); b.beam((s * w, -w, z), (s * w, w, z), .35, .35, rust2)
            b.beam((-w, s * w, z), (w * .8, s * w * .8, z + 7), .22, .22, steel); b.beam((s * w, w, z), (s * w * .8, -w * .8, z + 7), .22, .22, steel)
    b.box((0, 0, 30.4), (6, 6, .8), rust2); b.box((0, 0, 32), (2.6, 2.6, 2.6), teal); b.box((0, 0, 33.6), (.7, .7, .7), amber)
    b.beam((0, -7, 33), (0, 8, 36), .8, 1.0, rust)
    done(b)
    b = Build("Scrap_Wall")
    for i in range(6):
        x = -9 + i * 3.6
        b.box((x, R(-.6, .6), 2.2 + R(-.6, 1.6)), (3.7, 1.2, 5.4 + R(-1, 2)), [rust, rust2, teal, steel][i % 4])
    for x in (-8, 0, 8):
        b.beam((x, 2.6, 0), (x, .3, 6), .35, .35, rust2, up=(0, 1, 0)); b.cyl((x, -.9, .6), (x, -1.5, .6), .75, .75, dark, n=10)
    done(b)

    # ---- sky ----
    b = Build("Shard_Island")                                 # a piece of a dead world, hanging in the air
    rings(b, 0, 0, [(-26, 1.2), (-17, 6), (-8, 13), (-2, 19), (0, 20)], [basalt, ash, basalt, ash], 11, .16, moss)
    for x, f, h, w in ((-6, 3, 13, 5), (1, -4, 19, 5.5), (7, 5, 9, 6), (4, 11, 6, 5)):
        b.hull8([(x - w / 2, f - w / 2, -.5), (x + w / 2, f - w / 2, -.5), (x + w / 2, f + w / 2, -.5), (x - w / 2, f + w / 2, -.5)],
                [(x - w / 2, f - w / 2, h), (x + w / 2, f - w / 2, h * .8), (x + w / 2, f + w / 2, h * .62), (x - w / 2, f + w / 2, h * .9)], mstone)
    for i in range(7):
        crystal(b, R(-9, 9), R(-9, 9), 1.0, R(3, 6), violet, (R(-1, 1), R(-1, 1)))
    done(b)
    export("realms.glb")


def sorted_ccw(p):
    cx, cy = sum(q[0] for q in p) / 4, sum(q[1] for q in p) / 4
    return sorted(p, key=lambda q: math.atan2(q[1] - cy, q[0] - cx))


if __name__ == "__main__":
    realms()
