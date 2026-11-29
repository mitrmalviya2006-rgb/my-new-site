#!/usr/bin/env python3
"""Write SPEC.md (design report) and TANK_SPEC.md (for the tank maker) for the scrambler trellis frame."""
import csv
import json
import math
import os

import cadquery as cq

import geometry as G

d = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(d, "preview_data.json")))
S = P["summary"]
T = json.load(open(os.path.join(d, "tank_spec.json")))
pack = os.path.join(d, "make-pack")
bom = list(csv.reader(open(os.path.join(pack, "BOM.csv"))))[1:] if os.path.exists(os.path.join(pack, "BOM.csv")) else []
ver = json.load(open(os.path.join(pack, "verify_pack.json"))) if os.path.exists(os.path.join(pack, "verify_pack.json")) else None
w = lambda n: format(round(n), ",")

L = []
a = L.append
a("# Scrambler trellis frame for the 349cc single\n")
a("Scrambler-style trellis frame: flat bench seat for rider and pillion, twin rear shocks, 19 in front and 17 in rear spoked wheels, and a "
  "15 L tank with Continental GT 650 looks that rests on the two top rails. Same engine and engine mounts as the first frame. All numbers come from "
  "`frame_scrambler.py` (solver in `../frame.py`).\n")
a("Axes: x forward, y left, z up, origin = swingarm pivot centre, millimetres.\n")
a("## 1. Geometry\n")
a("| Item | Value |\n|---|---|")
g = S["geometry"]
for k, v in [("Wheels and tyres", "19 x 2.50 front, 100/90-19 (R %.0f mm); 17 x 4.25 rear, 150/70-17 (R %.0f mm), spoked" % (G.R_F, G.R_R)),
             ("Wheelbase", "%s mm" % w(g["wheelbase"])), ("Rake / trail / fork offset", "%g deg / %.0f mm / %g mm" % (g["rake_deg"], g["trail_mm"], G.FORK_OFFSET)),
             ("Seat height", "%.0f mm, flat bench from x = 48 to -520 (rider + pillion)" % g["seat_height_mm"]),
             ("Swingarm pivot height", "%.0f mm above ground" % G.PIVOT_H), ("Engine ground clearance", "%.0f mm" % g["ground_clearance_mm"]),
             ("Rear suspension", "twin shocks, %g mm eye to eye, leaning %g deg forward, %g mm wheel travel" % (G.SHOCK_LEN, math.degrees(G.SHOCK_LEAN), G.REAR_TRAVEL)),
             ("Head tube", "HT (%.0f, 0, %.0f), HB (%.0f, 0, %.0f), 50 x 3 mm, 140 mm long" % (G.HT[0], G.HT[2], G.HB[0], G.HB[2])),
             ("Rider triangle (side view x, z)", "hip (%g, %g), pegs (%g, %g), grips (%g, %g)" % (G.HIP[0], G.HIP[2], G.PEG[0], G.PEG[2], G.GRIP[0], G.GRIP[2])),
             ("Fuel tank", "GT 650 style, %.0f L usable, %.0f x %.0f x %.0f mm, see TANK_SPEC.md" % (T["capacity_l"], T["length_along_bottom_mm"], T["width_mm"], T["height_mm"])),
             ("Frame size (nodes)", "%s x %s x %s mm" % (w(S["extent_mm"]["x"][1] - S["extent_mm"]["x"][0]), w(S["extent_mm"]["y"][1] - S["extent_mm"]["y"][0]), w(S["extent_mm"]["z"][1] - S["extent_mm"]["z"][0])))]:
    a("| %s | %s |" % (k, v))
a("\nFor comparison, the Triumph Scrambler 900 has a 1445 mm wheelbase, 25.6 deg rake, 109 mm trail, 790 mm seat, 120 mm travel at both ends and the same tyre sizes.\n")
a("## 2. How the trellis was chosen\n")
a("- Straight tubes only, every joint a node (pin-jointed truss), mirror symmetric, no two tubes crossing (at least 30 mm between axes that do not share a node).")
a("- %d nodes and %d tubes, rigidity rank %d = 3j - 6: **isostatic**, nothing redundant." % (S["nodes"], S["members"], S["rigidity_rank"]))
a("- Kept free of tubes: the engine (clearance boxes), the tank, the flat seat pan, the rear tyre **over its whole travel** (120 mm plus a 15 mm fender gap), the airbox under the tank, "
  "the intake path behind the cylinder head, a radiator zone in front of the engine and an exhaust corridor down the front and under the sump.")
a("- A centre node T under the seat carries an X-brace that stops the rear subframe from racking. It sits ahead of the tyre's path; an earlier position over the tyre would have been hit at full bump.")
a("- The bar set comes from `topology_scrambler.py`: start from every allowed bar, remove the least useful ones until the frame is isostatic, then improve by swaps. "
  "The score is tube mass after sizing plus penalties for failing tubes, crossings and flexibility. Four runs from different random starts gave the same answer.")
a("- The engine hangs from the same four ears as in the first frame (M12 bolts through 49 mm spacers). The tank sits on the two top rails on 6.5 mm rubber pads.\n")
a("## 3. Results\n")
a("| Check | Result | Requirement |\n|---|---|---|")
z = S["zone_gap_mm"]
for k, v, req in [("Safety factor, yield (worst tube, worst case)", "%.2f" % S["min_sf_yield"], ">= 2"), ("Safety factor, buckling", "%.2f" % S["min_sf_buckle"], ">= 2"),
                  ("Failing tubes", str(len(S["failing_members"])), "0"), ("Largest node movement, 3 g bump", "%.1f mm" % S["u_max_mm"]["bump_3g"], "small"),
                  ("Gap to engine (clearance boxes)", "%.0f mm" % S["min_gap_to_engine_mm"], ">= 10 mm"),
                  ("Gap to rear tyre at full bump (before a fender)", "%.0f mm" % S["tyre_gap_full_bump_mm"], ">= 15 mm"),
                  ("Gap to tank (tubes that do not carry it)", "%.0f mm" % S["tank_gap_non_rail_mm"], "> 0"),
                  ("Rail to tank (rubber pad)", "%.1f mm" % S["tank_rail_pad_gap_mm"], "pad"),
                  ("Gap to seat pan", "%.0f mm" % z["seat"], "> 0"), ("Gap to airbox zone", "%.0f mm" % z["airbox"], ">= 10 mm"),
                  ("Gap to intake path", "%.0f mm" % z["intake_boot"], ">= 10 mm"), ("Gap to radiator zone", "%.0f mm" % z["radiator"], ">= 10 mm"),
                  ("Gap to exhaust corridor", "%.0f mm" % z["exhaust_corridor"], ">= 10 mm"),
                  ("Nearest tubes that do not share a node", "%.0f mm apart" % S["min_tube_to_tube_gap_mm"], "> 0"),
                  ("Tube mass", "%.1f kg" % S["tube_mass_kg"], "")]:
    a("| %s | %s | %s |" % (k, v, req))
if ver:
    a("| Cut-ready STEP re-imported | %d tubes and %d plates/spacers valid, largest tube overlap %.0f mm3 (sliver at a node) | valid |" % (ver["tubes"], ver["plates_spacers"], ver["max_tube_overlap_mm3"]))
a("")
a("## 4. Load cases\n")
a("Pin-jointed 3D truss (stiffness method). Sprung mass %.0f kg: rider 90 (25 on the pegs), pillion 75 (25 on the pivot area for the pillion pegs), fuel %.1f kg and tank 4.5 kg, "
  "engine with oil, coolant and extras 37.7 kg, a 20 kg allowance for the clutch and gearbox or CVT, misc 30 kg (bars, lights, battery, fender), plus the tubes. "
  "Front wheel load enters the head bearings through the fork, rear wheel load enters the two shock tops and the pivot from the swingarm moment balance.\n" % (S["cases"]["static"]["total_mass_kg"], G.TANK_CAPACITY_L * 0.74))
a("| Case | Front wheel N | Rear wheel N | Both shocks together N | Largest node movement mm |\n|---|---|---|---|---|")
for c, nm in (("static", "Static 1 g"), ("bump_3g", "Bump 3 g"), ("brake_1g", "Braking 1 g")):
    a("| %s | %s | %s | %s | %.1f |" % (nm, w(S["cases"][c]["R_front_N"]), w(S["cases"][c]["R_rear_N"]), w(S["cases"][c]["shock_axial_N"]), S["u_max_mm"][c]))
a("\nThe engine's shake (about 1.1 tonnes-force at 15,000 rpm, mostly at twice engine speed), cornering, crash and fatigue are **not** analysed. Use rubber-bushed engine mounts or keep the first runs at low rpm, and have the frame load-tested.\n")
a("## 5. Nodes (mm)\n")
roles = {"HT": "head tube top", "HB": "head tube bottom", "T": "tail brace centre", "S": "tank rear / seat front", "Q": "mid seat", "C": "tail", "SH": "shock top",
         "D": "swingarm pivot", "E": "engine front mount", "F": "engine rear mount", "P": "footpeg"}
a("| Node | x | y | z | Role |\n|---|---|---|---|---|")
for n, p in P["nodes"].items():
    b = n[:-1] if n.endswith(("L", "R")) and n not in ("HT", "HB") else n
    a("| %s | %.1f | %.1f | %.1f | %s |" % (n, p[0], p[1], p[2], roles.get(b, "")))
a("")
a("## 6. Tubes and forces\n")
a("Sizes: **S** = 19 x 1.6 mm, **M** = 28 x 2 mm (pivot tube), **H** = 50 x 3 mm head tube. ERW mild steel, yield 250 MPa. Forces in N, tension positive.\n")
a("| Tube | Size | Length mm | Static | Bump 3 g | Brake 1 g | SF yield | SF buckle |\n|---|---|---|---|---|---|---|---|")
for m in P["members"]:
    f = m["forces"]
    sb = "tension" if m["sf_buckle"] is None else (">100" if m["sf_buckle"] > 100 else "%.1f" % m["sf_buckle"])
    a("| %s | %s | %s | %s | %s | %s | %.1f | %s |" % (m["id"], m["size"], w(m["len"]), w(f["static"]), w(f["bump_3g"]), w(f["brake_1g"]), m["sf_yield"], sb))
a("")
a("## 7. Making it\n")
a("Everything a fabricator needs is in `make-pack/` (generated by `PACK_CONFIG=scrambler/pack_config.py python make_pack.py` from `engine-chassis/`): "
  "cut-ready STEP with coped tubes, a welded single-body STEP, one STEP and flat pattern per tube, `tube_table.csv` (long-side cut lengths), 1:1 notch templates, "
  "A3 drawings CH-002, plate flat patterns (`plates.dxf`), BOM, jig post table and a build checklist (`../make-pack/CHECKLIST.md` applies).\n")
if bom:
    a("| BOM item | Qty | Size | Mass |\n|---|---|---|---|")
    for r in bom:
        a("| %s | %s | %s | %s |" % (r[0], r[1], r[2], r[4]))
    a("")
a("Rough fabrication cost at a local tube-frame shop with a jig (my estimate, not a quote): **Rs 25,000 to 70,000**. It has 51 tubes against 39 for the first frame, so it takes more cutting and welding time.\n")
a("## 8. Limits and open items\n")
for t in ["The tank is my envelope with GT 650 looks; no official GT 650 tank dimensions are published. Build the tank to `TANK_SPEC.md` so it fits by construction.",
          "Not designed: swingarm (pivot at D, shock lower lugs at x -575, z 20, shock plane about 214 mm from the centreline), seat pan and fender, exhaust (corridor kept free), radiator (zone kept free), pillion pegs, footpeg, brake and gear-lever brackets, lights.",
          "The footpegs hang from two long struts to the seat rails (P-S and P-Q). They sit behind the rider's calves; check the leg room with a mock-up.",
          "Static pin-jointed analysis only: no weld, fatigue, lateral, crash or engine-shake analysis. **Not a certified frame**: weld inspection and a load test are needed before riding.",
          "A one-off home-built motorcycle is hard to register for road use in India; plan for private-land testing first."]:
    a("- " + t)
a("")
a("## 9. Files\n")
a("| File | What it is |\n|---|---|")
for f_, t in [("preview.html", "3D viewer (frame, engine, tank, seat, wheels, shocks, rider triangle)"), ("geometry.py", "every dimension of the bike around the frame"),
              ("tank_envelope.py, tank_envelope.step, tank_outline.dxf, tank_spec.json", "the 15 L tank envelope and its mounts"),
              ("frame_scrambler.py", "solver set-up, clearance checks, results"), ("topology_scrambler.py, members.json", "search for the bar set, and the chosen set"),
              ("pack_config.py, make-pack/", "fabrication pack"), ("results.json, preview_data.json, cutlist.csv", "solver output"), ("gen_spec.py", "writes this file and TANK_SPEC.md")]:
    a("| `%s` | %s |" % (f_, t))
open(os.path.join(d, "SPEC.md"), "w").write("\n".join(L) + "\n")

# ---------------------------------------------------------------- TANK_SPEC.md
tank = cq.importers.importStep(os.path.join(d, "tank_envelope.step")).val()
area = tank.Area()
M = []
b = M.append
b("# Fuel tank specification (GT 650 style, 15 L)\n")
b("For the tank maker. The frame was designed around this envelope, so a tank built to it fits by construction. The real Continental GT 650 tank (12.5 L) has no published drawings; this one keeps its look (long slab sides, knee indents, centre cap) and holds more.\n")
b("| Item | Value |\n|---|---|")
for k, v in [("Usable capacity", "%.1f L (shell volume %.1f L; 95%% usable after wall, baffle and pump)" % (T["capacity_l"], T["shell_volume_l"])),
             ("Length x width x height", "%.0f x %.0f x %.0f mm (length along the bottom, width at the shoulders, height above the bottom)" % (T["length_along_bottom_mm"], T["width_mm"], T["height_mm"])),
             ("Side walls", "lean in by %.0f deg towards the top; knee indents %g mm deep from u %g to %g mm, %g to %g mm above the bottom" % (T["taper_deg"], T["knee"]["depth"], T["knee"]["u0"], T["knee"]["u1"], T["knee"]["v0"], T["knee"]["v1"])),
             ("Plan shape (u forward from the rear end : half width)", ", ".join("%.0f : %.0f" % (u, hw) for u, hw in T["plan"])),
             ("Bottom", "flat plane, tilted %.1f deg (nose up) to sit on the two top rails; 6.5 mm rubber pads between tank and rails" % T["tilt_deg"]),
             ("Position in the bike", "rear end at x = %.0f (over node S), nose at x = %.0f (70 mm behind the head tube for steering lock); bottom at z = %.0f (rear) to %.0f (front)" % (T["x_range"][0], T["x_range"][1], T["bottom_z_rear"], T["bottom_z_front"])),
             ("Shell area and mass", "about %.2f m2; about %.1f kg in 1.2 mm mild steel or %.1f kg in 2 mm 5052 aluminium (my estimate)" % (area / 1e6, area * 1.2 * 7.85e-6, area * 2.0 * 2.68e-6))]:
    b("| %s | %s |" % (k, v))
b("")
b("## Mounts and openings\n")
b("Tank frame: u forward along the bottom from the rear end, w to the left, v up from the bottom. Vehicle frame as in SPEC.md.\n")
b("| Item | Tank frame (u, w, v) | Vehicle frame (x, y, z) | Note |\n|---|---|---|---|")
for k, m in T["mounts"].items():
    b("| %s | %.0f, %.0f, %.0f | %.0f, %.0f, %.0f | %s |" % (k.replace("_", " "), m["local"][0], m["local"][1], m["local"][2], m["vehicle"][0], m["vehicle"][1], m["vehicle"][2], m["note"]))
b("")
b("- Front mount: one M8 stud on the tank bottom into a rubber grommet in the 4 mm cross plate between the rails (plate TANKF in the make-pack).")
b("- Rear mounts: two M8 studs into rubber grommets in 30 x 30 x 4 mm tabs on the rails (plates TANKR).")
b("- Fuel pump: 75 mm flange on the underside between the rails, for an in-tank EFI pump module; outlet and return lines go down towards the throttle body.")
b("- Add a breather or vented cap, a drain or low-point, and an internal baffle across the tank. Pressure-test the tank before fitting.")
b("- Keep 10 mm of air between the tank and everything except the pads (the frame is checked for this).")
b("\nFiles: `tank_envelope.step` (3D envelope in the bike position), `tank_outline.dxf` (side and plan outlines with the mounts, 1:1), `tank_spec.json` (all numbers).")
open(os.path.join(d, "TANK_SPEC.md"), "w").write("\n".join(M) + "\n")
print("SPEC.md and TANK_SPEC.md written")
