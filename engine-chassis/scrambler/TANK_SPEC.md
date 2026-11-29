# Fuel tank specification (GT 650 style, 15 L)

For the tank maker. The frame was designed around this envelope, so a tank built to it fits by construction. The real Continental GT 650 tank (12.5 L) has no published drawings; this one keeps its look (long slab sides, knee indents, centre cap) and holds more.

| Item | Value |
|---|---|
| Usable capacity | 15.0 L (shell volume 15.8 L; 95% usable after wall, baffle and pump) |
| Length x width x height | 481 x 290 x 207 mm (length along the bottom, width at the shoulders, height above the bottom) |
| Side walls | lean in by 19 deg towards the top; knee indents 28 mm deep from u 170 to 340 mm, 15 to 105 mm above the bottom |
| Plan shape (u forward from the rear end : half width) | 0 : 105, 70 : 112, 160 : 118, 260 : 135, 400 : 145, 460 : 128, 481 : 85 |
| Bottom | flat plane, tilted 2.8 deg (nose up) to sit on the two top rails; 6.5 mm rubber pads between tank and rails |
| Position in the bike | rear end at x = 48 (over node S), nose at x = 528 (70 mm behind the head tube for steering lock); bottom at z = 425 (rear) to 448 (front) |
| Shell area and mass | about 0.41 m2; about 3.9 kg in 1.2 mm mild steel or 2.2 kg in 2 mm 5052 aluminium (my estimate) |

## Mounts and openings

Tank frame: u forward along the bottom from the rear end, w to the left, v up from the bottom. Vehicle frame as in SPEC.md.

| Item | Tank frame (u, w, v) | Vehicle frame (x, y, z) | Note |
|---|---|---|---|
| front mount | 430, 0, 0 | 478, 0, 446 | M8 stud with rubber grommet, on a cross plate between the two rails |
| rear mount left | 15, 98, 0 | 63, 98, 426 | M8 on a tab on the left rail just ahead of node SL |
| rear mount right | 15, -98, 0 | 63, -98, 426 | M8 on a tab on the right rail just ahead of node SR |
| fuel pump flange | 250, 0, 0 | 298, 0, 437 | 75 mm flange on the underside between the rails (rails are about 110 mm apart there, 91 mm clear between the tubes) |
| filler cap | 330, 0, 207 | 368, 0, 648 | centre top, GT 650 style flip or screw cap |

- Front mount: one M8 stud on the tank bottom into a rubber grommet in the 4 mm cross plate between the rails (plate TANKF in the make-pack).
- Rear mounts: two M8 studs into rubber grommets in 30 x 30 x 4 mm tabs on the rails (plates TANKR).
- Fuel pump: 75 mm flange on the underside between the rails, for an in-tank EFI pump module; outlet and return lines go down towards the throttle body.
- Add a breather or vented cap, a drain or low-point, and an internal baffle across the tank. Pressure-test the tank before fitting.
- Keep 10 mm of air between the tank and everything except the pads (the frame is checked for this).

Files: `tank_envelope.step` (3D envelope in the bike position), `tank_outline.dxf` (side and plan outlines with the mounts, 1:1), `tank_spec.json` (all numbers).
