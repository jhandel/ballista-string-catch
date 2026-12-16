"""Animated GIF of the catch cycling: pinned -> pin out -> trigger -> release -> crank back -> latch -> pin in.
Same geometry as catch_gen.py. Writes out/catch_animation.gif"""
import io, contextlib, math
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("catch_gen.py").read())
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Circle, Rectangle, Polygon as MPoly
from matplotlib.path import Path
from PIL import Image

C = dict(bg="#ffffff", wood="#e9d3a8", woodE="#9b7a45", mort="#cdb88f", frame="#d5dbe2", frameE="#8a96a3",
         steel="#6f8eae", steelD="#3e5a78", steelE="#1d2a38", print="#f08a24", printE="#a8560a",
         red="#d7263d", rope="#9a7436", pex="#f2c40c", ink="#15181d", mute="#59616c")

def patch(g, **kw):
    geoms = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    verts, codes = [], []
    for p in geoms:
        for ring in [p.exterior] + list(p.interiors):
            pts = list(ring.coords)
            verts += pts; codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), **kw)

ride = dict(report["cocking_curve"])          # claw angle (int) -> sear angle while riding
def ride_at(a):
    a0 = math.floor(a); a1 = a0 + 1
    b0 = ride.get(a0, ride.get(min(ride, key=lambda k: abs(k - a0))))
    b1 = ride.get(a1, b0)
    return b0 + (b1 - b0) * (a - a0)

def rope_contact_x(a):
    c = rot_claw(claw_outline, a); x = 140.0
    while x > -20 and not Point(x, h).buffer(string_d / 2).intersects(c):
        x -= 0.25
    return x + 0.25

ease = lambda u: 0.5 - 0.5 * math.cos(math.pi * u)
frames = []   # (claw_a, sear_b, rope_x, bolt_x or None, pin 0..1, hook bool, caption, ms)
def add(n, f, ms=70):
    for i in range(n):
        frames.append(f(i / max(n - 1, 1)) + (ms,))

ROPE0 = 1.0
add(1, lambda u: (0, 0, ROPE0, 7.6, 1, False, "Loaded and pinned: safe to move"), 1600)
add(8, lambda u: (0, 0, ROPE0, 7.6, 1 - ease(u), False, "Pull the claw-lock pin on command"))
add(1, lambda u: (0, 0, ROPE0, 7.6, 0, False, "Ready to fire"), 700)
break_b = report["params"]["break_deg"]
add(10, lambda u: (0, break_b * ease(u), ROPE0, 7.6, 0, False, "Pull the lanyard: the sear swings out"))
def release(u):
    a = open_angle * min(1, u * 1.25) ** 0.6
    b = beta_rel if u < 0.5 else beta_rel + (ride_at(open_angle) - beta_rel) * (u - 0.5) / 0.5
    rx = ROPE0 + 230 * u ** 1.4
    return (a, b, rx, rx + 6.6, 0, False, "Sear lets go: the rope throws the claw open")
add(9, release, 55)
add(1, lambda u: (open_angle, ride_at(open_angle), 400, None, 0, False, "Fired. The torsion spring holds the claw open"), 1100)
x_open = rope_contact_x(open_angle)
add(9, lambda u: (open_angle, ride_at(open_angle), 140 + (x_open - 140) * ease(u), None, 0, True,
                  "Crank back: the draw hook pulls the rope in"))
def closing(u):
    a = open_angle - (open_angle + overtravel) * u
    b = ride_at(a) if a > 0 else (ride_at(0) + (-1.7 - ride_at(0)) * min(1, -a / 2))
    return (a, b, rope_contact_x(a), None, 0, True, "Rope rolls the claw shut; the sear rides the lobe")
add(22, closing, 75)
add(1, lambda u: (-overtravel, -1.7, rope_contact_x(-overtravel), None, 0, True, "Click: the sear drops into the notch"), 900)
add(6, lambda u: (-overtravel * (1 - ease(u)), -1.7 + 1.7 * ease(u), rope_contact_x(-overtravel) + (ROPE0 - rope_contact_x(-overtravel)) * ease(u),
                  None, 0, u < 0.9, "Ease the crank: the claw settles onto the sear"))
add(8, lambda u: (0, 0, ROPE0, None, ease(u), False, "Push the claw-lock pin in"))
add(8, lambda u: (0, 0, ROPE0, 7.6 + 140 * (1 - ease(u)), 1, False, "Load the bolt"))

XL, XR, YB, YT = -186, 116, -210, 62
W_IN = 7.2
def render(a, b, rx, bx, pin, hook, cap):
    fig = plt.figure(figsize=(W_IN, W_IN * (YT - YB + 28) / (XR - XL)), dpi=100)
    ax = fig.add_axes([0, 0, 1, (YT - YB) / (YT - YB + 28)])
    ax.set_xlim(XL, XR); ax.set_ylim(YB, YT); ax.set_aspect("equal"); ax.axis("off")
    fig.patch.set_facecolor(C["bg"])
    ax.add_patch(Rectangle((XL, y_bot), XR - XL, stock_d, fc=C["wood"], ec=C["woodE"], lw=0.8))
    ax.add_patch(patch(pocket, fc=C["mort"], ec=C["woodE"], lw=0.5, ls=(0, (3, 2))))
    ax.add_patch(patch(frame, fc="none", ec=C["frameE"], lw=1.0, ls=(0, (5, 3))))
    ax.text(frame.bounds[0] + 4, frame.bounds[1] + 4, "frame plate (lifted off)", fontsize=8.5, color=C["mute"])
    for m in (M1, M2, M3, M4):
        ax.add_patch(Circle(m, 6.35, fc=C["steelE"]))
    for s_ in (S1, S2):
        ax.add_patch(Circle(s_, tube_r, fc=C["steelE"]))
    # draw hook line
    if hook:
        ax.plot([XL + 4, rx - 7], [h, h], color=C["ink"], lw=1.4, ls=(0, (3, 2)))
        ax.add_patch(Rectangle((rx - 12, h - 3), 6, 6, fc=C["ink"]))
    # bolt between the two claws (this claw is the near one, drawn over it)
    if bx is not None:
        ax.add_patch(Rectangle((bx, h - bolt_d / 2), 150, bolt_d, fc=C["pex"], ec="#9a7a00", lw=0.6, alpha=0.9))
    # torsion spring in its recess behind the claw
    ax.add_patch(Circle((0, 0), recess_d / 2, fc="none", ec=C["woodE"], lw=0.8, ls=(0, (2, 1.5))))
    ax.add_patch(patch(rot_claw(claw, a), fc=C["steel"], ec=C["steelE"], lw=0.8))
    ax.add_patch(patch(rot_sear(sear, b), fc=C["steelD"], ec=C["steelE"], lw=0.8))
    ax.add_patch(Circle((0, 0), axle_d / 2, fc=C["steelE"]))
    ax.add_patch(Circle(SP, pin_d / 2, fc=C["steelE"]))
    ax.add_patch(Circle((0, 0), tor_D / 2, fc="none", ec=C["ink"], lw=1.3, ls=(0, (2, 1.2)), zorder=4))
    lg = rot_claw(Point(LEG), a); ax.add_patch(Circle((lg.x, lg.y), 1.6, fc=C["ink"], zorder=4))
    cbp = rot_sear(Point(crossbar), b); ax.add_patch(Circle((cbp.x, cbp.y), tube_r, fc=C["steelE"], zorder=4))
    ax.add_patch(Circle((rx, h), string_d / 2, fc=C["rope"], ec=C["steelE"], lw=0.6, zorder=5))
    # trigger-return spring under the stock: arm -> screw eye
    (rq, *_r) = ret_state(b)
    ax.plot([rq[0], ret_eye[0]], [rq[1], ret_eye[1]], color=C["ink"], lw=1.6, ls=(0, (2, 1.4)))
    ax.plot([ret_eye[0], ret_eye[0]], [ret_eye[1], y_bot], color=C["steelE"], lw=1.6)
    ax.add_patch(Circle(ret_eye, 3, fc="none", ec=C["steelE"], lw=1.4))
    ax.text(ret_eye[0] - 4, ret_eye[1] - 16, "return spring", fontsize=9, ha="right", color=C["ink"])
    # lanyard from the arm bottom, pulled rearward
    ab = rot_sear(Point(crossbar), b)
    ax.plot([ab.x, ab.x - 60], [ab.y, ab.y - 4], color=C["red"], lw=1.6)
    # claw-lock pin: slides in from the viewer (drawn as growing/fading disc)
    if pin > 0.02:
        ax.add_patch(Circle(CL, 4.76, fc=C["red"], alpha=pin, zorder=6))
        if pin > 0.6:
            ax.text(CL[0] - 8, CL[1] + 22, "claw-lock pin", color=C["red"], fontsize=9, ha="right")
            ax.plot([CL[0] - 7, CL[0] - 3], [CL[1] + 19, CL[1] + 4], color=C["red"], lw=0.8)
    for txt, xy, ha in [("claw", (24, 56), "left"), ("sear", (SP[0] - 16, SP[1] + 2), "right"),
                        ("trigger arm", (SP[0] + 16, SP[1] - 118), "left"), ("crossbar", (ab.x + 10, ab.y - 4), "left"), ("lanyard", (ab.x - 40, ab.y - 16), "center"),
                        ("stock", (XR - 30, y_bot + 12), "center"), ("torsion spring", (16, -14), "left"), ("side pocket", (PX0 + 6, y_bot + 6), "left")]:
        ax.text(*xy, txt, fontsize=9, ha=ha, color=C["ink"])
    fig.text(0.03, 1 - 14 / (YT - YB + 28), cap, fontsize=13, weight="bold", color=C["ink"], va="center")
    buf = io.BytesIO(); fig.savefig(buf, format="png", facecolor=C["bg"]); plt.close(fig)
    buf.seek(0); return Image.open(buf).convert("RGB")

imgs, durs = [], []
for fr in frames:
    imgs.append(render(*fr[:7])); durs.append(fr[7])
pal = imgs[0].quantize(colors=96, method=Image.Quantize.MEDIANCUT)
q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
q[0].save("out/catch_animation.gif", save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True)
print(len(q), imgs[0].size, sum(durs) / 1000, "s")
