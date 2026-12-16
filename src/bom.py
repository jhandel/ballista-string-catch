"""Bill of materials: one source for BOM.md, bom.csv and the page's shopping-list section.

Run: python bom.py   ->  out/BOM.md, out/bom.csv, out/bom_section.html
Listings were found by Amazon search on 16 Dec 2026; links are only ones that search returned.
"""
import csv, html, io, os, re

CHECKED = "16 December 2026"
REPO = "https://github.com/jhandel/ballista-string-catch"

# work: what you do to the part after it arrives ("" = use as bought)
# row: (part_no, need_spec, qty, title, url, buy, work, notes, alt_title, alt_url)
SECTIONS = [
 ("Fasteners", "Use as bought.", [
  ("9", "⅝″-11 × 5½″ hex bolt, Grade 8, partly threaded", "1",
   "Grade 8 hex bolt, 5/8″-11 × 5-1/2″, yellow zinc, partially threaded", "https://www.amazon.com/clp/B00A31IVHA", "1", "",
   "Claw axle. Check the pack quantity on the listing.",
   "70-pack, if that listing is gone", "https://www.amazon.com/Screws-Yellow-Plating-Coarse-Diameter/dp/B07CQ94Z9Y"),
  ("10, 11", "½″-13 × 5½″ hex bolt, Grade 8 (pivot) and Grade 5 or better (mounts), with nylocs and washers", "5",
   "1/2″-13 × 5-1/2″ Grade 8 hex bolts, 4-pack, with flat washers and nylon lock nuts", "https://www.amazon.com/Grade-Bolts-4-Pack-Washers-Nylon/dp/B0GR75BX17", "2 packs", "",
   "Sear pivot and the 4 mount bolts, with 3 spare. Grade 8 on the mounts is an upgrade. The nylocs and flat washers in the packs cover all five; the flat washers go on the pivot.",
   "Grade 8, pack of 10 (add nylocs)", "https://www.amazon.com/Hard-Find-Fastener-014973253660-Piece-10/dp/B008RNST0A"),
  ("12", "5/16″-18 × 5″ hex bolt", "2",
   "Hex cap screws, Grade 5, zinc, 5/16″-18 × 5″, partial thread, 25", "https://www.amazon.com/Hex-Cap-Screws-Grade-Zinc/dp/B01AZW558O", "1", "",
   "Open stop and overtravel stop. 5″ leaves about ¼″ past the nyloc. Partly or fully threaded both work here, since nothing pivots on it. Common at Home Depot and Lowe's too.",
   "Grade 5, black oxide, 25-pack", "https://www.amazon.com/Coarse-Thread-Grade-Medium-Carbon/dp/B07CVNGN5Y"),
  ("13", "5/16″-18 × 4½″ hex bolt", "1",
   "5/16-18 × 4-1/2 hex head bolt, Grade 5, zinc", "https://www.amazon.com/16-18-Head-Bolt-Grade-Zinc/dp/B002YP17KQ", "1", "",
   "Crossbar.",
   "25-pack, fully threaded", "https://www.amazon.com/Fully-Threaded-Grade-Plated-Quantity/dp/B07GT79TL1"),
  ("16", "⅝″-11 nylon-insert lock nut, Grade 8", "1",
   "Grade 8 nylon-insert hex locknuts, 5/8″-11, pack of 10", "https://www.amazon.com/Grade-Nylon-Insert-Hex-Locknuts-11/dp/B00O7S6ARS", "1", "",
   "Axle.", "", ""),
  ("16", "5/16″-18 nylon-insert lock nut", "3",
   "5/16-18 Grade 8 nylon lock nut, 50", "https://www.amazon.com/16-18-Grade-Nylon-Coarse-Thread/dp/B0B5YQKVXV", "1", "",
   "Two stop bolts and the crossbar.",
   "Makers Bolt Grade 8, 25-pack", "https://www.amazon.com/Insert-Locknuts-Yellow-Zinc-Plated-Finish/dp/B0DRMJYNZ6"),
  ("16", "⅝″ SAE flat washer, hardened", "2",
   "5/8″ Grade 8 SAE flat washer, ASTM F436, yellow zinc, 20-pack", "https://www.amazon.com/Yellow-F436-SAE-Washer-INFAST/dp/B0FBHY3H81", "1", "",
   "Under the axle head and nut.",
   "Makers Bolt, 50-pack", "https://www.amazon.com/clp/B0D659NGQT"),
  ("11", "½″ × 1½″ fender washer", "8",
   "1/2″ × 1-1/2″ fender washer, zinc, 25-pack", "https://www.amazon.com/Fender-Washer-B18-21-1-Industrial-Commercial/dp/B0DFK4BPTP", "1", "",
   "Under the mount bolt heads and nuts, to spread the load on the wood.",
   "Prime-Line, 50-pack", "https://www.amazon.com/Prime-Line-9081547-Fender-Washers-50-Pack/dp/B074ZZD7J8"),
  ("16", "5/16″ SAE flat washer", "6",
   "5/16″ Grade 8 flat washer, SAE pattern, yellow zinc, 50", "https://www.amazon.com/Grade-Flat-Washer-SAE-Pattern/dp/B07CVMCDJX", "1", "",
   "Stop bolts and crossbar, both ends.", "", ""),
 ]),
 ("Mechanism parts", "Four of these need a little work before they go in; the Work column says what.", [
  ("5", "³⁄₁₆″ × ¼″ slotted roll pin", "10",
   "Roll pins 3/16 × 1/2, 420 stainless, 25-pack", "https://www.amazon.com/Stainless-Corrosion-Resistant-Manufacturing-Equipment/dp/B085MJR11P", "1", "Cut in half",
   "¼″ pins aren't sold. Cut five ½″ pins in half with a cutoff wheel and file the ends square. Each must finish flush with the ¼″ plate pair: there is only 1⁄32″ to spare in the pocket.",
   "18-8 stainless, 3/16 × 1/2", "https://www.amazon.com/Diameter-Stainless-Steel-Slotted-Spring/dp/B07VD39H17"),
  ("7", "Thrust washer about 1⁄32″ thick, ⅝″ ID", "2",
   "DIN 988 stainless shim washers, M16 × 22 × 1.0 mm, 10", "https://www.amazon.com/Stainless-Adjusting-Washers-Ultra-Thin-Gaskets/dp/B0G6FJ97G3", "1", "",
   "Axle, between claw and frame plate. 1.0 mm is a touch over the 0.8 mm design value and leaves about 0.6 mm clearance in the pocket.", "", ""),
  ("7", "Thrust washer about 1⁄32″ thick, ½″ ID", "2",
   "Precision Brand PB-25133 round shim, 1/2″ ID × 3/4″ OD × 0.020″, 1010 hard steel", "https://www.amazon.com/clp/B002RRNA38", "1", "",
   "Sear pivot. Use one or two per side; anything 0.5 to 1.0 mm thick that fits over ½″ works.", "", ""),
  ("8, 14", "½″ OD × 5/16″ ID steel tube: 4 stop spacers 5/16″ long, 1 crossbar tube 81 mm (3³⁄₁₆″)", "1 tube",
   "1/2″ OD × 5/16″ ID × 8″ seamless steel tube, 2-pack", "https://www.amazon.com/MetalSpacersOnline-Spacer-Seamless-Straight-Tubing/dp/B0DS95BJMP", "1", "Cut to length",
   "Cut four spacers exactly 5/16″ (7.9 mm), the pocket depth, and the crossbar tube at 81 mm. A hacksaw is fine; square and deburr the ends. Uses about 4½″ of one tube.", "", ""),
  ("15", "⅜″ ball-lock quick-release pin, at least 4¼″ grip", "1",
   "3/8 dia., 4.50 grip length, quick release pin, stainless steel", "https://www.amazon.com/4-50-Quick-Release-Stainless-Steel/dp/B002GPLD1M", "1", "",
   "The safety pin. Its grip must span both frame plates, both claws and the stock (4¼″). Most ⅜″ pins on Amazon are 4″ or shorter, so check the grip before you buy.",
   "SBD 3/8″ × 5-1/2″ grip (sticks out 1¼″ more)", "https://www.amazon.com/Release-Length-Locking-Ergonomic-Aluminum-Selectorized/dp/B07FLM1BR7"),
  ("15", "Red flag for the safety pin", "1",
   "Remove Before Flight key chain, red, 3-pack", "https://www.amazon.com/Rotary13B1-Remove-Before-Flight-Chain/dp/B00W63X0LA", "1", "",
   "Clip it to the pin's ring so nobody misses that the safety is in.", "", ""),
  ("6", "Torsion spring, ¾″ ID, 0.047″ music wire, about 6 coils, straight legs, one left-hand and one right-hand", "2",
   "K&S music wire, 0.047″ × 36″", "https://www.amazon.com/Music-Wire-0-047-36-Pack/dp/B000BPQNTG", "2", "Wind",
   "No stock spring fits the ⅜″ recess round a ⅝″ axle, so wind the pair. Clamp a ⅝″ bolt in a vise, wind 6¼ close coils and leave two straight legs about 1″ long; one clockwise, one counter-clockwise. Springback opens the coil to about ¾″ ID. Each takes about 18″ of wire, so two packs allows practice tries.",
   "K&S 0.047″ × 12″, 3 wires", "https://www.amazon.com/K-S-Precision-Metals-502/dp/B0006MZNAE"),
  ("17", "Extension spring, about 6″ over the hooks, ½″ OD, about 0.7 lbf/in", "1",
   "Prime-Line SP 9622 extension spring, 0.054″ × 5/8″ × 6-1/2″, 2-pack", "https://www.amazon.com/clp/B008RGBI0U", "1", "Move the eye",
   "Closest stock spring. Its rate is close to the design's, but it is ½″ longer, so drill the screw-eye pilot ¾″ further forward than the template: 4 17/32″ ahead of the axle line. With the lanyard slack, both arms should snap forward.", "", ""),
  ("18", "¼″ screw eye, lag thread", "1",
   "Prime-Line 9067428 screw eye, 1/4″ × 3-3/4″, zinc, 10-pack", "https://www.amazon.com/Prime-Line-9067428-Screw-Thread-Plated/dp/B074ZMYKXW", "1", "",
   "Return-spring anchor, in a 5/32″ pilot on the bottom centreline, eye about ⅝″ below the wood.",
   "Hindley 41101, single", "https://www.amazon.com/Hindley-41101-Plated-Screw-Thread/dp/B000M2WZ5Y"),
  ("19", "Lanyard", "1",
   "Amazon Basics 550 Type III paracord, 100 ft", "https://www.amazon.com/clp/B08HNZB3PZ", "1", "",
   "Tie to the middle of the crossbar tube, beside the spring hook. Pick a bright colour.", "", ""),
  ("", "Molybdenum disulfide assembly paste", "1",
   "Molykote G-n metal assembly paste, 2.8 oz", "https://www.amazon.com/Molykote-G-n-Metal-Assembly-Paste/dp/B01L7W603K", "1", "",
   "Claw faces, sear noses and both pivots. The lanyard-pull figures assume lubricated steel.",
   "Moly AP 43003", "https://www.amazon.com/Anti-Seize-Technology-Metal-Assembly-Paste/dp/B00VM2S1LU"),
 ]),
 ("Tools for this build", "The sizes a general workshop may not have. Ordinary drill bits (5/16″, ½″, ⅛″, 5/32″), a router, a drill press or guide blocks, a vise and a cutoff wheel or hacksaw are assumed.", [
  ("", "⅝″ drill bit, for the claw axle hole through the wood", "1",
   "Hertel HSS drill, 5/8″, 1/2″ reduced shank, 6″ long", "https://www.amazon.com/Hertel-Reduced-Cutting-Finish-Straight-Cylindrical/dp/B0FR9YZCP7", "1", "",
   "Hole A, drilled halfway from each side.", "", ""),
  ("", "1⅜″ Forstner bit", "1",
   "Freud PB-010 Forstner bit, 1-3/8″", "https://www.amazon.com/Freud-PB-010-1-3-Dia-Forstner/dp/B0000AV72I", "1", "",
   "Spring recess R, ⅜″ deep, centred on a ⅝″ dowel plug in hole A.",
   "Irwin Marples 1-3/8″", "https://www.amazon.com/clp/B01JIKA6Q0"),
  ("", "½″ top-bearing pattern bit", "1",
   "Freud 42-116 flush trim bit, 1/2″ diameter, 1/2″ shank, bearing", "https://www.amazon.com/Freud-Bearing-Flush-Shank-42-116/dp/B0000225YD", "1", "",
   "Pockets, 5⁄16″ deep, following the printed router template. Check the bearing is on top (shank end) for template work.", "", ""),
  ("", "⅜″ × 6″ long drill bit", "1",
   "DEWALT DW1611 3/8″ × 6″ aircraft drill bit", "https://www.amazon.com/clp/B006EHMLJ6", "1", "",
   "Claw-lock hole L at assembly: one pass through both frame plates, both claws and the stock (4¼″).",
   "Greycore 3/8″ × 6″ aircraft bit, 2-pack", "https://www.amazon.com/Greycore-Tools-Aircraft-Extension-2-Pack/dp/B0FPRMF3XV"),
  ("", "⅜″ chucking reamer", "1",
   "HSS 3/8″ chucking reamer, straight shank, straight flute", "https://www.amazon.com/HSS-Chucking-Reamer-Straight-Shank/dp/B008TWVFZK", "1", "",
   "Brings the steel in hole L to a true ⅜″ so the safety pin slides in cleanly.", "", ""),
  ("", "½″ and ⅝″ hardwood dowel", "1 each",
   "Woodpeckers 1/2″ × 72″ hardwood dowels, 10", "https://www.amazon.com/clp/B07119VSP9", "1", "",
   "½″ dowels locate the router template in the mount holes. A short ⅝″ dowel plugs hole A to centre the Forstner bit.",
   "5/8″ × 36″ dowels, bag of 5", "https://www.amazon.com/clp/B00UA83FEA"),
  ("", "Double-sided template tape", "1",
   "XFasten double-sided woodworking tape, 2″ × 90 ft", "https://www.amazon.com/XFasten-Woodworking-Residue-Free-Templates-Clearance/dp/B0FGDLMDGY", "1", "",
   "Holds the router template to the stock.", "", ""),
 ]),
]

NOT_AMAZON = [
 ("Steel plates", "Cut at home on the laser from the three DXFs in docs/files/ (millimetres), each four times from ⅛″ (0.125″) sheet. Sheet: about 12″ × 18″ of 4130 for the four claw and four sear layers, and about 12″ × 24″ of A36 or other mild steel for the four frame plates, each with room for a test cut. Mild steel is fine for a first, prototype claw. "
  "Suggestions for the cut: (1) cut a test coupon with a ⅝″ and a ½″ hole first and check the bolts slide in, adjusting kerf compensation if they don't; "
  "(2) nitrogen or air assist leaves a clean edge, while oxygen leaves oxide scale that must come off the claw notch, sear nose and holes before you stone them, because scale flakes under load; "
  "(3) knock the dross off the underside so each pair of layers sits dead flat; (4) number the layers as they come off the bed and keep each pair facing the same way.", []),
 ("Stock", "Two 2×6s and a strip of ¾″ plywood, laminated to 3¾″ × 5½″: a lumber yard or home centre.", []),
 ("3D-printed jigs", "The router template and drill guide blocks (STL in docs/files/). Print them yourself or through a print service; the template needs a 250 × 210 mm bed, or use the paper template on MDF.", []),
]

# Where to buy: (key, note). Keys: store = Home Depot / Lowe's shelf item; check = sometimes in store, look first;
# amazon = order it; auto = auto-parts store. Matched on the start of the design spec. Store stock wasn't checked.
WHERE = {
 "⅝″-11 × 5½″": ("amazon", "Stores don't list ⅝″-11 Grade 8 at 5½″. Home Depot has Grade 8 ⅝″-18 × 5½″ (fine thread); that works as the axle with a ⅝″-18 nyloc."),
 "½″-13 × 5½″": ("check", "Grade 5 at 5½″ is common in store and fine for the mounts. Grade 8 at 5½″ wasn't found in store, so order the pivot bolt if they don't have it."),
 "5/16″-18 × 5″": ("store", ""),
 "5/16″-18 × 4½″": ("store", ""),
 "⅝″-11 nylon": ("store", "Match the thread to your axle bolt: ⅝″-18 if you use the fine-thread store bolt."),
 "5/16″-18 nylon": ("store", ""),
 "⅝″ SAE": ("store", ""),
 "½″ × 1½″": ("store", ""),
 "5/16″ SAE": ("store", ""),
 "³⁄₁₆″ × ¼″": ("store", "Home Depot has Prime-Line ³⁄₁₆″ × 1″; cut ¼″ pieces from them."),
 "Thrust washer about 1⁄32″ thick, ⅝″": ("amazon", "Lowe's Hillman ⅝″ × 1″ × 18 ga machine bushing is a tight backup: 1.2 mm leaves about 0.4 mm in the pocket."),
 "Thrust washer about 1⁄32″ thick, ½″": ("amazon", "A thin Hillman ½″ machine bushing at Lowe's would also do."),
 "½″ OD × 5/16″ ID": ("amazon", "Not in either store at this size."),
 "⅜″ ball-lock": ("amazon", "Store pins top out around 2¾″ grip."),
 "Red flag": ("amazon", "Or red flagging tape from the store."),
 "Torsion spring": ("amazon", "Or a hobby shop; Lowe's carries K&S wire but 0.047″ wasn't listed."),
 "Extension spring": ("store", "Home Depot's Everbilt 4-pack includes a ⅝″ × 6½″ spring, the same size. Check it by hand: stretched to about 8⅜″ it should take under 3 lb."),
 "¼″ screw eye": ("store", ""),
 "Lanyard": ("store", ""),
 "Molybdenum": ("auto", "Sold as moly assembly lube."),
 "⅝″ drill bit": ("store", ""),
 "1⅜″ Forstner": ("store", ""),
 "½″ top-bearing": ("store", "Home Depot has the Diablo DR50102."),
 "⅜″ × 6″": ("check", "Aircraft-length bits are sometimes in store."),
 "⅜″ chucking reamer": ("amazon", ""),
 "½″ and ⅝″ hardwood": ("store", ""),
 "Double-sided": ("store", ""),
}
WHERE_LABEL = {"store": "Store", "check": "Store (check)", "amazon": "Amazon", "auto": "Auto parts"}


def where(need):
    k = [k for k in WHERE if need.startswith(k)]
    assert len(k) == 1, (need, k)
    return WHERE[k[0]]


def amazon_list():
    return [(no, need, title, url) for sec, no, need, q, title, url, buy, work, notes, at, au in rows() if where(need)[0] == "amazon"]


COLS = ["section", "part_no", "design_spec", "qty_needed", "where_to_buy", "where_note", "work", "amazon_listing", "url", "packs_to_buy", "notes", "alternative", "alternative_url"]


def rows():
    for sec, _, items in SECTIONS:
        for r in items:
            yield (sec,) + r


def write_csv(path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLS)
        for sec, no, need, q, title, url, buy, work, notes, at, au in rows():
            wk, wn = where(need)
            w.writerow([sec, no, need, q, WHERE_LABEL[wk], wn, work, title, url, buy, notes, at, au])


def md():
    o = ["# Bill of materials: everything to order", "",
         "Every bought part for one complete catch (both sides), each with an Amazon listing, plus the few tools the build needs that a general workshop may not have. "
         "Only the steel plates, the wood and the 3D-printed jigs come from elsewhere; [the last section](#not-from-amazon) says where. "
         "Part numbers match the [parts list](README.md#parts), the exploded view and the 3D model. Spreadsheet: [bom.csv](bom.csv).", "",
         f"Links were found by Amazon search on {CHECKED}. Amazon doesn't allow automated page checks, so stock and prices weren't confirmed: "
         "check size, grade and pack quantity on each page before you order. Where a second listing is given, it is a fallback if the first is gone.", "",
         "Parts marked in **Work** need a small job before assembly: cutting, winding or moving a hole. Everything else goes in as bought.", "",
         "**Where** says what you can pick up at Home Depot or Lowe's (*Store*), what is sometimes there (*Store (check)*), "
         "and what to order (*Amazon*). Store stock varies, so call or check the store's site first.", "",
         "### Order from Amazon first", "", "Everything else is in a hardware store or an auto-parts store.", ""]
    o += [f"- {('#' + no + ' ') if no else ''}{need}: [{title}]({url})" for no, need, title, url in amazon_list()]
    o += [""]
    for sec, intro, items in SECTIONS:
        o += [f"## {sec}", "", intro, "", "| Part # | What the design needs | Need | Where | Amazon listing | Buy | Work | Notes |", "|---|---|---:|---|---|---:|---|---|"]
        for no, need, q, title, url, buy, work, notes, at, au in items:
            wk, wn = where(need)
            n = notes + (f" Fallback: [{at}]({au})." if au else "") + (f" *Where:* {wn}" if wn else "")
            o.append(f"| {no} | {need} | {q} | **{WHERE_LABEL[wk]}** | [{title}]({url}) | {buy} | {('**' + work + '**') if work else ''} | {n} |")
        o.append("")
    o += ["## Not from Amazon", ""]
    for what, text, links in NOT_AMAZON:
        text = text.replace("docs/files/", "[`docs/files/`](docs/files/)")
        o.append(f"- **{what}:** {text}" + (" " + ", ".join(f"[{t}]({u})" for t, u in links) + "." if links else ""))
    return "\n".join(o) + "\n"


def e(s):
    return html.escape(s, quote=True)


def a(t, u):
    return f'<a href="{e(u)}" target="_blank" rel="noopener noreferrer">{e(t)}</a>'


def section_html():
    o = ['<div class="amz"><h3>Order these from Amazon first</h3><p class="note">Everything else is a Home Depot or Lowe\'s shelf item (or an auto-parts store, for the moly paste). '
         'Each row below says where; store stock varies, so check before you drive.</p><ul>']
    o += [f"<li>{('<b>#' + e(no) + '</b> ') if no else ''}{e(need)}: {a(title, url)}</li>" for no, need, title, url in amazon_list()]
    o.append("</ul></div>")
    for sec, intro, items in SECTIONS:
        o.append(f'<h3>{e(sec)}</h3><p class="note">{e(intro)}</p><div class="scroll"><table class="bom"><thead><tr>'
                 '<th>#</th><th>What you need</th><th class="n">Need</th><th>Where</th><th>Amazon</th><th class="n">Buy</th></tr></thead><tbody>')
        for no, need, q, title, url, buy, work, notes, at, au in items:
            w = f'<span class="work">{e(work)}</span> ' if work else ""
            alt = f'<br><small>Fallback: {a(at, au)}</small>' if au else ""
            wk, wn = where(need)
            wh = f'<span class="where w-{wk}">{WHERE_LABEL[wk]}</span>' + (f'<small>{e(wn)}</small>' if wn else "")
            o.append(f'<tr><td class="no">{e(no)}</td><td><b>{e(need)}</b><small>{w}{e(notes)}</small></td>'
                     f'<td class="n">{e(q)}</td><td>{wh}</td><td>{a(title, url)}{alt}</td><td class="n">{e(buy)}</td></tr>')
        o.append("</tbody></table></div>")
    o.append('<h3>Not from Amazon</h3><ul class="bomx">')
    for what, text, links in NOT_AMAZON:
        text = e(text).replace("docs/files/", "the downloads")
        o.append(f"<li><b>{e(what)}:</b> {text}" + (" " + ", ".join(a(t, u) for t, u in links) + "." if links else "") + "</li>")
    o.append("</ul>")
    return "".join(o)


if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    open("out/BOM.md", "w").write(md())
    write_csv("out/bom.csv")
    open("out/bom_section.html", "w").write(section_html())
    n = sum(1 for _ in rows())
    assert all(re.match(r"https://(www\.)?amazon\.com/", r[5]) for r in rows())
    for r in rows(): where(r[2])
    print(n, "rows")
