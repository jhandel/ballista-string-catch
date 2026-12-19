# Ballista string catch

A self-latching string catch (trigger and lock) for an SCA siege ballista powered by a truck leaf spring. It is built like a crossbow nut or a car door latch: a rotary steel claw closes on the rope as you crank it back, and a hooked sear holds it until you pull a lanyard. One pin locks both claws, so the engine can be moved loaded.

**[Open the interactive design page and 3D model →](https://jhandel.github.io/ballista-string-catch/)**

Turn the model round, explode it with a slider, and tap any part to name it. The page also has the animated mechanism, load tables, cut drawings and the test plan.

![Exploded view of the catch with every part and fastener numbered](docs/files/exploded_view.svg)

## Sized for

| | |
|---|---|
| String | ½″ static polyester arborist rope, 9,000 lbf MBS |
| Bolts | 1.125″ OD yellow PEX gas pipe (1″ ID) |
| Stock | 5′ laminated: 2×6 + ¾″ plywood + 2×6, 3¾″ × 5½″ |
| Prod | 48″ truck leaf spring, mounted at the front, top below the top of the stock |
| Design string force | 1,000 lbf at the catch (every load scales in a straight line from this) |

## How it works

![Animation of the catch latching and firing](docs/files/catch_animation.gif)

The catch is two mirror-image halves, one on each side of the stock. Each half is a claw and a sear sitting in a 5⁄16″ pocket routed into the side face, with a steel frame plate bolted over it as the lid. The middle of the stock stays solid. The rope crosses the top of the stock between the two claws, and the two trigger arms hang out of the bottom, joined by a crossbar where the lanyard ties on.

1. **Crank back.** The draw hook (under 2″ wide) runs down the top of the stock between the claws and pulls the rope into both open throats.
2. **The claws snap shut.** The rope hits the tall rear fingers and rolls both claws closed. The sears drop into the notches together with a click.
3. **Ease the crank.** Back off a turn so the claws settle 4° forward onto the sears, then unhook.
4. **Pin it.** Push in the ⅜″ claw-lock pin. It runs through both frame plates, both claws and the stock, and only fits when both claws are fully latched, so a pin that goes in is also a check.
5. **Load and move.** Lay the bolt on the stock against the rope. The claws are pinned to the frame, so the trigger does nothing even if it is knocked.
6. **Pull the pin on command.** Lanyard slack, crew clear.
7. **Fire.** Pull the lanyard to the rear. After a short take-up both sears break at 12° and the claws flip open 55° against the rear stops.
8. **Reset.** Nothing to do. The return spring under the stock pulls the crossbar forward so both sears ride the claws, ready to drop in on the next draw. The lobe each sear rides on is a gentle spiral (it falls 4.5 mm toward its open end), so that same push turns the claw open and holds it there. There is no claw spring.

Removing the sear would make the lanyard pull against the full claw load, around 500 lbf. An off-the-shelf release hook would lose self-latching and sit exactly where the bolt has to touch the rope.

## Loads

Lanyard pull assumes greased or moly-pasted steel faces (friction 0.10). Dry steel raises it by about 60%, and the return spring adds about 2 lbf.

| String | Sear load | Axle load | Lanyard pull |
|---:|---:|---:|---:|
| 300 lbf | 148 lbf | 436 lbf | 6.9 lbf |
| 500 lbf | 247 lbf | 727 lbf | 11.5 lbf |
| 750 lbf | 370 lbf | 1,091 lbf | 17.2 lbf |
| **1,000 lbf** | **493 lbf** | **1,454 lbf** | **22.9 lbf** |

Stress at 1,000 lbf, against A36 plate (250 MPa) and Grade 8 bolts (896 MPa), ignoring help from the wood:

| Location | Stress | Margin to yield |
|---|---:|---:|
| Sear face contact | 17 MPa | 15× |
| Claw holding finger, bending | 75 MPa | 3.3× |
| Axle hole bearing, claw and frame plates | 40 MPa | 6.2× |
| Claw-lock pin shear, if the sear failed | 30 MPa | 8.3× |
| ½″ axle bending | 115 MPa | 7.8× |
| ½″ sear pivot bending | 39 MPa | 23× |

The ½″ Grade 8 axle runs in double shear, good for about 25,500 lbf: over 17 times the 1,454 lbf axle load at 1,000 lbf of string.

## Parts

Every part the string load passes through is flat steel cut from ⅛″ sheet and stacked in pinned pairs. There are no printed parts in the catch. The numbers match the exploded view and the 3D model.

| # | Part | Qty |
|---:|---|---:|
| 1 | Stock: 2×6 + ¾″ ply + 2×6, with a 5⁄16″ pocket in each outer face | 1 |
| 2 | Frame plate layer, ⅛″ A36 ([DXF](docs/files/steel_frame_plate_eighth_inch_x4.dxf)) | 4 |
| 3 | Claw layer, ⅛″ 4130; mild steel is fine for a prototype ([DXF](docs/files/steel_claw_plate_eighth_inch_x4.dxf)) | 4 |
| 4 | Sear and trigger-arm layer, ⅛″ 4130 ([DXF](docs/files/steel_sear_trigger_plate_eighth_inch_x4.dxf)) | 4 |
| 5 | Roll pin, ³⁄₁₆″ × ¼″ (2 per claw, 3 per sear) | 10 |
| 6 | Thrust washer, about 1⁄32″ steel shim, ½″ ID (axle and pivot) | 4 |
| 7 | Stop spacer, ½″ OD × 5⁄16″ steel | 4 |
| 8 | Claw axle, ½″-13 × 5½″ Grade 8 | 1 |
| 9 | Sear pivot, ½″-13 × 5½″ Grade 8 | 1 |
| 10 | Mount bolt, ½″-13 × 5½″ Grade 5, large washers | 4 |
| 11 | Stop bolt, 5/16″-18 × 5″ | 2 |
| 12 | Crossbar bolt, 5/16″-18 × 4½″ | 1 |
| 13 | Crossbar tube, ½″ OD × 81 mm (3³⁄₁₆″) | 1 |
| 14 | Claw-lock ball-lock pin, ⅜″, at least 4¼″ grip (4½″ is common), red flag | 1 |
| 15 | Nyloc nut, plus a washer at each end of each bolt | 9 |
| 16 | Trigger-return spring: extension, ~6″ over hooks, ½″ OD, ~1.2 lbf at 6½″, under 3 lbf at 8⅜″ | 1 |
| 17 | ¼″ screw eye | 1 |
| 18 | Lanyard | 1 |

Cut each DXF (millimetres) **four times**: two layers for each side.

**Buying everything:** [BOM.md](BOM.md) has an Amazon listing for every bought part and for the less common tools, with quantities, fallbacks, the three parts that need a small job before assembly (cut or move a hole), whether Home Depot or Lowe's carries each one, and sheet sizes and laser notes for the steel plates ([bom.csv](bom.csv) for a spreadsheet). The same list is on the [web page](https://jhandel.github.io/ballista-string-catch/#bom).

## Files

| File | What it is |
|---|---|
| [catch_assembly.step](docs/files/catch_assembly.step) | Solid model, assembled, every part named. Z up, X along the stock. Opens in Fusion, Onshape, SolidWorks or FreeCAD. |
| [catch_exploded.step](docs/files/catch_exploded.step) | The same parts pulled apart along the bolt axes |
| [catch_exploded.glb](docs/files/catch_exploded.glb) | Exploded model for any glTF viewer (Windows 3D Viewer, Blender, phone AR) |
| [steel_*_x4.dxf](docs/files/) | Laser-cut outlines for the three plates, in mm |
| [BOM.md](BOM.md) | Shopping list: every bought part and tool, with order links |
| [stock_templates_print_at_100pct.pdf](docs/files/stock_templates_print_at_100pct.pdf) | Full-size drilling and pocket templates for US Letter. Print at 100% and check the scale bars. |
| [jig_pocket_router_template.stl](docs/files/jig_pocket_router_template.stl) | 3D-printed router template for the side pockets (245 × 204 × 12.7 mm; needs a 250 × 210 mm bed). Flip it for the other face. |
| [jig_drill_plate.stl](docs/files/jig_drill_plate.stl) | One-piece drill plate for all eight through holes (244 × 122 × 50 mm; needs a 250 × 210 mm bed). Lip registers on the stock's top face; 25 mm guide bores; clamp pads. Prints with no supports. |
| [exploded_view.svg](docs/files/exploded_view.svg) | Printable exploded drawing with the parts list |

The 3D model was checked for clashes, assembled and exploded. Every pair of parts was intersected, and the only overlaps are deliberate: the roll pins are a press fit, and the screw eye threads into its pilot hole.

## Making it

### Steel

- Cut each DXF four times from ⅛″ sheet. The claw and sear outlines are the mechanism: cut them exactly as drawn, with no smoothing or simplifying in the laser software. Sheet sizes and laser suggestions are in the [BOM](BOM.md#not-from-amazon).
- Make each pair of layers act as one. Line the two layers up on a bolt through the axle or pivot hole, clamp them, and press in the roll pins. File any proud pin end flush, because there is only 1⁄32″ to spare each side in the pocket. Then file and stone the claw's notch, engagement face and throat, and the sear nose, as a pair. They should be flat and flush across both layers and square to the plate. If one layer stands 0.1 mm proud, it takes nearly all the load. Don't weld the layers, because welding warps them.
- Round every edge the rope touches (throat, holding finger, trip finger) to about ⅛″ radius and polish it.
- The claw-lock hole is cut at 8 mm on purpose. Assemble, latch both claws, then drill and ream ⅜″ through both frame plates, both claws and the stock in one pass.

### Cutting the stock

All dimensions are measured from the **axle line** and from the top of the stock. The axle line is a line squared round the stock where the rope sits at full draw. Only the outer 2×6 faces are cut, so the plywood core is never touched.

| Hole | Drill | From axle line | Below top |
|---|---|---|---|
| A, claw axle | 1/2″ | on the line | 13/32″ (10.7 mm) |
| P, sear pivot | 1/2″ | behind 2 5/8″ (66.4 mm) | 1 3/8″ (34.9 mm) |
| S1, overtravel stop | 5/16″ | ahead 1 19/32″ (40.4 mm) | 1 23/32″ (43.4 mm) |
| S2, open stop | 5/16″ | behind 2 1/32″ (51.9 mm) | 17/32″ (13.4 mm) |
| M1 / M2, mount bolts | 1/2″ | ahead 2 13/16″ (71.8 mm) | 1 1/32″ / 3 25/32″ |
| M3 / M4, mount bolts | 1/2″ | behind 5 13/32″ (137.2 mm) | 1 1/32″ / 3 25/32″ |
| L, claw-lock pin (at assembly) | 3/8″ | behind 1″ (25.6 mm) | 19/32″ (15.2 mm) |

The screw eye goes in the bottom face on the centreline, 3 25/32″ ahead of the axle line (5/32″ pilot).

Order of work:

1. **Mark** the axle line square round all four faces.
2. **Clamp the drill plate** on side A: lip over the top face, both V notches on the axle line, a bar clamp through each CLAMP pad from the bottom edge, and a scrap board clamped on side B behind the holes.
3. **Drill** all eight holes straight through from side A with 6″ bits, each the size stamped beside its bore (½″ A, P and M1–M4; 5/16″ S1 and S2). Run each bit through its bore by hand once first, and back out to clear chips every inch or so.
4. **Rout face A.** Pin the router template with ½″ dowels through M1–M4 and add carpet tape. Use a ½″ top-bearing pattern bit 5⁄16″ deep, in two passes, clockwise round the window.
5. **Rout face B.** Flip the template and repeat on the other face.
6. **Finish.** Pilot and fit the screw eye. Leave L for assembly.

Clamp scrap blocks where the pocket runs out through the top and bottom edges to stop tear-out.

### Assembly

- **Build each side, in order:**
  1. Claw onto the axle.
  2. Sear onto its pivot, with its arm down through the pocket.
  3. A 1⁄32″ washer on each.
  4. The stop spacers.
  5. The frame plate.

  Then bolt the crossbar through the bottoms of both arms, with its tube between them.
- **Return spring:** run it from the middle of the crossbar tube to the screw eye, with the eye about ⅝″ below the wood. It also opens the claws after each shot: with the lanyard slack, turn a claw part-way shut by hand and let go, and it should swing back open. If you use the 6½″ stock spring from the [BOM](BOM.md), drill the screw-eye pilot ¾″ further forward than the template, 4 17/32″ ahead of the axle line.
- **Tighten everything.** The moving plates float in their pockets with about 1⁄32″ to spare. If a claw binds, that pocket is shallow: shim the frame plate or take a light pass off the floor.
- **Lubricate:** moly paste on the claw faces, sear noses and both pivots.

## Before it goes on the field

- **Measure the draw.** Put a crane scale in the crank line at full draw. Every figure here scales from that number.
- **Bench cycle.** Latch and release 50 times by hand with a length of the rope. Both sears must always click in together, and the pin must not go in unless both claws are latched.
- **Proof load.** Hold 1.5× your measured draw for 10 minutes, on the sear alone and then on the claw-lock pin alone. Nobody in front, and the string restrained.
- **Live shots** with test bolts, then re-inspect the faces, roll pins and crossbar bolt.
- **Every event:** check the claw face and sear nose for peening, the claw-lock hole for wear, the pockets for crushed wood, and the rope where the claws grip it. Replace plates as matched sets.
- **Rules:** check against your kingdom's siege rules and the Society siege handbook, and have your siege marshal inspect it. Some rule sets don't allow moving a cocked engine whatever safeties it has.

**Status:** this is a design that has been checked in software but not yet built or tested. Treat every number as a starting point until the bench and proof-load tests pass.

## Regenerating

Everything is generated from [`src/catch_gen.py`](src/catch_gen.py). The stock size, rope height and other assumptions are set at the top of that file. Run the scripts from `src/`; output goes to `src/out/`.

```bash
cd src && pip install -r requirements.txt
```

```bash
python catch_gen.py && python page_data.py && python assembly_views.py && python anim.py && python stock_templates.py && python exploded.py
```

```bash
python model3d.py && python interference3d.py && python build_page.py
```

`stock_templates.py` needs [OpenSCAD](https://openscad.org) on the path to export the jig STLs. `model3d.py` and `interference3d.py` need CadQuery. The 3D viewer on the page uses [three.js](https://threejs.org) from a CDN.

## License

The design is licensed under [CC BY-SA 4.0](LICENSE). That covers this write-up, the drawings, the DXF cut files, the STEP and GLB models, the templates and jigs, and the page in `docs/`. You may build, share and adapt it, including commercially, as long as you credit Josh Handel, link this repository and share adapted designs under the same license.

The scripts in `src/` are licensed under the [MIT License](src/LICENSE). Files generated by running them are part of the design and fall under CC BY-SA 4.0.

The design is provided as is, without warranty. Siege engines store a lot of energy: you build and use one at your own risk, under your group's rules and marshals.
