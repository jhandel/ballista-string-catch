"""Builds the drawing data for the design page from the same geometry as catch_gen.py."""
import json, sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())

def sp(g, tol=0.12):
    g = g.simplify(tol)
    if g.is_empty: return ""
    geoms = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    out = []
    for p in geoms:
        for ring in [p.exterior] + list(p.interiors):
            cs = list(ring.coords)[:-1]
            out.append("M" + "L".join(f"{x:.1f} {-y:.1f}" for x, y in cs) + "Z")
    return "".join(out)

def string_x(a):
    c = rot_claw(claw_outline, a)
    x = 120.0
    while x > -40 and not Point(x, h).buffer(string_d / 2).intersects(c):
        x -= 0.2
    return round(x + 0.2, 1)

def anchor(g):
    p = g.representative_point(); return [round(p.x, 1), round(-p.y, 1)]

states = {}
for key, a, b, pins, sx in [
    ("safe", 0, 0, True, 1.0),
    ("ready", 0, 0, False, 1.0),
    ("fired", open_angle, beta_rel, False, 95.0),
    ("cocking", 25, sear_rest(25), False, None),
]:
    if sx is None: sx = string_x(a)
    cl = rot_claw(claw, a); se = rot_sear(sear, b); cb = rot_sear(Point(crossbar), b)
    finger = rot_claw(Point(-15, rear_tip - 6), a)
    arm_end = rot_sear(Point(arm_bot[0], arm_bot[1] + 30), b)
    sear_lbl = rot_sear(Point(SP[0] - 2, SP[1] + 20), b)
    states[key] = {
        "claw": sp(cl), "cb": [round(cb.x, 1), round(-cb.y, 1)], "leg": [round(rot_claw(Point(LEG), a).x, 1), round(-rot_claw(Point(LEG), a).y, 1)],
        "ret": [[round(ret_state(b)[0][0], 1), round(-ret_state(b)[0][1], 1)], [round(ret_eye[0], 1), round(-ret_eye[1], 1)]],
        "sear": sp(se), "pins": pins, "sx": sx,
        "lab": {"claw": [round(finger.x, 1), round(-finger.y, 1)],
                "arm": [round(arm_end.x, 1), round(-arm_end.y, 1)],
                "sear": [round(sear_lbl.x, 1), round(-sear_lbl.y, 1)]},
    }

data = {
    "frame": sp(frame), "states": states, "h": h, "sr": string_d / 2, "br": bolt_d / 2,
    "tubes": {k: [round(c[0], 1), round(-c[1], 1)] for k, c in
              {"S1": S1, "S2": S2}.items()},
    "mounts": [[round(m[0], 1), round(-m[1], 1)] for m in (M1, M2, M3, M4)],
    "stock": [round(-y_top, 1), round(-y_bot, 1)], "pocket": sp(pocket), "pk": [round(PX0, 1), round(PX1, 1)],
    "recess": round(recess_d / 2, 2), "tor": round(tor_D / 2, 2),
    "tr": tube_r, "SP": [round(SP[0], 1), round(-SP[1], 1)],
    "CL": [round(CL[0], 1), round(-CL[1], 1)],
    "plates": {"claw": sp(claw, 0.08), "sear": sp(sear, 0.08), "frame": sp(frame, 0.08)},
    "bounds": {k: [round(x, 1) for x in v.bounds] for k, v in [("claw", claw), ("sear", sear), ("frame", frame)]},
    "forces": report["forces"], "stress": report["stress_MPa"], "params": {
        "beta_rel": beta_rel, "break": report["params"]["break_deg"],
        "takeup": report["params"]["release_takeup_max_deg"], "eng": r_lobe - nose_tip_r,
        "width": round(stock_w + 2 * frame_t, 1), "gap": gap,
        "travel": round(L_arm * math.radians(report["params"]["break_deg"]))},
    "checks": report["checks"],
}
s = json.dumps(data, separators=(",", ":"))
open("out/page_data.json", "w").write(s)
print(len(s), data["bounds"], data["params"])
