"""Interference check on the assembled 3D model: every pair of parts whose boxes overlap is intersected."""
import io, contextlib, os, itertools
__file__ = os.path.abspath("model3d.py")
src = open("model3d.py").read().split("# ---------------------------------------------------------------- STEP")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
placed = []
for i, p in enumerate(parts):
    k = 1.0 if os.environ.get("EXPLODED") else 0.0
    sh = shapes[p["key"]].moved(cq.Location(V(*[p["pos"][a] + k * p["explode"][a] for a in range(3)])))
    placed.append((i, p, sh, sh.BoundingBox()))
def ov(a, b):
    return a.xmin < b.xmax and b.xmin < a.xmax and a.ymin < b.ymax and b.ymin < a.ymax and a.zmin < b.zmax and b.zmin < a.zmax
hits = []
n = 0
for (i, p, a, ba), (j, q, b, bb) in itertools.combinations(placed, 2):
    if not ov(ba, bb): continue
    n += 1
    try:
        v = a.intersect(b).Volume()
    except Exception as e:
        v = -1
    if abs(v) > 0.05:
        why = ("press fit (roll pin 4.76 in 4.7 hole)" if "Roll pin" in p["name"] + q["name"] else
               "wood thread (screw eye in its pilot)" if "screw eye" in p["name"] + q["name"] and "Stock" in p["name"] + q["name"] else "")
        hits.append((round(v, 2), p["name"], q["name"], why))
print("pairs tested", n)
for h in sorted(hits, reverse=True):
    if not h[3] or os.environ.get("ALL"): print(h)
print("interferences:", len(hits), " unexpected:", sum(1 for h in hits if not h[3]))
