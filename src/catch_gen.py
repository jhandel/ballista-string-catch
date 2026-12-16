"""
Ballista string catch - parametric generator.

Side view coordinates (mm): origin = claw axle, +X = toward the bow (forward),
+Y = up. The string pulls the claw toward +X. Claw "opens" (releases) by
rotating clockwise (top goes forward). Sear releases by rotating clockwise.

Everything that carries string load is flat steel plate (laser cut / waterjet)
plus steel pins and tubes. Printed parts locate, space, and form the trigger.

Run:  python catch_gen.py      -> writes out/*.dxf, out/*.stl, out/*.svg, out/report.json
"""
import json, math, os, subprocess
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
import ezdxf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ params
IN = 25.4
string_d   = 12.7        # 1/2" polyester double-braid arborist rope
bolt_d     = 28.575      # 1" yellow PEX gas pipe, measured 1.125" OD
t          = 6.35        # claw and sear plate thickness: two 1/8" layers stacked
frame_t    = 6.35        # frame plate thickness: two 1/8" layers stacked (everything cut from 1/8" sheet)
washer     = 0.8         # 1/32" nylon or brass shim washer between each moving plate and its frame plate
h          = 25.0        # string centre height above claw axle (bolt bottom clears the 5/8" axle)
throat_w   = round(string_d + 3.3, 1)   # rope flattens under load
front_tip  = h + 12.0    # top of the holding finger
rear_tip   = h + 28.0    # top of the trip finger
r_disc     = 38.0
r_lobe     = 56.0        # outer radius of the sear lobe
r_floor    = 44.0        # notch floor radius
face_ang   = -115.0      # where the engagement face sits on the claw (deg)
face_r     = 50.0
bias       = 3.0         # sear "hook" angle, deg (load pulls sear INTO engagement)
lobe_start = -50.0
notch_end  = -150.0
open_angle = 55.0        # claw rotation from latched to fully open
overtravel = 4.0         # claw may over-rotate this far past latch while cranking
tube_r     = IN / 4      # 1/2" OD stop tubes
stop_r     = 52.0
L_s        = 50.0        # sear pivot to engagement point
nose_tip_r = 45.5
L_arm      = 160.0       # trigger arm length below sear pivot
F_design   = 4448.0      # N  (1000 lbf string force at the catch)
mu_face    = 0.10        # greased / moly hardened steel
mu_pivot   = 0.12

stock_w    = 3.75 * IN   # laminated stock: 2x6 + 3/4" plywood + 2x6, left SOLID in the middle
stock_d    = 5.5 * IN    # actual depth of a 2x6
board_t    = 1.5 * IN    # each 2x6
ply_t      = stock_w - 2 * board_t   # the plywood core
axle_d     = 5 / 8 * IN  # claw axle (spans the stock: 5/8" Grade 8)
pin_d      = 1 / 2 * IN  # sear pivot (1/2" Grade 8)
y_top      = h - bolt_d / 2          # top of stock = track the bolt rides on
y_bot      = y_top - stock_d
# SIDE-POCKET LAYOUT: one claw + one sear on each outside face of the stock, each in a shallow pocket
# routed with a pattern bit; the frame plate bolts over the pocket as its lid.
pocket_d   = 5 / 16 * IN                 # pocket depth = plate stack 1/4" + washer + clearance
z_face     = stock_w / 2                 # side face of the stock
z_floor    = z_face - pocket_d           # pocket floor
z_c        = z_floor + (pocket_d - t - washer) + t / 2   # centre plane of each claw / sear pair
gap        = round(2 * (z_c - t / 2), 1)  # clear space between the left and right claws (bolt + draw hook run here)
r_bit      = IN / 4                      # 1/2" top-bearing pattern bit
recess_d   = 1.375 * IN                  # Forstner recess around the axle for the claw's torsion spring
recess_dp  = 3 / 8 * IN                  # its depth below the pocket floor

def P2(a_deg, r):
    a = math.radians(a_deg)
    return (r * math.cos(a), r * math.sin(a))

def sector(a0, a1, r, n=90, r0=0.0):
    pts = [P2(a0 + (a1 - a0) * i / n, r) for i in range(n + 1)]
    if r0 <= 0:
        pts.append((0, 0))
    else:
        pts += [P2(a1 + (a0 - a1) * i / n, r0) for i in range(n + 1)]
    return Polygon(pts)

def circ(c, r, res=64):
    return Point(c).buffer(r, resolution=res)

def rot_claw(g, a):  # a = claw opening angle (CW positive)
    return affinity.rotate(g, -a, origin=(0, 0))

def unit(a_deg):
    a = math.radians(a_deg)
    return (math.cos(a), math.sin(a))

# ------------------------------------------------------------------ engagement face
F0 = P2(face_ang, face_r)
tan_ang = face_ang - 90 + 360 if face_ang - 90 < -180 else face_ang - 90  # CW tangent
tan_ang = (face_ang - 90) % 360            # direction the claw face moves when opening
n_ang = tan_ang - bias                     # face normal (claw -> sear), tilted for positive sear
n = unit(n_ang)
d = unit(n_ang - 90 + 180)                 # along the face, pointing inward (toward axle)
# make sure d points inward
if d[0] * F0[0] + d[1] * F0[1] > 0:
    d = (-d[0], -d[1])

def face_pt(s):
    return (F0[0] + s * d[0], F0[1] + s * d[1])

BIG = 500
claw_side = Polygon([face_pt(-BIG), face_pt(BIG),
                     (face_pt(BIG)[0] - BIG * n[0], face_pt(BIG)[1] - BIG * n[1]),
                     (face_pt(-BIG)[0] - BIG * n[0], face_pt(-BIG)[1] - BIG * n[1])])

# ------------------------------------------------------------------ claw plate
disc = circ((0, 0), r_disc, 128)
front_x    = 23.0        # front edge of the holding finger
front = Polygon([(throat_w / 2, 15), (front_x, 15), (front_x, front_tip - 3), (front_x - 3, front_tip),
                 (throat_w / 2, front_tip)])
rear = Polygon([(-throat_w / 2, 15), (-throat_w / 2, rear_tip), (-19, rear_tip),
                (-27, rear_tip - 10), (-27, 15)])
throat = unary_union([box(-throat_w / 2, h, throat_w / 2, 200), circ((0, h), throat_w / 2)])
lobe = sector(lobe_start, face_ang - 15, r_lobe, 120).intersection(claw_side)
floor = sector(face_ang + 5, notch_end, r_floor, 60)
taper = Polygon([(0, 0), P2(notch_end, r_floor), P2(notch_end - 15, r_disc)])
claw_outline = unary_union([disc, front, rear, lobe, floor, taper]).difference(throat)
# fill sharp inside corners (stress risers) except at the engagement face
claw_outline = claw_outline.buffer(1.5, resolution=16).buffer(-1.5, resolution=16)
claw_outline = unary_union([claw_outline, lobe]).difference(throat)

claw_holes = {
    "axle":      ((0, 0), axle_d + 0.2),     # 5/8" pivot bolt
    "pin_1":     (P2(-30, 30), 4.7),         # 3/16" x 1/4" roll pin: holds the two 1/8" layers together, flush both faces
    "pin_2":     (P2(-125, 30), 4.7),
    "claw_lock": (P2(-170, 26), 8.0),        # cut undersize, ream 3/8" through frame+claw+stock at assembly
    "spring_leg": (P2(40, 14.5), 3.5),       # torsion-spring leg (spring sits in a recess in the pocket floor)
}

TIE1, TIE2 = claw_holes["pin_1"][0], claw_holes["pin_2"][0]
LEG = claw_holes["spring_leg"][0]

tangent = unit(tan_ang)
E = P2(face_ang, face_r)
SP = (E[0] + L_s * tangent[0], E[1] + L_s * tangent[1])        # sear pivot
# nose: front face lies on the claw face
s_tip = face_r - nose_tip_r
A = face_pt(s_tip)                 # inner tip on face
B = face_pt(-(r_lobe + 4 - face_r))  # outer end of face (beyond lobe)
nose_len = 10.0
C = (B[0] + nose_len * n[0], B[1] + nose_len * n[1])
D = (A[0] + nose_len * n[0], A[1] + nose_len * n[1])
nose = Polygon([A, B, C, D])
u_arm = ((SP[0] - E[0]) / L_s, (SP[1] - E[1]) / L_s)        # from E toward pivot
# solid arm from the outer end of the nose back to the pivot boss, kept outside the lobe circle
B2 = (B[0] - 9 * d[0], B[1] - 9 * d[1])
C2 = (C[0] - 9 * d[0], C[1] - 9 * d[1])
body = unary_union([Polygon([B, C, C2, B2]), circ(SP, 14)]).convex_hull.difference(circ((0, 0), r_lobe + 2.5))
TS1 = (SP[0], SP[1] - 24.0)
TS2 = (SP[0] + 0.55 * (C2[0] - SP[0]), SP[1] + 0.55 * (C2[1] - SP[1]))   # on the arm, toward the nose
tab = unary_union([circ(SP, 14), circ(TS1, 9)]).convex_hull
tie2 = circ(TS2, 8)
sear_outline = unary_union([nose, body, tab, tie2])
sear_outline = sear_outline.buffer(0.6, resolution=16).buffer(-0.6, resolution=16)
sear_outline = unary_union([sear_outline, nose])
sear_holes = {"pivot": (SP, pin_d + 0.2), "tie_1": (TS1, 6.6), "tie_2": (TS2, 6.6)}

def rot_sear(g, b):
    return affinity.rotate(g, -b, origin=SP)

# ------------------------------------------------------------------ sear + trigger arm: ONE steel part (two 1/8" layers)
# Each side has its own sear; its arm runs down the pocket and out the bottom of the stock.
# A crossbar under the stock bolts the two arms together, so both sears always move as one.
arm_w = 22.0
arm_bot = (SP[0], SP[1] - L_arm)
TS3 = (SP[0], SP[1] - 95.0)                       # extra roll pin down the arm
arm = unary_union([box(SP[0] - arm_w / 2, arm_bot[1], SP[0] + arm_w / 2, SP[1]), circ(arm_bot, arm_w / 2 + 2)])
sear_outline = unary_union([sear_outline, arm]).buffer(3, resolution=16).buffer(-3, resolution=16)
sear_outline = unary_union([sear_outline, nose])
sear_holes = {"pivot": (SP, pin_d + 0.2), "pin_1": (TS1, 4.7), "pin_2": (TS2, 4.7), "pin_3": (TS3, 4.7),
              "crossbar": (arm_bot, 8.4)}       # 5/16" bolt through a 1/2" OD tube spanning the stock
crossbar = arm_bot
lanyard = arm_bot

# ------------------------------------------------------------------ stops, pocket, frame
S1 = P2(lobe_start + math.degrees(math.asin(tube_r / stop_r)) + overtravel, stop_r)   # overtravel stop
S2 = P2(face_ang - open_angle - math.degrees(math.asin(tube_r / stop_r)), stop_r)      # open stop
CL = claw_holes["claw_lock"][0]
tubes_claw_plane = unary_union([circ(S1, tube_r), circ(S2, tube_r)])   # 1/2" OD x 5/16" sleeves on through-bolts
claw_sweep = unary_union([rot_claw(claw_outline, a) for a in range(-int(overtravel), int(open_angle) + 1)])
sear_sweep = unary_union([rot_sear(sear_outline, b) for b in range(-2, 19)])
sweep = unary_union([claw_sweep, sear_sweep, tubes_claw_plane, circ((0, 0), 12), circ(SP, 11)])
stock_box = box(-999, y_bot, 999, y_top)

def r_open(g, r):
    return g.buffer(-r, resolution=32).buffer(r, resolution=32)
pk_clear = 3.0
pocket_full = sweep.buffer(pk_clear, resolution=32).buffer(12, resolution=32).buffer(-12, resolution=32)
pocket_full = r_open(pocket_full, r_bit + 0.05)
if not pocket_full.contains(sweep.buffer(1.0)):        # a convex corner got rounded in: give it the bit radius instead
    pocket_full = unary_union([pocket_full, sweep.buffer(r_bit + 0.1, resolution=32)])
pocket = pocket_full.intersection(stock_box)              # what is actually cut out of each face
pocket_tpl = pocket_full.intersection(box(-999, y_bot - 14, 999, y_top + 14))   # template window, runs out past both edges
PX0, _, PX1, _ = pocket.bounds
M1, M2 = (PX1 + 22, y_top - 26), (PX1 + 22, y_top - 96)
M3, M4 = (PX0 - 22, y_top - 26), (PX0 - 22, y_top - 96)
for _ in range(40):          # slide each mount clear of the pocket wall (>= 10 mm of wood around the hole)
    M1 = (M1[0] + 1, M1[1]) if pocket.distance(Point(M1)) < 16.6 else M1
    M2 = (M2[0] + 1, M2[1]) if pocket.distance(Point(M2)) < 16.6 else M2
    M3 = (M3[0] - 1, M3[1]) if pocket.distance(Point(M3)) < 16.6 else M3
    M4 = (M4[0] - 1, M4[1]) if pocket.distance(Point(M4)) < 16.6 else M4

frame_holes = {
    "axle":       ((0, 0), axle_d + 0.2),
    "sear_pivot": (SP, pin_d + 0.2),
    "stop_over":  (S1, 8.4),    # 5/16" through-bolt across the whole stock; 1/2" OD sleeve in each pocket
    "stop_open":  (S2, 8.4),
    "claw_lock":  (CL, 8.0),    # ream 3/8" at assembly, through frame + claw + stock together
    "mount_1":    (M1, 13.2),   # 1/2" through-bolts, straight through the solid stock
    "mount_2":    (M2, 13.2),
    "mount_3":    (M3, 13.2),
    "mount_4":    (M4, 13.2),
}
boss = {"axle": 18, "sear_pivot": 15, "stop_over": 12, "stop_open": 12, "claw_lock": 12,
        "mount_1": 17, "mount_2": 17, "mount_3": 17, "mount_4": 17}
frame_outline = unary_union([circ(c, boss[k]) for k, (c, _) in frame_holes.items()]).convex_hull
frame_outline = frame_outline.intersection(box(-500, -500, 500, 15.0))
frame_outline = frame_outline.buffer(-3, resolution=16).buffer(3, resolution=16)

# ------------------------------------------------------------------ helpers
def with_holes(outline, holes):
    g = outline
    for c, dia in holes.values():
        g = g.difference(circ(c, dia / 2))
    return g

claw = with_holes(claw_outline, claw_holes)
sear = with_holes(sear_outline, sear_holes)
frame = with_holes(frame_outline, frame_holes)

report = {"checks": [], "params": {}}

def check(name, ok, detail=""):
    report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))

def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]

# ------------------------------------------------------------------ hole ligaments
lig_bad = []
for pname, outline, holes in [("claw", claw_outline, claw_holes), ("sear", sear_outline, sear_holes),
                              ("frame", frame_outline, frame_holes)]:
    for k, (c, dia) in holes.items():
        lig = outline.exterior.distance(Point(c)) - dia / 2
        if not (lig >= 3.5 and outline.contains(Point(c))):
            lig_bad.append(f"{pname}.{k} {lig:.1f}")
        report.setdefault("ligaments", {})[f"{pname}.{k}"] = round(lig, 1)
check("every hole has >= 3.5 mm of steel around it", not lig_bad, ", ".join(lig_bad))

# ------------------------------------------------------------------ kinematics (each side; both sides identical)
ov = claw_outline.intersection(sear_outline).area
check("latched: claw/sear overlap ~0", ov < 0.5, f"{ov:.2f} mm^2")
check("latched: claw clear of stop sleeves", claw_outline.intersection(tubes_claw_plane).area < 0.01)
check("latched: sear clear of sleeves", sear_outline.intersection(tubes_claw_plane).area < 0.01)

def sear_clear_at(beta):
    s = rot_sear(sear_outline, beta)
    for a in [x * 0.5 for x in range(0, int(open_angle * 2) + 1)]:
        if rot_claw(claw_outline, a).intersection(s).area > 0.01:
            return False
    return True
beta_rel = next(b / 2 for b in range(0, 80) if sear_clear_at(b / 2))
check("release: sear rotation needed", beta_rel < 25, f"{beta_rel:.1f} deg")
trig_travel = L_arm * math.radians(beta_rel)
report["params"]["sear_release_deg"] = beta_rel
report["params"]["trigger_travel_mm"] = round(trig_travel, 1)

hits = [a for a in [x * 0.5 for x in range(0, int(open_angle * 2))]
        if rot_claw(claw_outline, a).intersection(tubes_claw_plane).area > 0.01]
check("opening sweep clear of sleeves", not hits, f"first hit {hits[0] if hits else '-'}")
end_gap = rot_claw(claw_outline, open_angle).distance(circ(S2, tube_r))
check("open stop contacts claw at full open", end_gap < 0.6, f"gap {end_gap:.2f}")
over_gap = rot_claw(claw_outline, -overtravel).distance(circ(S1, tube_r))
check("overtravel stop contacts at -overtravel", over_gap < 0.6, f"gap {over_gap:.2f}")

def sear_rest(a):
    """Sear drops (CCW) under the return spring until it touches the claw. Scan down from clear."""
    c = rot_claw(claw_outline, a)
    b = 40.0
    while b > -10 and rot_sear(sear_outline, b - 0.1).intersection(c).area < 0.02:
        b -= 0.1
    return round(b, 2)
ride = [(a, sear_rest(a)) for a in [open_angle - i for i in range(0, int(open_angle + overtravel) + 1)]]
report["cocking_curve"] = ride
latched_rest = sear_rest(-overtravel)
check("sear drops fully into notch at overtravel", latched_rest < 0.5, f"sear angle {latched_rest:.2f} deg")
def pushback(b):
    s = rot_sear(sear_outline, b); a = 0.0
    while rot_claw(claw_outline, a).intersection(s).area > 0.02 and a > -15:
        a -= 0.05
    return a
pb = [(b, pushback(b)) for b in range(0, int(beta_rel) + 1)]
report["params"]["release_takeup_max_deg"] = min(x for _, x in pb)
report["params"]["break_deg"] = next(b for b, x in pb if x == 0 and b > 0)
check("release take-up small (crisp break)", min(x for _, x in pb) > -1.0,
      f"claw pushed back max {min(x for _, x in pb):.2f} deg, breaks at {report['params']['break_deg']} deg sear")

# ------------------------------------------------------------------ claw spring: torsion spring around the axle
# Sits in a 1-3/8" Forstner recess in the pocket floor. One leg in a 1/8" hole in the wood, the other in the
# claw's spring_leg hole. Wound so it always turns the claw OPEN (CW). Left and right are opposite hands.
tor_open, tor_k = 120.0, 1.2          # N*mm at full open, N*mm per degree
tor_wire, tor_coils = 1.2, 6           # music wire, coils (model spring for the check)
def tor(a):
    return tor_open + tor_k * (open_angle - a)
tor_D = 19.05 + tor_wire               # 3/4" ID
wind = (tor(-overtravel)) / tor_k      # degrees wound from free at the tightest point
id_min = tor_D * tor_coils / (tor_coils + wind / 360) - tor_wire
sig = 32 * tor(-overtravel) / (math.pi * tor_wire ** 3) * 1.08
check("claw torsion spring: turns claw open everywhere, coils clear the 5/8\" axle, stress OK",
      tor(open_angle) > 80 and id_min > axle_d * 1.06 and sig < 1400,
      f"{tor(open_angle):.0f}-{tor(-overtravel):.0f} N*mm, wound ID {id_min:.1f} mm, {sig:.0f} MPa")
leg_r = math.hypot(*LEG)
check("spring leg reaches the claw inside the recess", leg_r + tor_wire < recess_d / 2 - 0.4 and leg_r - 1.75 > tor_D / 2,
      f"leg at r {leg_r:.1f}, coil r {tor_D / 2:.1f}, recess r {recess_d / 2:.1f}")

# rope must hit the TRIP finger first when cranked into an open claw (closing torque)
co = rot_claw(claw_outline, open_angle)
x = 150.0
while not Point(x, h).buffer(string_d / 2).intersects(co):
    x -= 0.1
from shapely.geometry import LineString
from shapely.ops import nearest_points
cp = nearest_points(co, Point(x, h))[0]
nrm = (cp.x - x, cp.y - h); m = math.hypot(*nrm); nrm = (nrm[0] / m, nrm[1] / m)
check("rope closes an open claw (hits trip finger)", cross((cp.x, cp.y), nrm) > 0,
      f"first contact at ({cp.x:.1f},{cp.y:.1f})")

# ------------------------------------------------------------------ trigger-return spring: crossbar -> screw eye
ret_pin = crossbar
ret_eye = (round(M2[0] + 24.0), y_bot - 15.0)   # 1/4" screw eye in the bottom centreline, just ahead of the front mount bolts; ring ~5/8" below the wood
ret_free, ret_k, ret_pre = 150.0, 0.12, 4.0          # model spring: 150 mm over hooks, 0.12 N/mm, 4 N initial tension
def ret_force(L):
    return ret_pre + ret_k * max(0.0, L - ret_free)
def ret_state(b):
    q = rot_sear(Point(ret_pin), b); L = math.hypot(ret_eye[0] - q.x, ret_eye[1] - q.y)
    u = ((ret_eye[0] - q.x) / L, (ret_eye[1] - q.y) / L)
    lev = cross((q.x - SP[0], q.y - SP[1]), u)       # + = CCW = sear in
    return (q.x, q.y), L, lev, ret_force(L) * lev
rs = [ret_state(b) for b in [x / 2 for x in range(-4, 37)]]
check("return spring pulls both sears in over the whole trigger stroke", all(r[2] > 100 for r in rs),
      f"lever {min(r[2] for r in rs):.0f}-{max(r[2] for r in rs):.0f} mm")
rs_hit = [r for r in rs if LineString([r[0], ret_eye]).buffer(6.5).difference(circ(ret_eye, 8)).intersection(stock_box).area > 0.05]
check("return spring runs clear below the stock", not rs_hit)
cb_top = max(rot_sear(circ(crossbar, tube_r), b).bounds[3] for b in range(-2, 19))
check("crossbar stays below the stock over the whole stroke", cb_top < y_bot - 10, f"top of tube {y_bot - cb_top:.0f} mm below wood")
eye_shank = box(ret_eye[0] - 4, y_bot, ret_eye[0] + 4, y_bot + 45)
thru = unary_union([circ(c, d / 2) for k, (c, d) in frame_holes.items()])
check("screw eye misses every through-bolt", eye_shank.distance(thru) > 5, f"{eye_shank.distance(thru):.0f} mm")
def ovl(a, b):
    return rot_claw(claw, a).intersection(rot_sear(sear, b)).area
rd = dict(ride)
push = []
for a in range(15, int(open_angle) + 1, 10):
    bi = rd[a] - 0.4
    dOa = (ovl(a + 0.2, bi) - ovl(a - 0.2, bi)) / 0.4; dOb = (ovl(a, bi + 0.2) - ovl(a, bi - 0.2)) / 0.4
    M_in = ret_state(rd[a])[3] / 2                 # each sear gets half the return-spring moment
    push.append((a, M_in * dOa / dOb, tor(a)))
check("fired claw stays open (sear on round lobe, no closing push)", all(q[1] > -0.25 * q[2] for q in push),
      f"worst {min(q[1] for q in push):.0f} vs torsion spring {min(q[2] for q in push):.0f} N*mm")
rl = [ret_state(b)[1] for b in (-1.7, 17)]
report["params"]["return_spring"] = {"eye": [round(ret_eye[0], 1), round(ret_eye[1], 1)], "pin": [round(ret_pin[0], 1), round(ret_pin[1], 1)],
    "length_mm": [round(rl[0]), round(rl[1])], "force_lbf": [round(ret_force(rl[0]) / 4.448, 1), round(ret_force(rl[1]) / 4.448, 1)],
    "sear_moment_latched_Nm": round(ret_state(0)[3] / 1000, 2),
    "adds_to_lanyard_lbf": round(ret_state(report["params"]["break_deg"])[3] / L_arm / 4.448, 1)}
report["params"]["torsion_spring"] = {"open_inlbf": round(tor(open_angle) / 113, 2), "latched_inlbf": round(tor(0) / 113, 2),
    "wire_in": round(tor_wire / IN, 3), "coils": tor_coils, "id_in": 0.75, "preload_deg_at_open": round(tor(open_angle) / tor_k)}

# ------------------------------------------------------------------ envelopes: bolt, hook, rope, pocket, wood
hook_w = 2.0 * IN
check("bolt and draw hook run between the claws", gap > max(bolt_d, hook_w) + 20,
      f"{gap:.1f} mm clear between claws vs bolt {bolt_d:.1f}, hook {hook_w:.0f}")
check("frame below string plane", frame_outline.bounds[3] <= h - string_d / 2 - 3)
axle_hw_r = 0.65 * IN                   # SAE washer under the axle nut
check("axle nut and washer below the rope", axle_hw_r < h - string_d / 2 - 1.5, f"{h - string_d / 2 - axle_hw_r:.1f} mm")
check("pocket holds every moving part with clearance", pocket_full.contains(sweep.buffer(1.0)),
      f"min clearance {min(pocket_full.exterior.distance(Point(p)) for p in sweep.buffer(0.01).exterior.coords):.1f} mm")
ro = r_open(pocket_full, r_bit - 0.05)
check("pocket can be routed with a 1/2\" pattern bit (no corner tighter than the bit)",
      pocket_full.symmetric_difference(ro).area < 2.0, f"{pocket_full.symmetric_difference(ro).area:.2f} mm^2 unreachable")
check("mount bolts in solid wood (>= 10 mm from the pocket, inside the stock)",
      all(pocket.distance(Point(m)) >= 16.5 and y_bot + 15 < m[1] < y_top - 15 for m in (M1, M2, M3, M4)),
      f"min {min(pocket.distance(Point(m)) - 6.6 for m in (M1, M2, M3, M4)):.1f} mm of wood")
check("stop sleeves sit inside the pocket", pocket.contains(tubes_claw_plane))
check("claw-lock pin clear of the sear sweep", sear_sweep.distance(circ(CL, 4.8)) > 1.0, f"{sear_sweep.distance(circ(CL, 4.8)):.1f} mm")
check("spring recess clear of claw-lock and stop holes",
      circ((0, 0), recess_d / 2).distance(unary_union([circ(CL, 4.8), circ(S1, 4.2), circ(S2, 4.2)])) > 3.0)
check("wood left behind the pocket", board_t - pocket_d - recess_dp >= 15, f"{board_t - pocket_d - recess_dp:.1f} mm under the recess, {board_t - pocket_d:.1f} mm under the pocket")
report["params"]["arm_below_stock_mm"] = round(y_bot - sweep.bounds[1], 1)

# ------------------------------------------------------------------ forces
def forces(F):
    C = face_pt((s_tip + 0) / 2 - (r_lobe - face_r) / 2)     # middle of engaged band
    N = (F * h) / cross(C, (-n[0], -n[1]))
    r = (C[0] - SP[0], C[1] - SP[1])
    M_N = cross(r, (N * n[0], N * n[1]))
    outward = (C[0] / math.hypot(*C), C[1] / math.hypot(*C))
    M_f = cross(r, (-mu_face * N * outward[0], -mu_face * N * outward[1]))
    M_p = mu_pivot * N * (9.525 / 2)
    M_need = M_N + M_f + M_p
    T = M_need / L_arm
    R_axle = math.hypot(F - N * n[0], -N * n[1])
    return dict(N=N, T=T, T_nofric=M_N / L_arm, R_axle=R_axle, M_N=M_N, C=C)

fd = forces(F_design)
check("sear is self-holding (load pushes it IN)", fd["M_N"] > 0, f"M={fd['M_N'] / 1000:.2f} N*m")
report["forces"] = []
for lbf in [300, 500, 750, 1000]:
    f = forces(lbf * 4.448)
    report["forces"].append({"string_lbf": lbf, "sear_load_lbf": round(f["N"] / 4.448),
                             "axle_load_lbf": round(f["R_axle"] / 4.448),
                             "trigger_pull_lbf": round(f["T"] / 4.448, 1)})
print(json.dumps(report["forces"], indent=1))

# stresses at design load; each side's claw (two layers = t) carries half the string
Nplate = fd["N"] / 2
eng = r_lobe - nose_tip_r
lever = t / 2 + washer + frame_t / 2       # plate centre to frame-plate centre (wood support ignored)
report["stress_MPa"] = {
    "sear_face_bearing": round(Nplate / (eng * t), 1),
    "front_finger_bending": round((F_design / 2) * (throat_w / 2) / (t * (front_x - throat_w / 2) ** 2 / 6), 1),
    "axle_bearing_in_plate": round((fd["R_axle"] / 2) / (axle_d * t), 1),
    "axle_bearing_in_frame_plate": round((fd["R_axle"] / 2) / (axle_d * frame_t), 1),
    "claw_lock_pin_shear_if_sear_fails": round((F_design * h / 26) / 2 / (math.pi * (9.525 / 2) ** 2), 1),
    "axle_bending": round((fd["R_axle"] / 2) * lever / (math.pi * axle_d ** 3 / 32), 1),
    "sear_pivot_bending": round((fd["N"] / 2) * lever / (math.pi * pin_d ** 3 / 32), 1),
    "axle_bearing_in_wood": round(fd["R_axle"] / (axle_d * 2 * z_floor), 1),
}
print(report["stress_MPa"])

# ------------------------------------------------------------------ outputs: DXF
def to_dxf(name, outline, holes):
    doc = ezdxf.new("R12", setup=False)
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    geoms = [outline] if outline.geom_type == "Polygon" else list(outline.geoms)
    for g in geoms:
        msp.add_polyline2d(list(g.exterior.coords), close=True)
    for c, dia in holes.values():
        msp.add_circle(c, dia / 2)
    doc.saveas(os.path.join(OUT, name))

to_dxf("steel_claw_plate_eighth_inch_x4.dxf", claw_outline, claw_holes)
to_dxf("steel_sear_trigger_plate_eighth_inch_x4.dxf", sear_outline, sear_holes)
to_dxf("steel_frame_plate_eighth_inch_x4.dxf", frame_outline, frame_holes)
for old in ["steel_sear_plate_eighth_inch_x4.dxf", "printed_sear_core_trigger.stl", "printed_sear_core_trigger.scad",
            "printed_thrust_washer.stl", "printed_thrust_washer.scad"]:
    if os.path.exists(os.path.join(OUT, old)):
        os.remove(os.path.join(OUT, old))

report["params"].update({
    "gap_mm": gap, "pocket_depth_mm": round(pocket_d, 2), "z_claw_mm": round(z_c, 2),
    "string_height_above_axle_mm": h, "sear_pivot": [round(SP[0], 1), round(SP[1], 1)],
    "engagement_mm": eng,
    "frame_bounds": [round(x, 1) for x in frame_outline.bounds],
    "claw_bounds": [round(x, 1) for x in claw_outline.bounds],
    "sear_bounds": [round(x, 1) for x in sear_outline.bounds],
    "frame_outer_width_mm": round(stock_w + 2 * frame_t, 1), "frame_t_mm": frame_t,
    "crossbar_tube_mm": round(gap, 1), "stop_sleeve_mm": round(pocket_d, 2),
    "pocket_mm": [round(x, 1) for x in pocket.bounds], "pocket_area_mm2": round(pocket.area),
    "wood_removed_cm3": round(2 * pocket.area * pocket_d / 1000, 1), "y_top": round(y_top, 2),
    "mounts": [[round(m[0], 1), round(m[1], 1)] for m in (M1, M2, M3, M4)],
    "holes": {"frame": {k: [round(c[0], 2), round(c[1], 2), dia] for k, (c, dia) in frame_holes.items()}},
})
json.dump(report, open(os.path.join(OUT, "report.json"), "w"), indent=1)
print(json.dumps(report["params"], indent=1))
print("PASS", sum(c["ok"] for c in report["checks"]), "FAIL", sum(not c["ok"] for c in report["checks"]))
