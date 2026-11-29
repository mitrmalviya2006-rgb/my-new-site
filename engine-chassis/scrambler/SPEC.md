# Scrambler trellis frame for the 349cc single

Scrambler-style trellis frame: flat bench seat for rider and pillion, twin rear shocks, 19 in front and 17 in rear spoked wheels, and a 15 L tank with Continental GT 650 looks that rests on the two top rails. Same engine and engine mounts as the first frame. All numbers come from `frame_scrambler.py` (solver in `../frame.py`).

Axes: x forward, y left, z up, origin = swingarm pivot centre, millimetres.

## 1. Geometry

| Item | Value |
|---|---|
| Wheels and tyres | 19 x 2.50 front, 100/90-19 (R 331 mm); 17 x 4.25 rear, 150/70-17 (R 321 mm), spoked |
| Wheelbase | 1,450 mm |
| Rake / trail / fork offset | 26 deg / 109 mm / 47 mm |
| Seat height | 808 mm, flat bench from x = 48 to -520 (rider + pillion) |
| Swingarm pivot height | 345 mm above ground |
| Engine ground clearance | 218 mm |
| Rear suspension | twin shocks, 350 mm eye to eye, leaning 20 deg forward, 120 mm wheel travel |
| Head tube | HT (598, 0, 436), HB (660, 0, 310), 50 x 3 mm, 140 mm long |
| Rider triangle (side view x, z) | hip (-90, 560), pegs (250, 0), grips (520, 730) |
| Fuel tank | GT 650 style, 15 L usable, 481 x 290 x 207 mm, see TANK_SPEC.md |
| Frame size (nodes) | 1,140 x 470 x 436 mm |

For comparison, the Triumph Scrambler 900 has a 1445 mm wheelbase, 25.6 deg rake, 109 mm trail, 790 mm seat, 120 mm travel at both ends and the same tyre sizes.

## 2. How the trellis was chosen

- Straight tubes only, every joint a node (pin-jointed truss), mirror symmetric, no two tubes crossing (at least 30 mm between axes that do not share a node).
- 19 nodes and 51 tubes, rigidity rank 51 = 3j - 6: **isostatic**, nothing redundant.
- Kept free of tubes: the engine (clearance boxes), the tank, the flat seat pan, the rear tyre **over its whole travel** (120 mm plus a 15 mm fender gap), the airbox under the tank, the intake path behind the cylinder head, a radiator zone in front of the engine and an exhaust corridor down the front and under the sump.
- A centre node T under the seat carries an X-brace that stops the rear subframe from racking. It sits ahead of the tyre's path; an earlier position over the tyre would have been hit at full bump.
- The bar set comes from `topology_scrambler.py`: start from every allowed bar, remove the least useful ones until the frame is isostatic, then improve by swaps. The score is tube mass after sizing plus penalties for failing tubes, crossings and flexibility. Four runs from different random starts gave the same answer.
- The engine hangs from the same four ears as in the first frame (M12 bolts through 49 mm spacers). The tank sits on the two top rails on 6.5 mm rubber pads.

## 3. Results

| Check | Result | Requirement |
|---|---|---|
| Safety factor, yield (worst tube, worst case) | 2.20 | >= 2 |
| Safety factor, buckling | 3.09 | >= 2 |
| Failing tubes | 0 | 0 |
| Largest node movement, 3 g bump | 4.6 mm | small |
| Gap to engine (clearance boxes) | 22 mm | >= 10 mm |
| Gap to rear tyre at full bump (before a fender) | 19 mm | >= 15 mm |
| Gap to tank (tubes that do not carry it) | 6 mm | > 0 |
| Rail to tank (rubber pad) | 6.5 mm | pad |
| Gap to seat pan | 6 mm | > 0 |
| Gap to airbox zone | 13 mm | >= 10 mm |
| Gap to intake path | 62 mm | >= 10 mm |
| Gap to radiator zone | 34 mm | >= 10 mm |
| Gap to exhaust corridor | 53 mm | >= 10 mm |
| Nearest tubes that do not share a node | 13 mm apart | > 0 |
| Tube mass | 12.7 kg |  |
| Cut-ready STEP re-imported | 51 tubes and 17 plates/spacers valid, largest tube overlap 293 mm3 (sliver at a node) | valid |

## 4. Load cases

Pin-jointed 3D truss (stiffness method). Sprung mass 281 kg: rider 90 (25 on the pegs), pillion 75 (25 on the pivot area for the pillion pegs), fuel 11.1 kg and tank 4.5 kg, engine with oil, coolant and extras 37.7 kg, a 20 kg allowance for the clutch and gearbox or CVT, misc 30 kg (bars, lights, battery, fender), plus the tubes. Front wheel load enters the head bearings through the fork, rear wheel load enters the two shock tops and the pivot from the swingarm moment balance.

| Case | Front wheel N | Rear wheel N | Both shocks together N | Largest node movement mm |
|---|---|---|---|---|
| Static 1 g | 1,108 | 1,649 | 1,748 | 1.5 |
| Bump 3 g | 3,324 | 4,947 | 5,244 | 4.6 |
| Braking 1 g | 2,267 | 490 | 519 | 3.5 |

The engine's shake (about 1.1 tonnes-force at 15,000 rpm, mostly at twice engine speed), cornering, crash and fatigue are **not** analysed. Use rubber-bushed engine mounts or keep the first runs at low rpm, and have the frame load-tested.

## 5. Nodes (mm)

| Node | x | y | z | Role |
|---|---|---|---|---|
| HT | 598.5 | 0.0 | 435.8 | head tube top |
| HB | 659.8 | 0.0 | 310.0 | head tube bottom |
| T | -280.0 | 0.0 | 409.0 | tail brace centre |
| SL | 50.0 | 100.0 | 409.0 | tank rear / seat front |
| QL | -190.0 | 135.0 | 409.0 | mid seat |
| CL | -480.0 | 140.0 | 409.0 | tail |
| SHL | -455.3 | 190.0 | 348.9 | shock top |
| DL | 0.0 | 160.0 | 0.0 | swingarm pivot |
| EL | 383.0 | 152.0 | 143.0 | engine front mount |
| FL | 175.0 | 152.0 | 58.0 | engine rear mount |
| PL | 250.0 | 235.0 | 0.0 | footpeg |
| SR | 50.0 | -100.0 | 409.0 | tank rear / seat front |
| QR | -190.0 | -135.0 | 409.0 | mid seat |
| CR | -480.0 | -140.0 | 409.0 | tail |
| SHR | -455.3 | -190.0 | 348.9 | shock top |
| DR | 0.0 | -160.0 | 0.0 | swingarm pivot |
| ER | 383.0 | -152.0 | 143.0 | engine front mount |
| FR | 175.0 | -152.0 | 58.0 | engine rear mount |
| PR | 250.0 | -235.0 | 0.0 | footpeg |

## 6. Tubes and forces

Sizes: **S** = 19 x 1.6 mm, **M** = 28 x 2 mm (pivot tube), **H** = 50 x 3 mm head tube. ERW mild steel, yield 250 MPa. Forces in N, tension positive.

| Tube | Size | Length mm | Static | Bump 3 g | Brake 1 g | SF yield | SF buckle |
|---|---|---|---|---|---|---|---|
| CL-QL | S | 290 | 309 | 927 | 116 | 23.6 | tension |
| CL-SHL | S | 82 | -257 | -771 | -257 | 28.4 | >100 |
| CL-T | S | 244 | -283 | -848 | -277 | 25.8 | >100 |
| CR-QR | S | 290 | 309 | 927 | 116 | 23.6 | tension |
| CR-SHR | S | 82 | -257 | -771 | -257 | 28.4 | >100 |
| CR-T | S | 244 | -283 | -848 | -277 | 25.8 | >100 |
| DL-DR | M | 320 | -215 | -645 | 416 | 63.3 | >100 |
| DL-PL | S | 261 | 129 | 388 | -1,644 | 13.3 | 61.8 |
| DL-QL | S | 452 | -2,441 | -7,322 | 1,798 | 3.0 | 4.6 |
| DL-SHL | S | 574 | 744 | 2,232 | 50 | 9.8 | tension |
| DL-SL | S | 416 | 1,300 | 3,899 | 1,617 | 5.6 | tension |
| DL-T | S | 521 | 777 | 2,332 | -3,968 | 5.5 | 6.4 |
| DR-PR | S | 261 | 129 | 388 | -1,644 | 13.3 | 61.8 |
| DR-QR | S | 452 | -2,441 | -7,322 | 1,798 | 3.0 | 4.6 |
| DR-SHR | S | 574 | 744 | 2,232 | 50 | 9.8 | tension |
| DR-SR | S | 416 | 1,300 | 3,899 | 1,617 | 5.6 | tension |
| DR-T | S | 521 | 777 | 2,332 | -3,968 | 5.5 | 6.4 |
| EL-FL | S | 225 | -487 | -1,460 | 2,036 | 10.7 | 93.9 |
| EL-HB | S | 357 | 1,191 | 3,573 | -6,088 | 3.6 | 8.9 |
| EL-HT | S | 394 | -64 | -192 | 5,198 | 4.2 | >100 |
| EL-PL | S | 212 | 1,413 | 4,239 | -2,365 | 5.2 | 65.0 |
| EL-SL | S | 429 | 584 | 1,751 | -2,805 | 7.8 | 13.4 |
| ER-FR | S | 225 | -487 | -1,460 | 2,036 | 10.7 | 93.9 |
| ER-HB | S | 357 | 1,191 | 3,573 | -6,088 | 3.6 | 8.9 |
| ER-HT | S | 394 | -64 | -192 | 5,198 | 4.2 | >100 |
| ER-PR | S | 212 | 1,413 | 4,239 | -2,365 | 5.2 | 65.0 |
| ER-SR | S | 429 | 584 | 1,751 | -2,805 | 7.8 | 13.4 |
| FL-PL | S | 126 | -264 | -792 | 1,317 | 16.6 | >100 |
| FL-SL | S | 376 | 1,067 | 3,200 | -3,220 | 6.8 | 15.2 |
| FL-T | S | 594 | -1,257 | -3,770 | 5,133 | 4.3 | 5.2 |
| FR-PR | S | 126 | -264 | -792 | 1,317 | 16.6 | >100 |
| FR-SR | S | 376 | 1,067 | 3,200 | -3,220 | 6.8 | 15.2 |
| FR-T | S | 594 | -1,257 | -3,770 | 5,133 | 4.3 | 5.2 |
| HT-HB | H | 140 | -800 | -2,400 | -4,220 | 26.2 | >100 |
| HT-SL | S | 558 | -904 | -2,710 | 596 | 8.1 | 8.2 |
| HT-SR | S | 558 | -904 | -2,710 | 596 | 8.1 | 8.2 |
| PL-QL | S | 609 | 3,203 | 9,610 | -2,814 | 2.3 | 6.6 |
| PL-SL | S | 475 | -3,313 | -9,940 | 3,490 | 2.2 | 3.1 |
| PR-QR | S | 609 | 3,203 | 9,610 | -2,814 | 2.3 | 6.6 |
| PR-SR | S | 475 | -3,313 | -9,940 | 3,490 | 2.2 | 3.1 |
| QL-SHL | S | 278 | -1,390 | -4,172 | -455 | 5.2 | 21.5 |
| QL-SL | S | 242 | -2,052 | -6,155 | 274 | 3.5 | 19.1 |
| QL-T | S | 162 | 501 | 1,502 | -589 | 14.6 | >100 |
| QR-SHR | S | 278 | -1,390 | -4,172 | -455 | 5.2 | 21.5 |
| QR-SR | S | 242 | -2,052 | -6,155 | 274 | 3.5 | 19.1 |
| QR-T | S | 162 | 501 | 1,502 | -589 | 14.6 | >100 |
| SHL-T | S | 265 | 550 | 1,649 | 341 | 13.3 | tension |
| SHR-T | S | 265 | 550 | 1,649 | 341 | 13.3 | tension |
| SL-SR | S | 200 | -791 | -2,374 | 821 | 9.2 | 72.9 |
| SL-T | S | 345 | 416 | 1,247 | -1,544 | 14.2 | 37.7 |
| SR-T | S | 345 | 416 | 1,247 | -1,544 | 14.2 | 37.7 |

## 7. Making it

Everything a fabricator needs is in `make-pack/` (generated by `PACK_CONFIG=scrambler/pack_config.py python make_pack.py` from `engine-chassis/`): cut-ready STEP with coped tubes, a welded single-body STEP, one STEP and flat pattern per tube, `tube_table.csv` (long-side cut lengths), 1:1 notch templates, A3 drawings CH-002, plate flat patterns (`plates.dxf`), BOM, jig post table and a build checklist (`../make-pack/CHECKLIST.md` applies).

| BOM item | Qty | Size | Mass |
|---|---|---|---|
| Tube ERW mild steel 19x1.6 mm | 49 | 16988 mm cut lengths in total | 11.66 kg |
| Tube ERW mild steel 28x2 mm | 1 | 320 mm cut lengths in total | 0.41 kg |
| Tube ERW mild steel 50x3 mm | 1 | 140 mm cut lengths in total | 0.49 kg |
| Plate LUG (E) mild steel, laser cut from plates.dxf | 2 | 130 x 135 x 6 mm | 0.83 kg each (before holes) |
| Plate LUG (F) mild steel, laser cut from plates.dxf | 2 | 190 x 155 x 6 mm | 1.39 kg each (before holes) |
| Plate PIVOT (D) mild steel, laser cut from plates.dxf | 2 | 125 x 165 x 6 mm | 0.97 kg each (before holes) |
| Plate PEG (P) mild steel, laser cut from plates.dxf | 2 | 50 x 60 x 6 mm | 0.14 kg each (before holes) |
| Plate SHOCK (SH) mild steel, laser cut from plates.dxf | 2 | 50 x 70 x 6 mm | 0.16 kg each (before holes) |
| Plate TANKR (S) mild steel, laser cut from plates.dxf | 2 | 30 x 30 x 4 mm | 0.03 kg each (before holes) |
| Plate TANKF (HT) mild steel, laser cut from plates.dxf | 1 | 40 x 80 x 4 mm | 0.10 kg each (before holes) |
| Spacer tube 24/13 mm | 4 | 49.0 mm long (cut square) | 0.12 kg each |
| Bolt M12 x 90 (grade 8.8) with lock nut and 2 washers | 4 | engine mounts E and F, both sides |  |
| Filler wire / rod for mild steel (ER70S-6 or equivalent) | 1 | about 0.5 kg |  |
| Powder coat or paint | 1 | after weld inspection |  |

Rough fabrication cost at a local tube-frame shop with a jig (my estimate, not a quote): **Rs 25,000 to 70,000**. It has 51 tubes against 39 for the first frame, so it takes more cutting and welding time.

## 8. Limits and open items

- The tank is my envelope with GT 650 looks; no official GT 650 tank dimensions are published. Build the tank to `TANK_SPEC.md` so it fits by construction.
- Not designed: swingarm (pivot at D, shock lower lugs at x -575, z 20, shock plane about 214 mm from the centreline), seat pan and fender, exhaust (corridor kept free), radiator (zone kept free), pillion pegs, footpeg, brake and gear-lever brackets, lights.
- The footpegs hang from two long struts to the seat rails (P-S and P-Q). They sit behind the rider's calves; check the leg room with a mock-up.
- Static pin-jointed analysis only: no weld, fatigue, lateral, crash or engine-shake analysis. **Not a certified frame**: weld inspection and a load test are needed before riding.
- A one-off home-built motorcycle is hard to register for road use in India; plan for private-land testing first.

## 9. Files

| File | What it is |
|---|---|
| `preview.html` | 3D viewer (frame, engine, tank, seat, wheels, shocks, rider triangle) |
| `geometry.py` | every dimension of the bike around the frame |
| `tank_envelope.py, tank_envelope.step, tank_outline.dxf, tank_spec.json` | the 15 L tank envelope and its mounts |
| `frame_scrambler.py` | solver set-up, clearance checks, results |
| `topology_scrambler.py, members.json` | search for the bar set, and the chosen set |
| `pack_config.py, make-pack/` | fabrication pack |
| `results.json, preview_data.json, cutlist.csv` | solver output |
| `gen_spec.py` | writes this file and TANK_SPEC.md |
