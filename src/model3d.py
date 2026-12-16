"""3D solid model of the side-pocket catch, from the same geometry as catch_gen.py.

Run with a Python that has CadQuery. Writes:
  out/catch_assembly.step   assembled, Z up (X along the stock toward the prod, Y across, Z up)
  out/catch_exploded.step   the same parts pulled apart along the bolt axes
  out/catch_exploded.glb    exploded, for any glTF viewer
  out/catch_3d.json         meshes + per-part explode offsets for the page's 3D viewer

Design coordinates (as in catch_gen): x along the stock, y up, z across (+z = near side), mm.
"""
import io, contextlib, math, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())
import cadquery as cq
from cadquery import Vector as V
import numpy as np

STOCK_X = (-300.0, 208.0)          # a 20" length of the 5' stock
ZS = z_face
z_in, z_out = z_c - t / 2, z_c + t / 2            # moving plate pair: inner and outer face
FR = (ZS, ZS + frame_t)                           # frame plate pair
HW = 2.4                                          # bolt washer thickness

# ---------------------------------------------------------------- shape helpers (all built at final x, y; z given)
def _wire(coords, z):
    pts = [V(x, y, z) for x, y in coords[:-1]]
    return cq.Wire.makePolygon(pts, close=True)

def _ring_wire(ring, z):
    """A hole that is a circle becomes a true circle (one face in the STEP, smooth in the mesh)."""
    xy = np.array(ring.coords[:-1])
    c = xy.mean(axis=0); r = np.hypot(*(xy - c).T)
    if len(xy) > 24 and r.max() - r.min() < 0.06:
        return cq.Wire.makeCircle(float(r.mean()), V(float(c[0]), float(c[1]), z), V(0, 0, 1))
    return None

def slab(g, z0, z1, tol=0.06):
    polys0 = [g] if g.geom_type == "Polygon" else list(g.geoms)
    sols = []
    for p0 in polys0:
        circ_w = [_ring_wire(r, z0) for r in p0.interiors]
        p = Polygon(p0.exterior).simplify(tol, preserve_topology=True)
        outer = _wire(list(p.exterior.coords), z0)
        inner = [w if w is not None else _wire(list(Polygon(r).simplify(tol).exterior.coords), z0)
                 for w, r in zip(circ_w, p0.interiors)]
        face = cq.Face.makeFromWires(outer, inner)
        sols.append(cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0)))
    s = sols[0]
    for o in sols[1:]:
        s = s.fuse(o)
    return s

def cyl(r, z0, z1, c=(0, 0)):
    return cq.Solid.makeCylinder(r, z1 - z0, V(c[0], c[1], z0), V(0, 0, 1))

def tube(ro, ri, z0, z1, c=(0, 0)):
    return cyl(ro, z0, z1, c).cut(cyl(ri, z0 - 1, z1 + 1, c))

def hexp(af, z0, z1, c=(0, 0)):
    s = cq.Workplane("XY").polygon(6, 2 * af / math.sqrt(3)).extrude(z1 - z0).val()
    # trim the corners like a real hex (30 deg chamfer) with a cone-ish cylinder intersect
    s = s.intersect(cq.Solid.makeCylinder(af / 2 * 1.08, z1 - z0, V(0, 0, 0)))
    return s.translate(V(c[0], c[1], z0))

def bolt(d, L, af, hh):
    """local: axis = z, under-head face at z = 0, shank toward -z."""
    return cyl(d / 2, -L, 0).fuse(hexp(af, 0, hh)).clean()

def nyloc(d, af, nh):
    """local: bearing face at z = 0, body toward -z, nylon collar on the outside."""
    body = hexp(af, -nh * 0.72, 0)
    collar = cyl(af / 2 * 0.86, -nh, -nh * 0.72)
    return body.fuse(collar).cut(cyl(d / 2, -nh - 1, 1)).clean()

def washer_(od, idd, th):
    return tube(od / 2, idd / 2, 0, th)

def helix_spring(r_coil, wire_d, z0, coils, end_deg, left=False):
    """Coil centred on (0, 0) running from z0 upward; ends at angle end_deg. Returns (solid, start_deg, top z)."""
    pitch = wire_d * 1.08
    height = pitch * coils
    path = cq.Wire.makeHelix(pitch, height, r_coil, center=V(0, 0, z0), dir=V(0, 0, 1), lefthand=left)
    sp = path.startPoint(); tg = path.tangentAt(0)
    prof = cq.Wire.makeCircle(wire_d / 2, sp, tg)
    s = cq.Solid.sweep(prof, [], path, makeSolid=True, isFrenet=True)
    # rotate so the TOP end sits at end_deg
    ep = path.endPoint()
    cur = math.degrees(math.atan2(ep.y, ep.x))
    s = s.rotate(V(0, 0, 0), V(0, 0, 1), end_deg - cur)
    sp_ang = math.degrees(math.atan2(sp.y, sp.x)) + (end_deg - cur)
    return s, sp_ang, z0 + height

def rod(p0, p1, r):
    a, b = V(*p0), V(*p1)
    return cq.Solid.makeCylinder(r, (b - a).Length, a, (b - a).normalized())

def ball(p, r):
    return cq.Solid.makeSphere(r, V(*p), angleDegrees1=-90, angleDegrees2=90)

# ---------------------------------------------------------------- parts
parts = []     # dict(name, num, shape_key, pos, explode, color, kind, rng)
shapes = {}    # key -> cq.Shape built at its local frame

def add(name, num, key, shape_fn, pos=(0, 0, 0), explode=(0, 0, 0), color="steel", rng=(0.25, 1.0), group=""):
    if key not in shapes:
        shapes[key] = shape_fn()
    parts.append(dict(name=name, num=num, key=key, pos=[float(v) for v in pos], explode=[float(v) for v in explode],
                      color=color, rng=list(rng), group=group))

COLORS = {
    "wood": "#e3c38f", "ply": "#d4ae72", "steel": "#7f9dbd", "steelD": "#4f6f91", "frame": "#c3ccd6",
    "g8": "#c9b35a", "g5": "#b9c1c9", "zinc": "#aeb6be", "nut": "#9aa3ad", "washer": "#cdd3d9", "pin": "#6b737c",
    "spring": "#30353b", "red": "#d93a4d", "tube": "#9ea7b0", "cord": "#c0392b", "eye": "#b4bcc4",
}

# ---- stock: three laminations, pockets, recesses and every hole
def stock_part(z0, z1, pocket_side):
    s = cq.Solid.makeBox(STOCK_X[1] - STOCK_X[0], y_top - y_bot, z1 - z0, V(STOCK_X[0], y_bot, z0))
    cuts = []
    for c, d in [((0, 0), 5 / 8 * IN + 0.4), (SP, 0.5 * IN + 0.4), (S1, 5 / 16 * IN + 0.4), (S2, 5 / 16 * IN + 0.4),
                 (CL, 3 / 8 * IN + 0.3)] + [(m, 0.5 * IN + 0.4) for m in (M1, M2, M3, M4)]:
        cuts.append(cyl(d / 2, z0 - 1, z1 + 1, c))
    if pocket_side:
        sgn = pocket_side
        zf0, zf1 = (z_floor, ZS + 1) if sgn > 0 else (-ZS - 1, -z_floor)
        cuts.append(slab(pocket, zf0, zf1, tol=0.15))
        zr0, zr1 = (z_floor - recess_dp, z_floor + 0.5) if sgn > 0 else (-z_floor - 0.5, -z_floor + recess_dp)
        cuts.append(cyl(recess_d / 2, zr0, zr1))
        # 1/8" hole for the spring's wood leg
        lx, ly = 14.5 * math.cos(math.radians(LEG_W)), 14.5 * math.sin(math.radians(LEG_W))
        zl0, zl1 = (z_floor - recess_dp - 8, z_floor - recess_dp + 0.5) if sgn > 0 else (-z_floor + recess_dp - 0.5, -z_floor + recess_dp + 8)
        cuts.append(cyl(1.7, zl0, zl1, (lx, ly)))
    else:
        cuts.append(cq.Solid.makeCylinder(2.0, 42, V(ret_eye[0], y_bot - 1, 0), V(0, 1, 0)))   # 5/32" screw-eye pilot
    for c_ in cuts:
        s = s.cut(c_)
    return s

# the claw-lock hole is laser-cut at 8 mm and reamed to 3/8" at assembly: model the reamed hole
from shapely.geometry import Point as _Pt
_ream = _Pt(CL).buffer(3 / 8 * IN / 2 + 0.05, resolution=64)
claw3, frame3 = claw.difference(_ream), frame.difference(_ream)
LEG_ANG = math.degrees(math.atan2(LEG[1], LEG[0]))     # claw leg hole angle
TOR_FRAC = 100.0                                       # wood leg sits ~100 deg round from the claw leg (drilled at assembly)
LEG_W = LEG_ANG - TOR_FRAC
bt = board_t
add("Stock, near 2×6", 1, "stock_n", lambda: stock_part(ZS - bt, ZS, +1), color="wood", group="stock")
add("Stock, ¾″ plywood core", 1, "stock_p", lambda: stock_part(-ZS + bt, ZS - bt, 0), color="ply", group="stock")
add("Stock, far 2×6", 1, "stock_f", lambda: stock_part(-ZS, -ZS + bt, -1), color="wood", group="stock")

# ---- per side: everything is built for the near side (+z) and mirrored for the far side
def mirror_z(s):
    return s.mirror("XY")

E = dict(tor=30, lay_in=58, lay_out=74, pins=98, wash=112, spacer=126, fr_in=176, fr_out=190)

def side(sg):
    nm = "near" if sg > 0 else "far"
    mz = (lambda f: f) if sg > 0 else (lambda f: (lambda: mirror_z(f())))
    ez = lambda d: (0, 0, sg * d)
    # torsion spring (opposite hands left and right: the mirror does that)
    def tor_spring():
        r = tor_D / 2
        z0 = z_floor - recess_dp + 0.6 + tor_wire / 2
        coil, a0, ztop = helix_spring(r, tor_wire, z0, tor_coils + TOR_FRAC / 360, LEG_ANG)
        lr = 14.5
        th1, th0 = math.radians(LEG_ANG), math.radians(a0)
        top_leg = rod((r * math.cos(th1), r * math.sin(th1), ztop), (lr * math.cos(th1), lr * math.sin(th1), ztop), tor_wire / 2) \
            .fuse(rod((lr * math.cos(th1), lr * math.sin(th1), ztop), (lr * math.cos(th1), lr * math.sin(th1), z_in + t - 1), tor_wire / 2))
        thw = math.radians(LEG_W)
        bot_leg = rod((r * math.cos(th0), r * math.sin(th0), z0), (lr * math.cos(thw), lr * math.sin(thw), z0), tor_wire / 2) \
            .fuse(rod((lr * math.cos(thw), lr * math.sin(thw), z0), (lr * math.cos(thw), lr * math.sin(thw), z0 - 7), tor_wire / 2))
        return coil.fuse(top_leg).fuse(bot_leg)
    add(f"Torsion spring, ¾″ ID ({'LH' if sg > 0 else 'RH'}), {nm} side", 6, f"tor_{nm}", mz(tor_spring),
        explode=ez(E["tor"]), color="spring", group=nm)
    # claw and sear layers
    for li, (key, z0, z1) in enumerate([("in", z_in, z_c), ("out", z_c, z_out)]):
        add(f"Claw layer ({'inner' if li == 0 else 'outer'}), {nm} side", 3, f"claw_{key}_{nm}",
            mz(lambda z0=z0, z1=z1: slab(claw3, z0, z1)), explode=ez(E["lay_" + key]), color="steel", group=nm)
        add(f"Sear and trigger-arm layer ({'inner' if li == 0 else 'outer'}), {nm} side", 4, f"sear_{key}_{nm}",
            mz(lambda z0=z0, z1=z1: slab(sear, z0, z1)), explode=ez(E["lay_" + key]), color="steelD", group=nm)
    # roll pins (slotted), five per side
    def rollpin():
        p = tube(4.76 / 2, 3.3 / 2, z_in, z_out)
        return p.cut(cq.Solid.makeBox(0.9, 4, t + 2, V(-0.45, 0.6, z_in - 1)))
    for i, c in enumerate([TIE1, TIE2, TS1, TS2, TS3]):
        add(f"Roll pin ³⁄₁₆″ × ¼″, {nm} side", 5, f"rollpin_{nm}", mz(rollpin), pos=(c[0], c[1], 0),
            explode=ez(E["pins"]), color="pin", group=nm)
    # thrust washers
    add(f"Thrust washer 1⁄32″, ⅝″ ID, {nm} side", 7, f"tw58_{nm}", mz(lambda: tube(13.5, 8.2, z_out, ZS)),
        explode=ez(E["wash"]), color="washer", group=nm)
    add(f"Thrust washer 1⁄32″, ½″ ID, {nm} side", 7, f"tw12_{nm}", mz(lambda: tube(11.0, 6.6, z_out, ZS)), pos=(SP[0], SP[1], 0),
        explode=ez(E["wash"]), color="washer", group=nm)
    # stop spacers
    for c in (S1, S2):
        add(f"Stop spacer ½″ OD × 5⁄16″, {nm} side", 8, f"spacer_{nm}", mz(lambda: tube(tube_r, 4.2, z_floor, ZS)), pos=(c[0], c[1], 0),
            explode=ez(E["spacer"]), color="tube", group=nm)
    # frame plate pair
    for key, z0, z1 in [("in", FR[0], FR[0] + frame_t / 2), ("out", FR[0] + frame_t / 2, FR[1])]:
        add(f"Frame plate layer ({'inner' if key == 'in' else 'outer'}), {nm} side", 2, f"frame_{key}_{nm}",
            mz(lambda z0=z0, z1=z1: slab(frame3, z0, z1)), explode=ez(E["fr_" + key]), color="frame", group=nm)

side(+1)
side(-1)

# ---- through-bolts: heads near side, nyloc nuts far side
#  key: (centre, dia, length, head across-flats, head h, nut h, washer OD, grade, label, num)
BOLTS = [
    ("axle", (0, 0), 5 / 8 * IN, 5.5 * IN, 15 / 16 * IN, 10.0, 17.5, 1.3125 * IN, "g8", "Claw axle ⅝″-11 × 5½″ Grade 8", 9),
    ("pivot", SP, 0.5 * IN, 5.5 * IN, 0.75 * IN, 8.0, 15.0, 1.0625 * IN, "g8", "Sear pivot ½″-13 × 5½″ Grade 8", 10),
] + [(f"mount{i + 1}", m, 0.5 * IN, 5.5 * IN, 0.75 * IN, 8.0, 15.0, 1.5 * IN, "g5", f"Mount bolt ½″-13 × 5½″ Grade 5 (M{i + 1})", 11)
     for i, m in enumerate((M1, M2, M3, M4))] + [
    ("stop1", S1, 5 / 16 * IN, 5.5 * IN, 0.5 * IN, 5.2, 8.5, 0.6875 * IN, "zinc", "Stop bolt 5/16″-18 × 5½″ (overtravel)", 12),
    ("stop2", S2, 5 / 16 * IN, 5.5 * IN, 0.5 * IN, 5.2, 8.5, 0.6875 * IN, "zinc", "Stop bolt 5/16″-18 × 5½″ (open)", 12),
]
z_fr_out_exp = FR[1] + E["fr_out"]                    # outer face of the exploded near frame plate
for key, c, d, L, af, hh, nh, wod, col, label, num in BOLTS:
    seat = FR[1] + HW                                  # under-head face, assembled
    off_b = z_fr_out_exp + 18 + HW - seat + L          # bolt tip clears the exploded plate
    add(label, num, f"bolt_{d:.2f}_{L:.0f}_{af:.2f}", lambda d=d, L=L, af=af, hh=hh: bolt(d, L, af, hh),
        pos=(c[0], c[1], seat), explode=(0, 0, off_b), color=col, rng=(0, 0.6), group="bolts")
    add(f"Washer under head ({label.split(' ')[0].lower()} {label.split(' ')[1].lower()})", 16, f"washer_{wod:.1f}_{d:.2f}",
        lambda wod=wod, d=d: washer_(wod, d + 0.8, HW), pos=(c[0], c[1], FR[1]),
        explode=(0, 0, z_fr_out_exp + 8 - FR[1]), color="washer", rng=(0.1, 0.7), group="bolts")
    add(f"Washer under nut ({label.split(' ')[0].lower()} {label.split(' ')[1].lower()})", 16, f"washer_{wod:.1f}_{d:.2f}",
        lambda wod=wod, d=d: washer_(wod, d + 0.8, HW), pos=(c[0], c[1], -FR[1] - HW),
        explode=(0, 0, -(z_fr_out_exp + 8 - FR[1])), color="washer", rng=(0.1, 0.7), group="nuts")
    add(f"Nyloc nut ({label.split(' ')[0].lower()} {label.split(' ')[1].lower()})", 16, f"nut_{d:.2f}_{af:.2f}",
        lambda d=d, af=af, nh=nh: nyloc(d, af, nh), pos=(c[0], c[1], -FR[1] - HW),
        explode=(0, 0, -(z_fr_out_exp + 26 - FR[1])), color="nut", rng=(0, 0.6), group="nuts")

# ---- crossbar under the stock
cb = crossbar
add("Crossbar bolt 5/16″-18 × 4½″", 13, "xbar_bolt", lambda: bolt(5 / 16 * IN, 4.5 * IN, 0.5 * IN, 5.2),
    pos=(cb[0], cb[1], z_out), explode=(0, 0, E["lay_out"] + 4.5 * IN + 30), color="zinc", rng=(0, 0.6), group="crossbar")
add("Crossbar nyloc nut", 16, "xbar_nut", lambda: nyloc(5 / 16 * IN, 0.5 * IN, 8.5),
    pos=(cb[0], cb[1], -z_out), explode=(0, 0, -(E["lay_out"] + 30)), color="nut", rng=(0, 0.6), group="crossbar")
add("Crossbar tube ½″ OD × 81 mm", 14, "xbar_tube", lambda: tube(tube_r, 4.2, -z_in, z_in),
    pos=(cb[0], cb[1], 0), explode=(0, -40, 0), color="tube", group="crossbar")

# ---- claw-lock ball-lock pin (handle near side)
def ball_lock():
    grip = 4.5 * IN
    shaft = cyl(3 / 8 * IN / 2, -grip, 0)
    tipc = cyl(3 / 8 * IN / 2, -grip - 5, -grip).fuse(ball((0, 0, -grip - 5), 3 / 8 * IN / 2))
    balls = ball((4.3, 0, -grip + 3), 2.2).fuse(ball((-4.3, 0, -grip + 3), 2.2))
    knob = cyl(7.9, 0, 6).fuse(cyl(6.0, 6, 14)).fuse(cyl(4.0, 14, 19))
    ring = cq.Solid.makeTorus(15, 1.6, V(0, 15 + 4.0, 19), V(1, 0, 0))
    return shaft.fuse(tipc).fuse(balls).fuse(knob).fuse(ring).clean()
add("Claw-lock ball-lock pin ⅜″, 4½″ grip", 15, "balllock", ball_lock, pos=(CL[0], CL[1], FR[1]),
    explode=(0, 0, z_fr_out_exp + 40 + 4.5 * IN - FR[1]), color="red", rng=(0, 0.55), group="lock")

# ---- return spring, screw eye, lanyard (assembled: latched, so the crossbar is where catch_gen puts it)
eye_c = (ret_eye[0], ret_eye[1], 0.0)
def screw_eye():
    ring = cq.Solid.makeTorus(6.5, 1.75, V(0, 0, 0), V(0, 0, 1))
    shank = cq.Solid.makeCylinder(3.175, 40, V(0, 6.5, 0), V(0, 1, 0))
    tip = cq.Solid.makeCone(3.175, 0.4, 6, V(0, 46.5, 0), V(0, 1, 0))
    return ring.fuse(shank).fuse(tip).clean()
add("¼″ screw eye", 18, "eye", screw_eye, pos=eye_c, explode=(0, -150, 0), color="eye", rng=(0.2, 0.9), group="spring")

def ret_spring():
    a = V(cb[0], cb[1], 0.0); b = V(eye_c[0], eye_c[1], 0.0)
    ax = (b - a); L = ax.Length; u = ax.normalized()
    r_cb = tube_r + 0.8                     # loop round the crossbar tube
    r_eh = 3.4                              # loop through the screw-eye ring
    body0, body1 = r_cb + 2.5, L - 6.5 - r_eh - 1.0
    r_coil, wd = 4.2, 1.2
    coils = (body1 - body0) / (wd * 1.08)
    s, _, _ = helix_spring(r_coil, wd, body0, coils, 0.0)
    # hooks: open loops (tori) at each end, in the plane of the spring axis
    h0 = cq.Solid.makeTorus(r_cb, wd / 2, V(0, 0, 0), V(1, 0, 0))          # wraps the tube (tube axis = global z = local x)
    h1 = cq.Solid.makeTorus(r_eh, wd / 2, V(0, 0, L - 6.5), V(0, 1, 0))     # hooks the eye's ring wire
    s = s.fuse(h0).fuse(h1).fuse(rod((0, 0, r_cb), (0, 0, body0), wd / 2)).fuse(rod((0, 0, body1), (0, 0, L - 6.5 - r_eh), wd / 2))
    # local z -> direction u, origin at the crossbar centre
    ang = math.degrees(math.atan2(u.y, u.x))
    s = s.rotate(V(0, 0, 0), V(0, 1, 0), 90)            # z -> +x
    s = s.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    return s.translate(a)
add("Trigger-return spring", 17, "retspring", ret_spring, explode=(0, -70, 0), color="spring", rng=(0.2, 0.9), group="spring")

def lanyard():
    zk = 16.0                                            # tied round the tube beside the spring hook
    knot = cq.Solid.makeTorus(tube_r + 2.6, 2.5, V(cb[0], cb[1], zk), V(0, 0, 1))
    a0 = math.radians(235)
    p0 = (cb[0] + (tube_r + 2.6) * math.cos(a0), cb[1] + (tube_r + 2.6) * math.sin(a0), zk)
    pts = [p0, (cb[0] - 30, cb[1] - 40, zk), (cb[0] - 75, cb[1] - 75, zk), (cb[0] - 135, cb[1] - 95, zk)]
    s = knot
    for p, q in zip(pts[:-1], pts[1:]):
        r = rod(p, q, 2.5).fuse(ball(q, 2.5))
        s = s.fuse(r)
    return s
add("Lanyard", 19, "lanyard", lanyard, explode=(0, -40, 0), color="cord", group="crossbar")

print("parts", len(parts), "unique shapes", len(shapes))

# ---------------------------------------------------------------- STEP: assembled and exploded, Z up
def build_assy(exploded):
    root = cq.Assembly(name="ballista_catch_exploded" if exploded else "ballista_catch",
                       loc=cq.Location(V(0, 0, 0), V(1, 0, 0), 90))
    used = {}
    for p in parts:
        n = p["name"]
        used[n] = used.get(n, 0) + 1
        uname = n if used[n] == 1 else f"{n} #{used[n]}"
        uname = uname.replace("″", "in").replace("⅝", "5/8").replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4") \
            .replace("⅜", "3/8").replace("³⁄₁₆", "3/16").replace("⁄", "/").replace("×", "x")
        off = p["explode"] if exploded else (0, 0, 0)
        loc = V(p["pos"][0] + off[0], p["pos"][1] + off[1], p["pos"][2] + off[2])
        h = COLORS[p["color"]].lstrip("#")
        col = cq.Color(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)
        root.add(shapes[p["key"]], name=uname, loc=cq.Location(loc), color=col)
    return root

for exploded, fn in [(False, "out/catch_assembly.step"), (True, "out/catch_exploded.step")]:
    a = build_assy(exploded)
    try:
        a.export(fn)
    except AttributeError:
        a.save(fn)
    print(fn, os.path.getsize(fn))

# ---------------------------------------------------------------- meshes for the web viewer (+ GLB)
mesh = {}
for k, s in shapes.items():
    coarse = k.startswith(("tor", "retspring"))
    vs, tris = s.tessellate(0.25 if coarse else 0.08, 0.9 if coarse else 0.35)
    mesh[k] = (np.array([[v.x, v.y, v.z] for v in vs], dtype=np.float32), np.array(tris, dtype=np.uint32))

ntri = sum(len(m[1]) for m in mesh.values())
print("triangles (unique)", ntri)
web = {
    "units": "mm",
    "colors": COLORS,
    "shapes": {k: {"p": np.round(v * 20).astype(int).ravel().tolist(), "i": f.ravel().tolist()} for k, (v, f) in mesh.items()},
    "q": 20,
    "parts": parts,
    "stock_len_in": round((STOCK_X[1] - STOCK_X[0]) / IN, 1),
}
json.dump(web, open("out/catch_3d.json", "w"), separators=(",", ":"))
print("out/catch_3d.json", os.path.getsize("out/catch_3d.json"))

try:
    import trimesh
    sc = trimesh.Scene()
    for i, p in enumerate(parts):
        v, f = mesh[p["key"]]
        h = COLORS[p["color"]].lstrip("#")
        m = trimesh.Trimesh(vertices=v + np.array(p["pos"]) + np.array(p["explode"]), faces=f, process=False)
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=[int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255])
        sc.add_geometry(m, node_name=f"{i:03d} {p['name']}")
    sc.export("out/catch_exploded.glb")
    print("out/catch_exploded.glb", os.path.getsize("out/catch_exploded.glb"))
except Exception as e:
    print("glb skipped:", e)
