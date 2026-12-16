"""Isometric exploded view of the catch, every part and fastener, from the same geometry as catch_gen.py.
Writes out/exploded_view.svg (standalone, with parts list) and out/exploded.json (SVG for the page + parts list)."""
import io, contextlib, math, json
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())
from shapely.geometry import Polygon, Point, LineString
from shapely import affinity

C30 = math.cos(math.radians(30))
def P3(x, y, z):                      # 3D (mm) -> SVG (x right, y down); iso view from front-left-above
    return (C30 * (x - z), -y + 0.5 * (x + z))
def proj(g, z):
    return affinity.affine_transform(g, [C30, 0, 0.5, -1, -C30 * z, 0.5 * z])

def path(g):
    if g.is_empty: return ""
    g = g.simplify(0.12, preserve_topology=True)
    geoms = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    out = []
    for p in geoms:
        for ring in [p.exterior] + list(p.interiors):
            cs = list(ring.coords)[:-1]
            if len(cs) < 3: continue
            out.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in cs) + "Z")
    return "".join(out)

COL = dict(  # face, side
    claw=("#8fb0cf", "#4d6b89"), sear=("#6283a5", "#33506d"), frame=("#d3dae2", "#8e9aa7"),
    bolt=("#b9c0c7", "#6c7680"), nut=("#a3abb4", "#5f6872"), washer=("#cdd3d9", "#7d8790"),
    pin=("#9aa2ab", "#56606a"), tube=("#b0b8c0", "#66707a"), red=("#e0475b", "#9c1c2c"),
    wood=("#ead5aa", "#b8955c"), ply=("#e2c995", "#b8955c"))
items = []          # (order, svg)
def add(order, svg): items.append((order, svg))

def prism(order, g, z0, z1, kind, step=0.7):
    face, side = COL[kind]
    n = max(2, int(math.ceil((z1 - z0) / step)) + 1)
    sil = unary_union([proj(g, z0 + (z1 - z0) * i / (n - 1)) for i in range(n)])
    add(order, f'<path d="{path(sil)}" fill="{side}" stroke="#1d2a38" stroke-width=".45" fill-rule="evenodd"/>'
               f'<path d="{path(proj(g, z1))}" fill="{face}" stroke="#1d2a38" stroke-width=".45" fill-rule="evenodd"/>')

def cyl(order, c, r, z0, z1, kind, hole=0.0):
    face, side = COL[kind]
    e0, e1 = proj(Point(c).buffer(r, resolution=24), z0), proj(Point(c).buffer(r, resolution=24), z1)
    top = Point(c).buffer(r, resolution=24)
    if hole: top = top.difference(Point(c).buffer(hole, resolution=24))
    add(order, f'<path d="{path(unary_union([e0, e1]).convex_hull)}" fill="{side}" stroke="#1d2a38" stroke-width=".45"/>'
               f'<path d="{path(proj(top, z1))}" fill="{face}" stroke="#1d2a38" stroke-width=".45" fill-rule="evenodd"/>')

def hexagon(c, R):
    return Polygon([(c[0] + R * math.cos(math.radians(30 + 60 * k)), c[1] + R * math.sin(math.radians(30 + 60 * k))) for k in range(6)])

def hexprism(order, c, R, z0, z1, kind, hole=0.0):
    face, side = COL[kind]
    h = hexagon(c, R)
    sil = unary_union([proj(h, z0), proj(h, z1)]).convex_hull
    top = h.difference(Point(c).buffer(hole, resolution=24)) if hole else h
    add(order, f'<path d="{path(sil)}" fill="{side}" stroke="#1d2a38" stroke-width=".45"/>'
               f'<path d="{path(proj(top, z1))}" fill="{face}" stroke="#1d2a38" stroke-width=".45" fill-rule="evenodd"/>')

def polyline(order, pts3, stroke, w, extra=""):
    pp = LineString([P3(*p) for p in pts3]).simplify(0.08) if len(pts3) > 2 else LineString([P3(*p) for p in pts3])
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pp.coords)
    add(order, f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" {extra}/>')

# ------------------------------------------------------------------ layout along Z (the bolt axis). +Z = near side.
ZS = z_face                         # stock faces at +-ZS
Z = dict(tor=(62, 70), lay1=(84, 84 + t / 2), lay2=(98, 98 + t / 2), pins=(114, 114 + t),
         wash=(132, 132 + washer), spacer=(146, 146 + pocket_d), frame=(215, 215 + frame_t),
         uw=(240, 242.4), bolt0=256)
def zr(key, side):
    a, b = Z[key]
    return (a, b) if side > 0 else (-b, -a)

stock_x0, stock_x1 = -222.0, 142.0
B = dict(  # fastener columns: centre, shank dia, length, head across-flats, head h, nut h, washer OD, label
    axle=((0, 0), 15.875, 139.7, 23.8, 10.0, 17.5, 33.3),
    pivot=(SP, 12.7, 139.7, 19.05, 8.0, 15.0, 27.0),
    m1=(M1, 12.7, 139.7, 19.05, 8.0, 15.0, 38.1), m2=(M2, 12.7, 139.7, 19.05, 8.0, 15.0, 38.1),
    m3=(M3, 12.7, 139.7, 19.05, 8.0, 15.0, 38.1), m4=(M4, 12.7, 139.7, 19.05, 8.0, 15.0, 38.1),
    s1=(S1, 7.94, 139.7, 12.7, 5.2, 8.5, 17.5), s2=(S2, 7.94, 139.7, 12.7, 5.2, 8.5, 17.5),
    xbar=(crossbar, 7.94, 114.3, 12.7, 5.2, 8.5, 17.5),
)

# centre lines through every column, drawn first so they show only in the gaps
for k, (c, d, L, af, hh, nh, wod) in list(B.items()) + [("lock", (CL, 9.5, 114, 0, 0, 0, 0))]:
    zmin = -(Z["uw"][1] + 6 + nh) if k != "lock" else -Z["frame"][1]
    zmax = Z["bolt0"] + L + hh
    a, b = P3(c[0], c[1], zmin), P3(c[0], c[1], zmax)
    add(-9999, f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#7a8691" stroke-width=".35" stroke-dasharray="7 2 1.5 2"/>')

# ------------------------------------------------------------------ the stock (one piece, middle), near face, top, front end
def stock():
    yt, yb = y_top, y_bot
    face = box(stock_x0, yb, stock_x1, yt)
    opening = pocket
    holes_face = unary_union([Point(m).buffer(6.35, resolution=24) for m in (M1, M2, M3, M4)])
    out = []
    # top face (y = yt): polygon in (x, z) with the pocket notches at both edges
    top = box(stock_x0, -ZS, stock_x1, ZS)
    for s_ in (1, -1):
        top = top.difference(box(TOPC[0], min(s_ * z_floor, s_ * ZS), TOPC[1], max(s_ * z_floor, s_ * ZS)))
    tp = affinity.affine_transform(top, [C30, -C30, 0.5, 0.5, 0, -yt])     # (x,z) -> svg
    out.append(f'<path d="{path(tp)}" fill="#f2e2bf" stroke="#8a6a3a" stroke-width=".5"/>')
    for z_ in (-ZS + board_t, ZS - board_t):     # glue lines on the top
        a, b = P3(stock_x0, yt, z_), P3(stock_x1, yt, z_)
        out.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#a88a55" stroke-width=".4"/>')
    # front end (x = stock_x1): rectangle in (z, y), laminations
    def endrect(z0, z1, fill):
        pts = [P3(stock_x1, yb, z0), P3(stock_x1, yb, z1), P3(stock_x1, yt, z1), P3(stock_x1, yt, z0)]
        return f'<path d="M{"L".join(f"{x:.2f} {y:.2f}" for x, y in pts)}Z" fill="{fill}" stroke="#8a6a3a" stroke-width=".5"/>'
    out += [endrect(-ZS, -ZS + board_t, "#dcc08e"), endrect(-ZS + board_t, ZS - board_t, "#d2b47e"), endrect(ZS - board_t, ZS, "#dcc08e")]
    # near face with the pocket
    f = proj(face.difference(opening).difference(holes_face), ZS)
    out.append(f'<path d="{path(proj(opening, ZS))}" fill="#8c6a3c" stroke="none"/>')                 # pocket walls
    flo = proj(opening, z_floor).intersection(proj(opening, ZS))
    out.append(f'<path d="{path(flo)}" fill="#c9a56b" stroke="#7a5a2e" stroke-width=".35"/>')          # pocket floor
    rec = Point(0, 0).buffer(recess_d / 2, resolution=32)
    out.append(f'<path d="{path(proj(rec, z_floor))}" fill="#a98654" stroke="#8a6a3a" stroke-width=".35"/>')
    out.append(f'<path d="{path(proj(rec, z_floor - recess_dp).intersection(proj(rec, z_floor)))}" fill="#cdb07c"/>')
    for c, d in [((0, 0), 15.875), (SP, 12.7), (S1, 7.94), (S2, 7.94), (CL, 9.5)]:
        out.append(f'<path d="{path(proj(Point(c).buffer(d / 2, resolution=24), z_floor - (recess_dp if c == (0, 0) else 0)))}" fill="#3b2f20"/>')
    out.append(f'<path d="{path(f)}" fill="#ead5aa" stroke="#8a6a3a" stroke-width=".5" fill-rule="evenodd"/>')
    for m in (M1, M2, M3, M4):
        out.append(f'<path d="{path(proj(Point(m).buffer(6.35, resolution=24), ZS - 1.5))}" fill="#3b2f20"/>')
    a, b = P3(stock_x0, yb, ZS - board_t), P3(stock_x0, yt, ZS - board_t)
    add(0, "".join(out))
TOPC = (pocket.intersection(box(-999, y_top - 0.5, 999, y_top + 1)).bounds[0], pocket.intersection(box(-999, y_top - 0.5, 999, y_top + 1)).bounds[2])
stock()

# ------------------------------------------------------------------ the two mirror-image halves
def side_parts(s):
    o = 1 if s > 0 else -1
    k = lambda zz: (zz[0] + zz[1]) / 2 * 10
    # torsion spring: helix round the axle, legs straight out
    z0, z1 = zr("tor", s); R = tor_D / 2
    pts = [(R * math.cos(a_ / 18 * math.pi), R * math.sin(a_ / 18 * math.pi), z0 + (z1 - z0) * a_ / (36 * tor_coils)) for a_ in range(36 * tor_coils + 1)]
    pts = [(R + 3.5, 0, z0 - 4)] + [(R, 0, z0)] + pts + [(LEG[0], LEG[1], z1), (LEG[0], LEG[1], z1 + 4)]
    polyline(k((z0, z1)), pts, "#2b3036", 1.3)
    # two layers of claw and sear, roll pins between
    for key in ("lay1", "lay2") if s > 0 else ("lay2", "lay1"):
        a_, b_ = zr(key, s)
        prism(k((a_, b_)) + (-80 + SP[0] + SP[1]) / 100, sear, a_, b_, "sear")
        prism(k((a_, b_)) + 0.5, claw, a_, b_, "claw")
    a_, b_ = zr("pins", s)
    for c in [TIE1, TIE2]:
        cyl(k((a_, b_)) + (c[0] + c[1]) / 1000, c, 2.38, a_, b_, "pin")
    for c in [TS1, TS2, TS3]:
        cyl(k((a_, b_)) + (c[0] + c[1]) / 1000, c, 2.38, a_, b_, "pin")
    a_, b_ = zr("wash", s)
    cyl(k((a_, b_)), (0, 0), 13.5, a_, b_ + 0.6, "washer", hole=8.0)
    cyl(k((a_, b_)) - 0.1, SP, 11.0, a_, b_ + 0.6, "washer", hole=6.4)
    a_, b_ = zr("spacer", s)
    for c in (S2, S1):
        cyl(k((a_, b_)) + (c[0] + c[1]) / 1000, c, tube_r, a_, b_, "tube", hole=4.1)
    a_, b_ = zr("frame", s)
    prism(k((a_, b_)), frame, a_, b_, "frame", step=0.9)
for s in (-1, 1):
    side_parts(s)

# ------------------------------------------------------------------ fasteners: bolts pulled out to the near side, nuts to the far side
for k_, (c, d, L, af, hh, nh, wod) in B.items():
    R = af / math.sqrt(3)
    zw0, zw1 = Z["uw"]
    if k_ != "xbar":
        cyl(zw1 * 10 + (c[0] + c[1]) / 1000, c, wod / 2, zw0, zw1, "washer", hole=d / 2 + 0.4)               # washer under the head
        cyl(-zw1 * 10 + (c[0] + c[1]) / 1000, c, wod / 2, -zw1, -zw0, "washer", hole=d / 2 + 0.4)            # washer under the nut
    zt = Z["bolt0"]
    o = 2000 + (c[0] + c[1]) / 100
    cyl(o, c, d / 2, zt, zt + L, "bolt")
    hexprism(o + 0.001, c, R, zt + L, zt + L + hh, "bolt")
    zn1 = -(zw1 + 6); zn0 = zn1 - nh
    hexprism(zn1 * 10 + (c[0] + c[1]) / 1000, c, R, zn0, zn1, "nut", hole=d / 2)
    # nyloc collar
    cyl(zn1 * 10 + 0.002 + (c[0] + c[1]) / 1000, c, R * 0.82, zn0 - nh * 0.35, zn0, "nut", hole=d / 2)

# crossbar tube between the arms, under the stock
gz = gap / 2
cyl(-300, crossbar, tube_r, -gz, gz, "tube", hole=4.1)
# claw-lock ball-lock pin with its ring
zl = Z["bolt0"]
cyl(2000 + (CL[0] + CL[1]) / 100, CL, 4.76, zl, zl + 114.3, "red")
cyl(2000.01 + (CL[0] + CL[1]) / 100, CL, 9.5, zl + 114.3, zl + 124, "red")
ring = [(CL[0] + 15 * math.cos(a) , CL[1] + 15 * math.sin(a), zl + 131) for a in [i / 40 * 2 * math.pi for i in range(41)]]
polyline(2000.02 + (CL[0] + CL[1]) / 100, ring, "#c62337", 2.2)
# return spring: crossbar -> screw eye, and the eye pulled down out of the bottom
eye = (ret_eye[0], y_bot - 80, 0.0)
A3 = (crossbar[0], crossbar[1], 0.0); B3 = (eye[0] - 5, eye[1], 0.0)
ax_ = [B3[i] - A3[i] for i in range(3)]; Lr = math.sqrt(sum(v * v for v in ax_)); ax_ = [v / Lr for v in ax_]
e1 = (ax_[1], -ax_[0], 0.0); e1n = math.hypot(*e1); e1 = tuple(v / e1n for v in e1)
e2 = (ax_[1] * e1[2] - ax_[2] * e1[1], ax_[2] * e1[0] - ax_[0] * e1[2], ax_[0] * e1[1] - ax_[1] * e1[0])
coil = []
for i in range(0, 1201):
    sx = 12 + (Lr - 24) * i / 1200; th = i / 1200 * 2 * math.pi * 52
    coil.append(tuple(A3[j] + ax_[j] * sx + 3.2 * (math.cos(th) * e1[j] + math.sin(th) * e2[j]) for j in range(3)))
polyline(-200, [A3, tuple(A3[j] + ax_[j] * 12 for j in range(3))] + coil + [B3], "#2b3036", 0.9)
ring = [(eye[0] + 5 * math.cos(a), eye[1] + 5 * math.sin(a), 0) for a in [i / 30 * 2 * math.pi for i in range(31)]]
polyline(-199, ring, "#56606a", 1.6)
polyline(-199, [(eye[0], eye[1] + 5, 0), (eye[0], eye[1] + 38, 0)], "#56606a", 2.4)
a_, b_ = P3(eye[0], eye[1] + 40, 0), P3(eye[0], y_bot, 0)
add(-198, f'<line x1="{a_[0]:.2f}" y1="{a_[1]:.2f}" x2="{b_[0]:.2f}" y2="{b_[1]:.2f}" stroke="#7a8691" stroke-width=".35" stroke-dasharray="7 2 1.5 2"/>')
# lanyard
lan = [(crossbar[0], crossbar[1], 0), (crossbar[0] - 12, crossbar[1] - 35, 0), (crossbar[0] - 45, crossbar[1] - 70, 0)]
polyline(-250, lan, "#d7263d", 1.6)

# ------------------------------------------------------------------ callouts
PARTS = [
    (1, "Stock (2×6 | ¾″ ply | 2×6), 5⁄16″ pocket each face", "1"),
    (2, "Frame plate layer, ⅛″ steel", "4"),
    (3, "Claw layer, ⅛″ steel", "4"),
    (4, "Sear and trigger-arm layer, ⅛″ steel", "4"),
    (5, "Roll pin, ³⁄₁₆″ × ¼″", "10"),
    (6, "Torsion spring, ¾″ ID (one LH, one RH)", "2"),
    (7, "Thrust washer, 1⁄32″: ⅝″ ID and ½″ ID", "2 + 2"),
    (8, "Stop spacer, ½″ OD × 5⁄16″ steel", "4"),
    (9, "Claw axle, ⅝″-11 × 5½″ Grade 8", "1"),
    (10, "Sear pivot, ½″-13 × 5½″ Grade 8", "1"),
    (11, "Mount bolt, ½″-13 × 5½″ Grade 5, large washers", "4"),
    (12, "Stop bolt, 5/16″-18 × 5½″", "2"),
    (13, "Crossbar bolt, 5/16″-18 × 4½″", "1"),
    (14, "Crossbar tube, ½″ OD × 81 mm (3³⁄₁₆″)", "1"),
    (15, "Claw-lock ball-lock pin, ⅜″ × 4½″ grip", "1"),
    (16, "Nyloc nut (plus a washer each end)", "9"),
    (17, "Trigger-return spring", "1"),
    (18, "¼″ screw eye", "1"),
    (19, "Lanyard", "1"),
]
def side_pt(c, zz): return P3(c[0], c[1], zz)
lay = lambda k_: Z[k_][1]
ANCH = {   # part -> (3D anchor, balloon position in SVG units)
    1: ((stock_x1 - 25, y_bot + 25, ZS), (215, 215)),
    2: ((-100, -5, lay("frame")), (-330, -20)),
    3: ((22, 36, lay("lay2")), (-55, -95)),
    4: ((SP[0], SP[1] + 8, lay("lay2")), (-205, -55)),
    5: ((TIE1[0], TIE1[1], lay("pins")), (-25, 115)),
    6: ((tor_D / 2, 2, -Z["tor"][0]), (5, -180)),
    7: ((0, 13.5, lay("wash")), (-135, -85)),
    8: ((S1[0], S1[1] - 6.35, lay("spacer")), (-10, 165)),
    9: ((0, -11, Z["bolt0"] + 139.7 + 10), (-345, 290)),
    10: ((SP[0], SP[1] - 9, Z["bolt0"] + 139.7 + 8), (-440, 245)),
    11: ((M3[0], M3[1] + 9, Z["bolt0"] + 139.7 + 8), (-495, 105)),
    12: ((S2[0], S2[1] + 6, Z["bolt0"] + 139.7 + 5), (-425, 130)),
    13: ((crossbar[0], crossbar[1] - 6, Z["bolt0"] + 114.3 + 5), (-420, 370)),
    14: ((crossbar[0], crossbar[1] - 6.35, 25), (-80, 245)),
    15: ((CL[0], CL[1] + 15, Z["bolt0"] + 131), (-318, 108)),
    16: ((M2[0], M2[1] - 11, -(Z["uw"][1] + 6) - 15), (320, 60)),
    17: ((20, -196, 0), (25, 290)),
    18: ((eye[0] + 5, eye[1], 0), (120, 300)),
    19: ((crossbar[0] - 40, crossbar[1] - 65, 0), (-35, 250)),
}
def callouts(scale=1.0):
    o = []
    for n, (p3, (dx, dy)) in ANCH.items():
        ax, ay = P3(*p3); bx, by = dx, dy
        o.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#15181d" stroke-width=".5"/>'
                 f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="1.3" fill="#15181d"/>'
                 f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="7.5" fill="#fff" stroke="#15181d" stroke-width=".8"/>'
                 f'<text x="{bx:.1f}" y="{by + 3.1:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" font-family="Inter,Helvetica,Arial,sans-serif" fill="#15181d">{n}</text>')
    return "".join(o)

items.sort(key=lambda it: it[0])
body = "".join(s_ for _, s_ in items)
# bounds from every coordinate in the body plus balloons
import re
nums = [float(v) for v in re.findall(r"-?\d+\.\d+", body)]
xs = []; ys = []
for m in re.finditer(r"(-?\d+\.\d+) (-?\d+\.\d+)", body):
    xs.append(float(m.group(1))); ys.append(float(m.group(2)))
for n, (p3, (dx, dy)) in ANCH.items():
    xs += [dx - 9, dx + 9]; ys += [dy - 9, dy + 9]
X0, X1, Y0, Y1 = min(xs) - 6, max(xs) + 6, min(ys) - 6, max(ys) + 6
W, H = X1 - X0, Y1 - Y0
svg_page = (f'<svg viewBox="{X0:.0f} {Y0:.0f} {W:.0f} {H:.0f}" class="explode" role="img" aria-label="Isometric exploded view of the catch: '
            'the stock with its side pocket in the middle; on each side the torsion spring, two layers each of claw and sear with roll pins between, thrust washers, '
            'stop spacers and the frame plate; all bolts pulled out to the near side and their nuts to the far side; the crossbar, return spring, screw eye and lanyard below.">'
            + body + callouts() + "</svg>")
# standalone: drawing on the left, parts list on the right
LW = 250
rows = "".join(f'<text x="{X1 + 16:.0f}" y="{Y0 + 40 + i * 15:.0f}" font-size="8" font-family="Inter,Helvetica,Arial,sans-serif" fill="#15181d">'
               f'<tspan font-weight="700">{n}</tspan><tspan x="{X1 + 34:.0f}">{t_}</tspan><tspan x="{X1 + LW - 4:.0f}" text-anchor="end" fill="#59616c">× {q}</tspan></text>'
               for i, (n, t_, q) in enumerate(PARTS))
svg_file = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0:.0f} {Y0 - 30:.0f} {W + LW + 20:.0f} {H + 30:.0f}" width="{(W + LW + 20) * 3:.0f}" height="{(H + 30) * 3:.0f}">'
            f'<rect x="{X0:.0f}" y="{Y0 - 30:.0f}" width="{W + LW + 20:.0f}" height="{H + 30:.0f}" fill="#fff"/>'
            f'<text x="{X0 + 8:.0f}" y="{Y0 - 10:.0f}" font-size="14" font-weight="700" font-family="Inter,Helvetica,Arial,sans-serif" fill="#15181d">Ballista string catch: exploded view (isometric, to scale)</text>'
            + body + callouts()
            + f'<text x="{X1 + 16:.0f}" y="{Y0 + 20:.0f}" font-size="10" font-weight="700" font-family="Inter,Helvetica,Arial,sans-serif" fill="#15181d">Parts</text>'
            + rows + "</svg>")
open("out/exploded_view.svg", "w").write(svg_file)
json.dump({"svg": svg_page, "parts": PARTS}, open("out/exploded.json", "w"))
print("ok", round(W), round(H), len(items))
