"""Stock cutting templates, router template and diagram, from the same geometry as catch_gen.py.

Side-pocket layout: the stock stays solid. Each side face gets one shallow pocket (5/16" deep), cut with a
1/2" top-bearing pattern bit following a printed router template that bolts on through the mount-bolt holes.

Writes:
  out/stock_templates_print_at_100pct.pdf   1:1 printable templates (US Letter, print at Actual size)
  out/jig_pocket_router_template.scad/.stl  router template for the side pockets (same one both faces: flip it)
  out/jig_drill_guides.scad/.stl            square drill guide blocks (5/8, 1/2, 5/16)
  out/stock_cuts.json                       SVG overview + hole table for the web page
Coordinates: mm, X forward (toward the prod) from the claw axle, Y up, stock top = y_top.
"""
import io, contextlib, math, json, subprocess, os
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Rectangle, Polygon as MPoly, PathPatch
from matplotlib.path import Path as MPath
from shapely.geometry import box as sbox

BIT_D = 2 * r_bit
STOCK_W, STOCK_H = stock_w, stock_d
YT, YB = y_top, y_bot
PK_L = PX1 - PX0
TOPCUT = pocket.intersection(sbox(-999, YT - 0.5, 999, YT + 1)).bounds     # where the pocket breaks out of the top face
BOTCUT = pocket.intersection(sbox(-999, YB - 1, 999, YB + 0.5)).bounds     # ... and the bottom face
assert pocket_tpl.geom_type == "Polygon" and not pocket_tpl.interiors

# router template plate: window = pocket, located by 1/2" dowel pins through all four mount holes, held with carpet tape
TP = dict(t=12.7, border=18.0, hole=12.9)
TX0, TX1 = min(M3[0], M4[0]) - TP["border"], max(M1[0], M2[0]) + TP["border"]
TY0, TY1 = pocket_tpl.bounds[1] - TP["border"], pocket_tpl.bounds[3] + TP["border"]
tpl_plate = sbox(TX0, TY0, TX1, TY1).buffer(-6).buffer(6)
tpl = tpl_plate.difference(pocket_tpl)
for m in (M1, M2, M3, M4):
    assert pocket_tpl.distance(Point(m)) - TP["hole"] / 2 > 8, "pin hole too close to the window"
assert min(tpl_plate.exterior.distance(Point(p)) for p in pocket_tpl.exterior.coords) > 12, "template border too thin"
TPL_SIZE = [round(TX1 - TX0), round(TY1 - TY0), TP["t"]]

def inch(mm, dp=2):
    return f"{mm / 25.4:.{dp}f}″"
def frac(mm):
    n = round(mm / 25.4 * 32); w, r = divmod(n, 32)
    if r == 0: return f"{w}″"
    d = 32
    while r % 2 == 0: r //= 2; d //= 2
    return (f"{w} " if w else "") + f"{r}/{d}″"
def both(mm):
    return f"{frac(mm)} ({mm:.1f} mm)"

# ------------------------------------------------------------------ holes through the stock (side faces)
H = [  # key, label, centre, drill (mm), drill text, note
    ("A", "Claw axle", frame_holes["axle"][0], 15.875, "5/8″", "through"),
    ("P", "Sear pivot", frame_holes["sear_pivot"][0], 12.7, "1/2″", "through"),
    ("S1", "Overtravel stop", frame_holes["stop_over"][0], 7.94, "5/16″", "through"),
    ("S2", "Open stop", frame_holes["stop_open"][0], 7.94, "5/16″", "through"),
    ("M1", "Mount bolt", M1, 12.7, "1/2″", "through"),
    ("M2", "Mount bolt", M2, 12.7, "1/2″", "through"),
    ("M3", "Mount bolt", M3, 12.7, "1/2″", "through"),
    ("M4", "Mount bolt", M4, 12.7, "1/2″", "through"),
    ("L", "Claw-lock pin", CL, 9.525, "3/8″", "at assembly only"),
]
table = []
for k, lab, c, d, dt, note in H:
    table.append({"key": k, "what": lab, "drill": dt, "note": note,
                  "x_mm": round(c[0], 1), "below_top_mm": round(YT - c[1], 1),
                  "x": ("ahead " if c[0] > 0.05 else "behind " if c[0] < -0.05 else "") + (both(abs(c[0])) if abs(c[0]) > 0.05 else "on the line"),
                  "down": both(YT - c[1])})
table.append({"key": "R", "what": "Spring recess", "drill": "1-3/8″ Forstner", "note": f"{frac(recess_dp)} deep into each pocket floor, on A",
              "x_mm": 0.0, "below_top_mm": round(YT, 1), "x": "on the line", "down": both(YT)})

# ------------------------------------------------------------------ PDF helpers
MM = 1 / 25.4
INK, MUTE, RED, BLUE = "#111111", "#666666", "#c62828", "#1f5fa8"
def page(w_in, h_in):
    fig = plt.figure(figsize=(w_in, h_in)); fig.patch.set_facecolor("white"); return fig
def mm_axes(fig, x0, y0, w, h, xlim, ylim, scale=1.0):
    W, Hh = fig.get_size_inches() * 25.4
    ax = fig.add_axes([x0 / W, y0 / Hh, w / W, h / Hh])
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off"); ax.set_autoscale_on(False)
    assert abs((xlim[1] - xlim[0]) * scale - w) < 1e-6 and abs((ylim[1] - ylim[0]) * scale - h) < 1e-6, "scale mismatch"
    return ax
def crosshair(ax, c, d, col=INK, lw=0.5):
    ax.add_patch(Circle(c, d / 2, fill=False, ec=col, lw=lw * 1.6))
    r = d / 2 + 4
    ax.plot([c[0] - r, c[0] + r], [c[1], c[1]], color=col, lw=lw); ax.plot([c[0], c[0]], [c[1] - r, c[1] + r], color=col, lw=lw)
def scale_bars(fig, x0, y0):
    ax = mm_axes(fig, x0, y0, 130, 12, (0, 130), (0, 12))
    ax.add_patch(Rectangle((0, 7), 100, 2.2, fc=INK)); ax.text(102, 8, "100 mm", va="center", fontsize=7)
    ax.add_patch(Rectangle((0, 1.5), 101.6, 2.2, fc=INK)); ax.text(103.6, 2.6, "4 in", va="center", fontsize=7)
    for x in range(0, 101, 10): ax.plot([x, x], [6.2, 10], color=INK, lw=0.4)
def header(fig, title, sub):
    fig.text(0.5 / 11 * 11 / fig.get_size_inches()[0], 1 - 0.42 / fig.get_size_inches()[1], title, fontsize=13, weight="bold", color=INK)
    fig.text(0.5 / fig.get_size_inches()[0], 1 - 0.52 / fig.get_size_inches()[1], sub, fontsize=7.5, color=MUTE, va="top")

def gpatch(g, s=1, **kw):
    geoms = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    verts, codes = [], []
    for p in geoms:
        for ring in [p.exterior] + list(p.interiors):
            pts = [(s * x, y) for x, y in ring.coords]
            verts += pts; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 2) + [MPath.CLOSEPOLY]
    return PathPatch(MPath(verts, codes), **kw)

# ------------------------------------------------------------------ page: side face template (1:1)
def side_template(pdf, mirror):
    fig = page(11, 8.5)
    s = -1 if mirror else 1
    header(fig, f"Side face template {'B' if mirror else 'A'}  |  1:1, print at 100% (Actual size)",
           "Check the scale bars before you drill. Tape it to the stock with the two edge lines on the stock's top and bottom edges\n"
           f"and the axle line on your square line. Template {'A goes on the other face' if mirror else 'B (mirror image) goes on the other face'}.")
    X0, X1 = -170, 84
    xl = (X0, X1) if not mirror else (-X1, -X0)
    ax = mm_axes(fig, 12.7, 20, X1 - X0, 170, xl, (YB - 6, YB + 164))
    def P(p): return (s * p[0], p[1])
    ax.plot(xl, [YT, YT], color=INK, lw=1.4); ax.plot(xl, [YB, YB], color=INK, lw=1.4)
    ax.text(xl[0] + 2, YT + 1.5, "TOP EDGE of stock: line this up with the top edge", fontsize=7, weight="bold")
    ax.text(xl[0] + 2, YB - 4.5, "BOTTOM EDGE of stock", fontsize=7, weight="bold")
    # the pocket: shaded, solid outline (this is what the router template window is)
    ax.add_patch(gpatch(pocket, s, fc="#e4e4e4", ec=INK, lw=1.2, hatch="////", zorder=0))
    ax.add_patch(Circle((0, 0), recess_d / 2, fill=False, ec=INK, lw=0.7, ls=(0, (3, 2))))
    ax.text(-s * 13, 15, "R", fontsize=7, weight="bold", ha="right" if s > 0 else "left")
    wx = (BOTCUT[0] + BOTCUT[2]) / 2
    ax.text(s * wx, YB + 30, "POCKET\n5/16″ deep\n(shaded)", fontsize=7, weight="bold", ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.8))
    # frame plate outline
    fo = frame_outline.intersection(sbox(X0, YB - 12, X1, YB + 170))
    xs, ys = fo.exterior.xy
    ax.plot([s * x for x in xs], ys, color=BLUE, lw=0.6, ls=(0, (5, 2)))
    ax.text(s * (M1[0] - 4), YB + 14, "frame plate outline\n(dashed blue)", color=BLUE, fontsize=6.5, ha="center")
    # axle line
    ax.plot([0, 0], [YB - 6, YT + 10], color=RED, lw=0.9, ls=(0, (8, 2, 1, 2)))
    ax.text(-2.0 * s, YT + 8, "AXLE LINE", color=RED, fontsize=7, ha="right" if s > 0 else "left", va="center", weight="bold")
    # front arrow, above the stock top at the front end
    fx = xl[1] - 6 if not mirror else xl[0] + 6
    ax.annotate("", xy=(fx, YT + 14), xytext=(fx - 40 * s, YT + 14), arrowprops=dict(arrowstyle="-|>", lw=1.4, color=INK))
    ax.text(fx - 20 * s, YT + 17, "FRONT (prod)", ha="center", fontsize=8, weight="bold")
    for k, lab, c, d, dt, note in H:
        col = RED if k == "L" else INK
        crosshair(ax, P(c), d, col)
        off = {"A": (10, -9), "P": (-10, 7), "S1": (8, -8), "S2": (-9, 8), "M1": (9, 3), "M2": (9, 3),
               "M3": (-9, 3), "M4": (-9, 3), "L": (-2, 12)}[k]
        ha = "left" if off[0] * s > 0 else "right"
        txt = f"{k}  {dt}" + ("  (at assembly)" if k == "L" else "")
        ax.text(P(c)[0] + off[0] * s, P(c)[1] + off[1], txt, fontsize=7, color=col, ha=ha, va="center", weight="bold",
                bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))
    scale_bars(fig, 147, 6)
    fig.text(12.7 / 279.4, 7 / 215.9, "Stock 3-3/4″ × 5-1/2″ (2×6 + 3/4″ ply + 2×6); edge lines exactly 5-1/2″ apart.\n"
             "R = 1-3/8″ spring recess, 3/8″ below the pocket floor, centred on A.", fontsize=7, color=MUTE)
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ page: overview + sequence
STEPS = [
    "1  Square the axle line around all four faces.",
    "2  Tape template A on one face and B on the other; punch every centre.",
    "3  Drill A, P, S1, S2 and M1-M4 square with the guide blocks,\n    halfway from each side so they meet in the middle.",
    "4  Tape the router template to face A and pin it with 1/2″ dowels\n    through M1-M4. Rout the pocket 5/16″ deep in two passes with\n    a 1/2″ top-bearing pattern bit.",
    "5  Turn the template over, pin it to the other face the same way,\n    rout the second pocket.",
    "6  Tap a 5/8″ dowel into A flush with each pocket floor and drill\n    R (1-3/8″ Forstner, 3/8″ deep) on its centre. Knock it out.",
    "7  Screw eye in the bottom centreline. L at assembly.",
]
def overview(pdf):
    fig = page(11, 8.5)
    header(fig, "Cutting the stock for the catch  |  overview (half scale, do not measure from this page)",
           "All dimensions from the AXLE LINE (where the rope sits at full draw) and from the TOP of the stock. Stock 3-3/4″ × 5-1/2″ actual: two 2×6s with 3/4″ plywood between.")
    ax = mm_axes(fig, 10, 18, 170, 182, (-200, 140), (-300, 64), scale=0.5)
    ax.add_patch(Rectangle((-200, YB), 340, STOCK_H, fc="#f0e2c2", ec="#9b7a45", lw=0.8))
    ax.add_patch(gpatch(pocket, 1, fc="#d8c49a", ec=INK, lw=0.6))
    ax.add_patch(Circle((0, 0), recess_d / 2, fill=False, ec=INK, lw=0.5, ls=(0, (2, 1.5))))
    xs, ys = frame_outline.exterior.xy; ax.plot(xs, ys, color=BLUE, lw=0.5, ls=(0, (4, 2)))
    for kk, lab, c, d, dt, note in H:
        ax.add_patch(Circle(c, d / 2, fc="white", ec=RED if kk == "L" else INK, lw=0.6))
        ax.text(c[0], c[1] + d / 2 + 2.5, kk, ha="center", fontsize=6, weight="bold", color=RED if kk == "L" else INK)
    ax.plot([0, 0], [-300, 40], color=RED, lw=0.6, ls=(0, (6, 2, 1, 2)))
    ax.text(2, 34, "axle line", color=RED, fontsize=6)
    ax.text(-196, YT + 4, "SIDE (prod to the right): one shallow pocket in each face", fontsize=7, weight="bold")
    # end section through the axle line, looking forward
    cy = YB - 30 - STOCK_H / 2; cx = -100
    for x0, w, fc in [(-STOCK_W / 2, board_t, "#f0e2c2"), (-STOCK_W / 2 + board_t, ply_t, "#e8d6ae"), (STOCK_W / 2 - board_t, board_t, "#f0e2c2")]:
        ax.add_patch(Rectangle((cx + x0, cy - STOCK_H / 2), w, STOCK_H, fc=fc, ec="#9b7a45", lw=0.6))
    plo, phi = pocket.intersection(sbox(-0.3, -400, 0.3, 400)).bounds[1::2]
    for sg in (1, -1):
        xa = cx + sg * STOCK_W / 2; xb = cx + sg * z_floor
        ax.add_patch(Rectangle((min(xa, xb), cy - STOCK_H / 2 + (plo - YB)), pocket_d, phi - plo, fc="#5b4a33", ec=INK, lw=0.5))
        xa2 = cx + sg * (z_floor - recess_dp)
        ax.add_patch(Rectangle((min(xb, xa2), cy - STOCK_H / 2 + (0 - YB) - recess_d / 2), recess_dp, recess_d, fc="#5b4a33", ec=INK, lw=0.5))
    ax.text(cx, cy + STOCK_H / 2 + 10, "END SECTION at the axle line", ha="center", fontsize=6.5, weight="bold")
    ax.text(cx + STOCK_W / 2 + 6, cy + 25, "5/16″ pocket,\nboth faces", fontsize=5.8, va="center")
    ax.text(cx + STOCK_W / 2 + 6, cy - 5, "R: 1-3/8″ recess,\n3/8″ deeper", fontsize=5.8, va="center")
    ax.text(cx, cy - STOCK_H / 2 - 7, "middle of the stock stays solid", ha="center", fontsize=6)
    def dim(x0, x1, y, txt):
        ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", lw=0.5, color=MUTE))
        ax.text((x0 + x1) / 2, y + 2, txt, ha="center", fontsize=5.5, color=INK)
    dim(PX0, 0, YB - 8, frac(-PX0)); dim(0, PX1, YB - 8, frac(PX1))
    tx = 0.655; y = 0.86
    fig.text(tx, y, "Holes through the stock (side to side)", fontsize=8.5, weight="bold"); y -= 0.03
    for r in table:
        fig.text(tx, y, f"{r['key']:<3}", fontsize=6.8, weight="bold", color=RED if r["key"] == "L" else INK)
        fig.text(tx + 0.03, y, f"{r['drill']:<6} {r['what']}" + ("  (assembly only)" if r["key"] == "L" else ""), fontsize=6.8)
        fig.text(tx + 0.03, y - 0.018, r["note"] if r["key"] == "R" else f"{r['x']}; {r['down']} down", fontsize=6, color=MUTE)
        y -= 0.041
    y -= 0.01
    fig.text(tx, y, "Order of work", fontsize=8.5, weight="bold"); y -= 0.028
    for st in STEPS:
        fig.text(tx, y, st, fontsize=6.5, va="top"); y -= 0.022 * (st.count("\n") + 1) + 0.008
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ page: jigs
def jig_page(pdf):
    fig = page(11, 8.5)
    header(fig, "Jigs  |  pocket router template and drill guide blocks (3D print, PETG or PLA)",
           f"jig_pocket_router_template.stl ({TPL_SIZE[0]} × {TPL_SIZE[1]} × {TPL_SIZE[2]} mm: needs a 250 × 210 mm bed) and jig_drill_guides.stl.")
    ax = mm_axes(fig, 12, 84, 130, 112, (TX0 - 5, TX0 - 5 + 260), (TY0 - 14, TY0 - 14 + 224), scale=0.5)
    ax.add_patch(gpatch(tpl, 1, fc="#e6eef7", ec=INK, lw=0.8))
    for m in (M1, M2, M3, M4):
        ax.add_patch(Circle(m, TP["hole"] / 2, fc="white", ec=INK, lw=0.5))
    for yy in (YT, YB):
        ax.plot([TX0, TX0 + 6], [yy, yy], color=RED, lw=1.2); ax.plot([TX1 - 6, TX1], [yy, yy], color=RED, lw=1.2)
    ax.plot([0, 0], [TY1 - 6, TY1], color=RED, lw=1.2); ax.plot([0, 0], [TY0, TY0 + 6], color=RED, lw=1.2)
    ax.text((TX0 + TX1) / 2, TY1 + 6, "POCKET ROUTER TEMPLATE, face A side up (half scale)", ha="center", fontsize=7.5, weight="bold")
    ax.text(PX0 + 20, YB + 40, "window =\nthe pocket", fontsize=6.5, ha="center")
    ax.text(TX0, TY0 - 9, "red ticks: stock top and bottom edges, and the axle line", fontsize=6, color=RED)
    bx = fig.add_axes([0.62, 0.55, 0.33, 0.28]); bx.axis("off"); bx.set_xlim(0, 150); bx.set_ylim(-10, 60); bx.set_aspect("equal")
    for i, (d, lab) in enumerate([(15.875, "5/8″"), (12.7, "1/2″"), (7.94, "5/16″")]):
        x = 10 + i * 48
        bx.add_patch(Rectangle((x, 0), 40, 40, fc="#e6eef7", ec=INK, lw=0.8)); bx.add_patch(Circle((x + 20, 20), d / 2, fc="white", ec=INK, lw=0.8))
        for (px, py, dx, dy) in [(x + 20, 0, 0, 1), (x + 20, 40, 0, -1), (x, 20, 1, 0), (x + 40, 20, -1, 0)]:
            bx.add_patch(MPoly([(px - 2 * dy, py - 2 * dx), (px + 2 * dy, py + 2 * dx), (px + 3 * dx, py + 3 * dy)], fc=RED))
        bx.text(x + 20, 44, lab, ha="center", fontsize=7, weight="bold")
    bx.text(10, 54, "DRILL GUIDE BLOCKS, top view (40 × 40 × 50 mm)", fontsize=7.5, weight="bold")
    notes = [
        "Pocket router template",
        "• Drill the four mount holes M1-M4 first. Stick the template on with double-sided carpet tape and push a 1-1/2″ length of 1/2″ dowel",
        "   through each corner hole into M1-M4, flush with the top. The red ticks should sit on the stock's edges and the axle line.",
        f"• 1/2″ top-bearing pattern (flush-trim) bit, bearing on the window. Set the cutter 5/16″ below the template ({TPL_SIZE[2] + pocket_d:.1f} mm below the",
        "   router base) and rout in two passes, clockwise round the window. The pocket runs out through the top and bottom edges: that is intended.",
        "• For the other face, turn the template over (B side up) and pin it the same way. The same template makes both mirror-image pockets.",
        "• Small printer? Glue the 1:1 side template to 1/2″ MDF, jigsaw the window just inside the pocket line, file to the line, and use that.",
        "Drill guide blocks",
        "• Run the matching bit through the block once to clean the printed bore. Set the block on a punch mark (line the red notches up with the",
        "   crosshair lines) and drill through the block. 50 mm of guide keeps a hand drill square through 3-3/4″. Drill halfway from each side.",
        "• Spring recess R: tap a 5/8″ dowel into the axle hole, trim it flush with the pocket floor, and let the Forstner's centre spur bite in it.",
    ]
    y = 0.36
    for n_ in notes:
        bold = not n_.startswith(("•", "   "))
        fig.text(0.045, y, n_, fontsize=7 if not bold else 8, weight="bold" if bold else "normal"); y -= 0.024
    pdf.savefig(fig); plt.close(fig)

os.makedirs(OUT, exist_ok=True)
for old in ["jig_mortise_router_template.scad", "jig_mortise_router_template.stl"]:
    if os.path.exists(os.path.join(OUT, old)): os.remove(os.path.join(OUT, old))
pdf_path = os.path.join(OUT, "stock_templates_print_at_100pct.pdf")
with PdfPages(pdf_path) as pdf:
    overview(pdf); side_template(pdf, False); side_template(pdf, True); jig_page(pdf)

# ------------------------------------------------------------------ OpenSCAD jigs
def scad_pts(ring):
    return "[" + ",".join(f"[{x:.2f},{y:.2f}]" for x, y in list(ring.coords)[:-1]) + "]"
win = pocket_tpl.simplify(0.05)
template_scad = f"""// Router template for the catch's side pockets. Same template for both faces: turn it over for the second face.
// Modelled face-A-side up. Print flat. 1/2" top-bearing pattern bit; pocket 5/16" deep.
// X along the stock (0 = axle line), Y up the face (y = {YT:.2f} is the stock's top edge, {YB:.2f} its bottom edge).
t = {TP['t']}; hole = {TP['hole']};
$fn = 64;
difference() {{
  linear_extrude(t) polygon({scad_pts(tpl_plate.exterior)});
  translate([0, 0, -1]) linear_extrude(t + 2) polygon({scad_pts(win.exterior)});
  // M1-M4: 1/2" dowel locating pins, pushed through flush into the mount-bolt holes
  for (m = [[{M1[0]:.2f},{M1[1]:.2f}],[{M2[0]:.2f},{M2[1]:.2f}],[{M3[0]:.2f},{M3[1]:.2f}],[{M4[0]:.2f},{M4[1]:.2f}]]) {{
    translate([m[0], m[1], -1]) cylinder(d = hole, h = t + 2);
  }}
  // ticks: stock top and bottom edges on both ends, axle line top and bottom
  for (yy = [{YT:.2f}, {YB:.2f}]) for (xx = [{TX0:.2f}, {TX1:.2f}]) translate([xx, yy, -1]) rotate([0, 0, 45]) translate([-2, -2, 0]) cube([4, 4, t + 2]);
  for (yy = [{TY0:.2f}, {TY1:.2f}]) translate([0, yy, -1]) rotate([0, 0, 45]) translate([-2, -2, 0]) cube([4, 4, t + 2]);
  translate([{(TX0 + PX0) / 2 - 4:.2f}, {TY1 - 9:.2f}, t - 0.8]) linear_extrude(1) text("A", size = 7, halign = "center", valign = "center");
  translate([{(TX0 + PX0) / 2 - 4:.2f}, {TY1 - 9:.2f}, -0.2]) mirror([1, 0, 0]) linear_extrude(1) text("B", size = 7, halign = "center", valign = "center");
}}
"""
guides = """// Drill guide blocks: 5/8", 1/2", 5/16". Bore axis vertical; run the bit through once to clean the bore.
$fn = 96;
module guide(d, lab) {
  difference() {
    cube([40, 40, 50]);
    translate([20, 20, -1]) cylinder(d = d + 0.3, h = 52);
    for (p = [[20, 0], [20, 40], [0, 20], [40, 20]]) translate([p[0], p[1], -1]) rotate([0, 0, 45]) translate([-2, -2, 0]) cube([4, 4, 52]);
    translate([20, 31, 49.2]) linear_extrude(1) text(lab, size = 5, halign = "center", valign = "center");
  }
}
guide(15.875, "5/8"); translate([48, 0, 0]) guide(12.7, "1/2"); translate([96, 0, 0]) guide(7.94, "5/16");
"""
res = {}
for name, src in [("jig_pocket_router_template", template_scad), ("jig_drill_guides", guides)]:
    scad = os.path.join(OUT, name + ".scad"); open(scad, "w").write(src)
    r = subprocess.run(["openscad", "-o", os.path.join(OUT, name + ".stl"), scad], capture_output=True, text=True)
    res[name] = r.returncode == 0 and "Volumes" in r.stderr and "WARNING" not in r.stderr
    if not res[name]: print(r.stderr[-800:])
print("openscad", res, "template", TPL_SIZE)

# ------------------------------------------------------------------ web SVG overview (uses the page's .cuts classes)
def svg_overview():
    o = []
    X0, X1 = -205, 135
    def T(x, y, s, a="start", cls="", size=7):
        return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-size="{size}" class="{cls}">{s}</text>'
    def gp(g):
        out = ""
        for ring in [g.exterior] + list(g.interiors):
            out += "M" + "L".join(f"{x:.1f} {-y:.1f}" for x, y in list(ring.simplify(0.15).coords)[:-1]) + "Z"
        return out
    o.append(f'<rect x="{X0}" y="{-YT:.1f}" width="{X1 - X0}" height="{STOCK_H:.1f}" class="wood"/>')
    o.append(f'<path d="{gp(pocket)}" class="void"/>')
    o.append(f'<circle cx="0" cy="0" r="{recess_d / 2:.2f}" class="ghost"/>')
    fo = " ".join(f"{x:.1f},{-y:.1f}" for x, y in frame_outline.exterior.coords)
    o.append(f'<polygon points="{fo}" class="ghost"/>')
    for k, lab, c, d, dt, note in H:
        o.append(f'<circle cx="{c[0]:.1f}" cy="{-c[1]:.1f}" r="{d / 2:.2f}" class="{"holeL" if k == "L" else "hole"}"/>')
        dy = {"S1": d / 2 + 9.5, "A": -(d / 2 + 2.5)}.get(k, -(d / 2 + 2.5))
        dx = {"A": 13}.get(k, 0)
        o.append(T(c[0] + dx, -c[1] + dy, k, "middle", "hk" + (" red" if k == "L" else "")))
    o.append(T(-11, 27, "R", "middle", "hk"))
    o.append(f'<line x1="0" x2="0" y1="{-YT - 22:.1f}" y2="{-(YB - 14):.1f}" class="axleline"/>')
    o.append(T(2.5, -YT - 16, "axle line = rope at full draw", cls="red", size=7))
    o.append(T(X0 + 3, -YT - 5, "SIDE FACE (both faces, mirror images)", size=7.5, cls="b"))
    wx = (BOTCUT[0] + BOTCUT[2]) / 2
    o.append(T(wx, -YB - 22, "pocket", "middle", size=6.5)); o.append(T(wx, -YB - 14, "5/16″ deep", "middle", size=6.5))
    o.append(T(X1 - 3, -YT - 5, "front (prod) →", "end", size=7))
    def dim(x0, x1, y, s):
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" class="dim" marker-start="url(#ar3)" marker-end="url(#ar3)"/>')
        o.append(T((x0 + x1) / 2, y - 2.5, s, "middle", size=6.5))
    yd = -YB + 14
    dim(PX0, 0, yd, f"{frac(-PX0)} behind"); dim(0, PX1, yd, f"{frac(PX1)} ahead")
    # end section at the axle line, to the right
    cx = X1 + 16 + STOCK_W / 2; cy = -(YT + YB) / 2
    for x0, w in [(-STOCK_W / 2, board_t), (-STOCK_W / 2 + board_t, ply_t), (STOCK_W / 2 - board_t, board_t)]:
        o.append(f'<rect x="{cx + x0:.1f}" y="{cy - STOCK_H / 2:.1f}" width="{w:.1f}" height="{STOCK_H:.1f}" class="wood"/>')
    plo, phi = pocket.intersection(sbox(-0.3, -400, 0.3, 400)).bounds[1::2]
    for sg in (1, -1):
        xa, xb = cx + sg * STOCK_W / 2, cx + sg * z_floor
        o.append(f'<rect x="{min(xa, xb):.1f}" y="{-phi:.1f}" width="{pocket_d:.1f}" height="{phi - plo:.1f}" class="cutout"/>')
        xc = cx + sg * (z_floor - recess_dp)
        o.append(f'<rect x="{min(xb, xc):.1f}" y="{-recess_d / 2:.1f}" width="{recess_dp:.1f}" height="{recess_d:.1f}" class="cutout"/>')
    o.append(T(cx, -YT - 5, "END SECTION", "middle", size=7.5, cls="b"))
    o.append(T(cx, -YB + 10, "middle stays solid", "middle", size=6.5))
    top = -YT - 30; bot = yd + 8
    X1b = cx + STOCK_W / 2 + 4
    defs = ('<defs><marker id="ar3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
            '<path d="M0 0L10 5L0 10z" fill="currentColor"/></marker></defs>')
    return (f'<svg viewBox="{X0 - 2} {top:.1f} {X1b - X0 + 4:.1f} {bot - top:.1f}" class="cuts" role="img" '
            f'aria-label="Side face of the stock at the catch showing the shallow pocket, the spring recess and the nine holes, dimensioned from the axle line, plus an end section showing a 5/16 inch pocket in each face and the solid middle.">'
            + defs + "".join(o) + "</svg>")

json.dump({"svg": svg_overview(), "table": table, "pocket": {"l": frac(PK_L), "l_mm": round(PK_L, 1), "behind": frac(-PX0), "ahead": frac(PX1),
           "top": [frac(-TOPCUT[0]), frac(TOPCUT[2])], "bot": [frac(-BOTCUT[0]), frac(-BOTCUT[2])], "depth": frac(pocket_d)},
           "eye_ahead": frac(ret_eye[0]), "template_mm": TPL_SIZE}, open(os.path.join(OUT, "stock_cuts.json"), "w"))
print("ok", pdf_path)
