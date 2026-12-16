"""Assemble index.html from page_template.html + out/page_data.json + out/assembly.json."""
import json
t = open("page_template.html").read()
a = json.load(open("out/assembly.json")); r = json.load(open("out/report.json"))["params"]
rh = (25.0 - r["y_top"]) / 25.4
t = (t.replace("/*DATA*/", open("out/page_data.json").read())
      .replace("/*ORTHO*/", a["ortho"]).replace("/*SECTION*/", a["section"])
      .replace("/*RH*/", f'{rh:.2f}″ (9/16″)').replace("/*ARM*/", f'about {r["arm_below_stock_mm"] / 25.4:.1f}″'))
c = json.load(open("out/stock_cuts.json"))
rows = "".join(f'<tr><td><b{" style=\'color:var(--red)\'" if r["key"] == "L" else ""}>{r["key"]}</b> {r["what"]}{" (assembly only)" if r["key"] == "L" else ""}</td>'
               f'<td>{r["drill"]}</td><td>{r["x"]}</td><td>{r["down"]}</td></tr>' for r in c["table"])
t = (t.replace("/*CUTSVG*/", c["svg"]).replace("/*CUTROWS*/", rows).replace("/*EYE*/", c["eye_ahead"])
      .replace("/*SADDLE*/", " × ".join(str(round(v) if v > 20 else v) for v in c["template_mm"]))
      .replace("/*DPLATE*/", " × ".join(str(v) for v in c["drill_plate_mm"])))
x = json.load(open("out/exploded.json"))
t = (t.replace("/*EXPLODED*/", x["svg"])
      .replace("/*XPARTS*/", "".join(f"<li><b>{n}</b><span>{w}</span><em>× {q}</em></li>" for n, w, q in x["parts"])))
m3 = json.load(open("out/catch_3d.json"))
t = t.replace("/*STOCKLEN*/", f'{m3["stock_len_in"]:g}')
t = t.replace("/*BOM*/", open("out/bom_section.html").read())
assert "/*" not in t.split("<script")[0], "unfilled placeholder"
open("index.html", "w").write(t)
print(len(t))
