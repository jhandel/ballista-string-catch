"""Orthographic assembled views (plan + side elevation of the whole ballista, section A-A at the catch).
Uses the same geometry as catch_gen.py. Writes out/assembly.json with SVG strings for the page."""
import io, contextlib, json
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())

# ---------------- layout assumptions (inches) ----------------
L_stock   = 60.0     # stock length; rear end at X=0, front (prod end) at X=60; forward = right
prod_span = 48.0
prod_w    = 2.5      # leaf width (seen along the stock in plan)
prod_t    = 1.5      # pack thickness (assumed)
catch_from_front = 24.0   # prod face to claw throat (assumed; set by your draw)
bolt_len  = 24.0     # PEX bolt length (assumed)
Xc = L_stock - catch_from_front          # claw axle position
mm = 1 / 25.4
SW, SD = stock_w / IN, stock_d / IN       # stock width and depth, inches
Yr = SD + (h - y_top) * mm               # rope / bolt centre height above stock bottom

def P(pts):
    return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts) + "Z"

def gpath(g, fx, fy):
    g = g.simplify(0.2)
    geoms = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    out = ""
    for p in geoms:
        for ring in [p.exterior] + list(p.interiors):
            out += "M" + "L".join(f"{fx(x):.3f} {fy(y):.3f}" for x, y in list(ring.coords)[:-1]) + "Z"
    return out

def T(x, y, s, a="middle", size=1.05, cls=""):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{a}" {cls}>{s}</text>'

def dim_h(x1, x2, y, label, off=0.0):
    return (f'<line x1="{x1}" x2="{x2}" y1="{y}" y2="{y}" class="dim" marker-start="url(#ar)" marker-end="url(#ar)"/>'
            + T((x1 + x2) / 2, y - 0.45 + off, label, size=1.0))

def dim_v(x, y1, y2, label, a="end"):
    return (f'<line x1="{x}" x2="{x}" y1="{y1}" y2="{y2}" class="dim" marker-start="url(#ar)" marker-end="url(#ar)"/>'
            + T(x - 0.5 if a == "end" else x + 0.5, (y1 + y2) / 2 + 0.35, label, a=a, size=1.0))

# ============ PLAN (top) view: lateral Z up the page ============
# SVG y = -Z (+ offset), x = X
pz = lambda z: -z
plan = []
plan.append(f'<rect x="0" y="{-SW/2}" width="{L_stock}" height="{SW}" class="wood"/>')
# prod: flexed (solid) and braced (dashed) arcs, string attaches at tips
def prod_path(back):
    xf = L_stock + 0.05
    return (f'M{xf} {-prod_w/2*0} Q{xf + 0.0} {-prod_span/2*0.55} {xf - back} {-prod_span/2} '
            f'L{xf - back - prod_w} {-prod_span/2 + 0.4} Q{xf - prod_w} {-prod_span/2*0.55} {xf - prod_w} 0 '
            f'Q{xf - prod_w} {prod_span/2*0.55} {xf - back - prod_w} {prod_span/2 - 0.4} L{xf - back} {prod_span/2} '
            f'Q{xf} {prod_span/2*0.55} {xf} 0Z')
plan.append(f'<path d="{prod_path(1.0)}" class="ghost"/>')
plan.append(f'<path d="{prod_path(3.2)}" class="spring"/>')
tipX = L_stock + 0.05 - 3.2 - prod_w / 2
tipZ = prod_span / 2 - 0.5
btipX = L_stock + 0.05 - 1.0 - prod_w / 2
# frame plates on both outside faces of the stock
fx0, fy0, fx1, fy1 = frame_outline.bounds
for sgn in (1, -1):
    z0 = sgn * SW / 2
    plan.append(f'<rect x="{Xc + fx0*mm:.3f}" y="{min(pz(z0), pz(z0 + sgn*frame_t*mm)):.3f}" width="{(fx1-fx0)*mm:.3f}" height="{frame_t*mm:.3f}" class="steelD"/>')
# side pockets break out through the top face at the edges; claws sit in them
mx0_, _, mx1_, _ = pocket.bounds
top_cut = pocket.intersection(box(-999, y_top - 0.5, 999, y_top + 1)).bounds
for sgn in (1, -1):
    plan.append(f'<rect x="{Xc + top_cut[0]*mm:.3f}" y="{min(pz(sgn*SW/2), pz(sgn*z_floor*mm)):.3f}" width="{(top_cut[2]-top_cut[0])*mm:.3f}" height="{pocket_d*mm:.3f}" class="void"/>')
cx0, _, cx1, _ = claw_outline.bounds
for sgn in (1, -1):
    zc = sgn * z_c * mm
    plan.append(f'<rect x="{Xc + cx0*mm:.3f}" y="{-zc - t*mm/2:.3f}" width="{(cx1-cx0)*mm:.3f}" height="{t*mm:.3f}" class="steel"/>')
# PEX bolt
rope_x = Xc + (1.0) * mm
plan.append(f'<rect x="{rope_x + string_d/2*mm:.3f}" y="{-bolt_d/2*mm:.3f}" width="{bolt_len}" height="{bolt_d*mm:.3f}" class="pex"/>')
# string: braced (dashed) and drawn (solid)
zc_out = (z_c + t / 2) * mm
plan.append(f'<path d="M{btipX} {-tipZ} L{btipX} {tipZ}" class="rope ghostline"/>')
plan.append(f'<path d="M{tipX} {-tipZ} L{rope_x} {-zc_out} L{rope_x} {zc_out} L{tipX} {tipZ}" class="rope"/>')
# winch + draw line
plan.append(f'<rect x="1" y="-2.2" width="6" height="4.4" rx=".4" class="steelD"/>')
plan.append(f'<line x1="7" x2="{rope_x - 0.4}" y1="0" y2="0" class="draw"/>')
plan.append(T(4, -3.0, "crank winch"))
plan.append(T(Xc - 9, -4.0, "draw line (slack once latched)", a="middle"))
plan.append(T(tipX - 9, -tipZ + 3.4, "½″ rope at full draw", a="middle"))
plan.append(T(L_stock + 1.4, tipZ + 2.0, "48″ leaf spring prod", a="end"))
plan.append(T(Xc + 4, 4.3, "catch", a="middle"))
plan.append(T(rope_x + 13, 2.2 + 0.6, "1.125″ PEX bolt", a="middle"))
plan.append(dim_h(0, L_stock, prod_span / 2 + 3.2, "60″ stock"))
plan.append(dim_h(rope_x, L_stock, -prod_span / 2 - 2.0, f"{catch_from_front:.0f}″ prod to claw (assumed: set by your draw)"))
plan.append(dim_v(L_stock + 5.2, -prod_span / 2, prod_span / 2, "48″", a="start"))
plan.append(dim_v(-1.2, -SW / 2, SW / 2, "3¾″"))

# ============ SIDE elevation: Y up ============
OFF = prod_span / 2 + 24      # vertical offset below plan
sy = lambda y: OFF - y
side = []
side.append(f'<rect x="0" y="{sy(SD)}" width="{L_stock}" height="{SD}" class="wood"/>')
# side pocket outline (under the frame plate)
# prod end-on, saddle, eye and string
side.append(f'<rect x="{L_stock}" y="{sy(SD - 0.25):.3f}" width="{prod_w}" height="{prod_t}" class="spring"/>')
side.append(f'<rect x="{L_stock}" y="{sy(SD - 0.25 - prod_t):.3f}" width="{prod_w}" height="2.2" class="steelD"/>')
eyeY = SD - 0.25 - prod_t / 2
side.append(f'<circle cx="{tipX}" cy="{sy(eyeY)}" r=".55" class="steelD"/>')
side.append(f'<line x1="{tipX}" y1="{sy(eyeY)}" x2="{rope_x}" y2="{sy(Yr)}" class="rope"/>')
# PEX bolt on the track
side.append(f'<rect x="{rope_x + string_d/2*mm:.3f}" y="{sy(SD + bolt_d*mm):.3f}" width="{bolt_len}" height="{bolt_d*mm:.3f}" class="pex"/>')
# catch: true geometry, cocked
fxm = lambda x: Xc + x * mm
fym = lambda y: sy(SD + (y - y_top) * mm)
side.append(f'<path d="{gpath(frame, fxm, fym)}" class="frame" fill-rule="evenodd" opacity=".6"/>')
side.append(f'<path d="{gpath(pocket, fxm, fym)}" class="hidden"/>')
side.append(f'<path d="{gpath(claw, fxm, fym)}" class="steel" fill-rule="evenodd"/>')
side.append(f'<path d="{gpath(sear, fxm, fym)}" class="steelD" fill-rule="evenodd"/>')
side.append(f'<circle cx="{fxm(CL[0]):.3f}" cy="{fym(CL[1]):.3f}" r=".19" fill="var(--red)"/>')
side.append(f'<circle cx="{fxm(crossbar[0]):.3f}" cy="{fym(crossbar[1]):.3f}" r="{tube_r*mm:.3f}" class="bolt"/>')
# winch, draw line, lanyard
side.append(f'<rect x="1" y="{sy(SD + 4)}" width="6" height="4" rx=".4" class="steelD"/>')
side.append(f'<circle cx="4" cy="{sy(SD + 2)}" r="1.1" class="frame"/>')
side.append(f'<line x1="7" y1="{sy(Yr)}" x2="{rope_x - 0.4}" y2="{sy(Yr)}" class="draw"/>')
armB = (SP[0], SP[1] - L_arm)
side.append(f'<path d="M{fxm(armB[0]):.3f} {fym(armB[1]):.3f} Q{fxm(armB[0]) - 4:.3f} {fym(armB[1]) + 1.2:.3f} {fxm(armB[0]) - 12:.3f} {fym(armB[1]) + 0.6:.3f}" class="lanyard"/>')
side.append(T(fxm(armB[0]) - 12.5, fym(armB[1]) + 1.0, "lanyard", a="end"))
side.append(f'<line x1="{fxm(ret_pin[0]):.3f}" y1="{fym(ret_pin[1]):.3f}" x2="{fxm(ret_eye[0]):.3f}" y2="{fym(ret_eye[1]):.3f}" stroke="var(--ink)" stroke-width=".1" stroke-dasharray=".3 .2"/>')
side.append(f'<circle cx="{fxm(ret_eye[0]):.3f}" cy="{fym(ret_eye[1]):.3f}" r=".18" fill="none" stroke="var(--ink)" stroke-width=".07"/>')
side.append(T(fxm(ret_eye[0]) + 0.6, fym(ret_eye[1]) + 1.0, "return spring", a="start"))
side.append(T(Xc + 1.5, sy(-3.6), "trigger arms + crossbar hang out the bottom", a="start"))
side.append(T(Xc + 3.5, sy(SD + 3.0), "catch (near frame plate shown see-through)", a="start"))
side.append(T(L_stock + 1.25, sy(-1.4), "prod saddle", a="middle"))
side.append(T(49, sy(SD - 2.9), "rope runs slightly downhill to the prod", a="middle"))
# section mark A-A
side.append(f'<line x1="{Xc}" x2="{Xc}" y1="{sy(SD + 6.2)}" y2="{sy(-4.8)}" class="cut"/>')
side.append(T(Xc, sy(SD + 6.6), "A", size=1.3) + T(Xc, sy(-5.9), "A", size=1.3))
side.append(dim_v(-1.2, sy(SD), sy(0), "5½″"))
side.append(dim_h(Xc + mx0_*mm, Xc + mx1_*mm, sy(-8.6), f"side pocket {(mx1_-mx0_)*mm:.2f}″ long × 5⁄16″ deep, each face"))
plan_side = f'''<svg viewBox="-4 {-prod_span/2-5} {L_stock+12} {OFF + 10 + prod_span/2 + 5}" class="ortho" role="img" aria-label="Plan and side elevation of the ballista: 60 inch stock, 48 inch leaf spring prod at the front, rope drawn back to the catch 24 inches behind the prod, winch at the rear, catch set into shallow pockets in both stock faces with its trigger arms hanging below.">
<defs><marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 1L9 5L0 9Z" fill="currentColor"/></marker></defs>
{T(L_stock/2, -prod_span/2 - 3.2, "Plan (top)", size=1.4, cls='font-weight="600"')}
{''.join(plan)}
{T(L_stock/2, OFF - SD - 9.6, "Side elevation", size=1.4, cls='font-weight="600"')}
{''.join(side)}
</svg>'''

# ============ SECTION A-A through the claw axle, looking forward (mm, Z across) ============
def yrange_at_x0(g):
    seg = g.intersection(box(-0.3, -400, 0.3, 400))
    return seg.bounds[1], seg.bounds[3]
sy2 = lambda y: -y
sec = []
W2 = stock_w / 2
pk_lo, pk_hi = yrange_at_x0(pocket)
# solid stock: 2x6 | plywood | 2x6, cut
for x0, w, cls in [(-W2, board_t, "wood hatch"), (-W2 + board_t, ply_t, "wood"), (W2 - board_t, board_t, "wood hatch")]:
    sec.append(f'<rect x="{x0:.2f}" y="{sy2(y_top):.2f}" width="{w:.2f}" height="{stock_d:.2f}" class="{cls}"/>')
for sgn in (1, -1):
    # pocket (full height of the cut at the axle) and the torsion-spring recess around the axle
    xa, xb = sgn * W2, sgn * z_floor
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(pk_hi):.2f}" width="{pocket_d:.2f}" height="{pk_hi-pk_lo:.2f}" class="void"/>')
    xa, xb = sgn * z_floor, sgn * (z_floor - recess_dp)
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(recess_d/2):.2f}" width="{recess_dp:.2f}" height="{recess_d:.2f}" class="void"/>')
    # torsion spring coils
    for k in range(tor_coils):
        xk = sgn * (z_floor - 1.0 - k * tor_wire * 1.05)
        sec.append(f'<circle cx="{xk:.2f}" cy="{-tor_D/2:.2f}" r="{tor_wire/2+.15:.2f}" class="springc"/><circle cx="{xk:.2f}" cy="{tor_D/2:.2f}" r="{tor_wire/2+.15:.2f}" class="springc"/>')
f_lo, f_hi = yrange_at_x0(frame_outline)
c_lo, c_hi = yrange_at_x0(claw_outline.difference(throat))
for sgn in (1, -1):
    xa = sgn * W2; xb = sgn * (W2 + frame_t)
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(f_hi):.2f}" width="{frame_t:.2f}" height="{f_hi-f_lo:.2f}" class="steelD"/>')
    xa = sgn * (W2 - washer); xb = sgn * W2
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(axle_d/2+5):.2f}" width="{washer:.2f}" height="{axle_d+10:.2f}" class="frame"/>')
    xa = sgn * (z_c - t / 2); xb = sgn * (z_c + t / 2)
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(front_tip):.2f}" width="{t:.2f}" height="{front_tip - (h - throat_w/2):.2f}" class="steel beyond"/>')
    sec.append(f'<rect x="{min(xa,xb):.2f}" y="{sy2(h - throat_w/2):.2f}" width="{t:.2f}" height="{h - throat_w/2 - c_lo:.2f}" class="steel"/>')
for sgn in (1, -1):
    xm = sgn * (W2 + frame_t / 2)
    sec.append(f'<line x1="{xm:.2f}" x2="{xm:.2f}" y1="{sy2(f_hi):.2f}" y2="{sy2(f_lo):.2f}" stroke="var(--steelE)" stroke-width=".35"/>')
    xm = sgn * z_c
    sec.append(f'<line x1="{xm:.2f}" x2="{xm:.2f}" y1="{sy2(front_tip):.2f}" y2="{sy2(c_lo):.2f}" stroke="var(--steelE)" stroke-width=".35"/>')
L_ax = W2 + frame_t
sec.append(f'<rect x="{-L_ax-3:.2f}" y="{-axle_d/2:.2f}" width="{2*L_ax+6:.2f}" height="{axle_d:.2f}" class="bolt"/>')
sec.append(f'<rect x="{-L_ax-10:.2f}" y="-12" width="10" height="24" rx="1" class="bolt"/>')
sec.append(f'<rect x="{L_ax:.2f}" y="-12" width="13" height="24" rx="1" class="bolt"/>')
sec.append(f'<circle cx="0" cy="{sy2(h):.2f}" r="{bolt_d/2:.2f}" class="pex"/>')
sec.append(f'<rect x="-75" y="{sy2(h + string_d/2):.2f}" width="150" height="{string_d:.2f}" class="ropeband"/>')
def lab(x, y, tx, ty, s, a="start"):
    return (f'<line x1="{x}" y1="{y}" x2="{tx}" y2="{ty}" class="lead"/>' + T(tx + (1.5 if a == "start" else -1.5), ty + 1.6, s, a=a, size=4.6))
sec += [
    lab(0, sy2(h) - 10, 22, -78, "1.125″ PEX bolt (beyond)"),
    lab(60, sy2(h), 64, -48, "½″ rope", "start"),
    lab(-z_c, sy2(front_tip - 5), -48, -78, "claw, 2 × ⅛″, one per side", "end"),
    lab(W2 + frame_t/2, sy2(f_lo + 30), 62, -10, "frame plate, 2 × ⅛″ (pocket lid)"),
    lab(-(z_floor - 3), sy2(-tor_D/2), -66, 44, "torsion spring in 1⅜″ recess", "end"),
    lab(0, sy2(y_top - 90), 22, 112, "solid: 2×6 | ¾″ ply | 2×6"),
    lab(L_ax + 8, 10, 62, 28, "⅝″ Grade 8 axle"),
    lab(-(W2 - washer/2), 9, -62, 24, "1⁄32″ washer", "end"),
    lab(W2 - pocket_d/2, sy2(pk_lo + 8), 62, 76, "5⁄16″ pocket"),
]
sec.append(f'<line x1="{-gap/2}" x2="{gap/2}" y1="{sy2(-24)}" y2="{sy2(-24)}" class="dim" marker-start="url(#ar2)" marker-end="url(#ar2)"/>' + T(0, sy2(-24) - 2, f"{gap:.0f} mm between claws", size=4.4))
sec.append(f'<line x1="{-W2-frame_t}" x2="{W2+frame_t}" y1="{sy2(y_bot) + 12}" y2="{sy2(y_bot) + 12}" class="dim" marker-start="url(#ar2)" marker-end="url(#ar2)"/>' + T(0, sy2(y_bot) + 9.5, f"{(stock_w+2*frame_t)*mm:.2f}″ (4¼″) over the plates", size=4.4))
section = f'''<svg viewBox="-135 -92 270 {sy2(y_bot)+28+92:.0f}" class="sect" role="img" aria-label="Section through the claw axle looking toward the prod: the solid laminated stock with a shallow pocket in each face, a claw in each pocket with a torsion spring in a recess behind it, steel frame plates bolted over the pockets, the 5/8 inch axle across everything, and the PEX bolt riding on top between the claws against the rope.">
<defs><marker id="ar2" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 1L9 5L0 9Z" fill="currentColor"/></marker>
<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="var(--grain)" stroke-width="1.2"/></pattern></defs>
{T(0, -84, "Section A–A through the claw axle, looking toward the prod", size=5.4, cls='font-weight="600"')}
{''.join(sec)}
</svg>'''

json.dump({"ortho": plan_side, "section": section, "assume": {
    "catch_from_front": catch_from_front, "bolt_len": bolt_len, "prod_t": prod_t,
    "pocket_in": [round((mx1_ - mx0_) * mm, 2), round(pocket_d * mm, 4)]}},
    open("out/assembly.json", "w"))
print("ok", round((mx1_ - mx0_) * mm, 2), round(Yr, 3))
