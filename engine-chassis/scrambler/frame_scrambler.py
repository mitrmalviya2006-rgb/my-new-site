#!/usr/bin/env python3
"""
Scrambler trellis frame: puts the scrambler geometry on the solver in ../frame.py (same truss solver, same tubes, same engine).

apply()      overrides the solver's globals (axles, steering axis, twin-shock nodes, zones) and returns nodes
allowed()    all bars that clear the engine, tank, zones and tyre
run()        sizes the 'members.json' set, runs every check, writes results.json, preview_data.json, cutlist.csv
Usage:  python frame_scrambler.py          (after tank_envelope.py and topology_scrambler.py)
"""
import csv
import itertools
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import frame as fr
import geometry as G

TANK = json.load(open(os.path.join(HERE, "tank_spec.json")))
TILT = math.radians(TANK["tilt_deg"])
TANK_ORIGIN = np.array(TANK["origin_vehicle"])
TANK_BOX = {"x": (0.0, TANK["length_along_bottom_mm"]), "y": (-145.0, 145.0), "z": (0.0, TANK["height_mm"])}
ZONES = dict(G.ZONES)
ZONES["seat"] = {"x": (-540.0, 48.0), "y": (-170.0, 170.0), "z": (G.PAN_Z, G.PAN_Z + 50.0)}
PEG_P = {"x": 250.0}


def to_tank(p):
    """vehicle point -> tank frame (u forward along the bottom plane, w left, v up)"""
    d = np.asarray(p) - TANK_ORIGIN
    c, s = math.cos(TILT), math.sin(TILT)
    return np.array([d[0] * c + d[2] * s, d[1], -d[0] * s + d[2] * c])


def seg_tank_dist(p, q):
    return fr.seg_box_dist(to_tank(p), to_tank(q), TANK_BOX)


def axle_path(n=7):
    """axle (x, z) from ride height to full bump: the swingarm turns about the pivot at the origin"""
    x0, z0 = G.REAR_AXLE[0], G.REAR_AXLE[2]
    L = math.hypot(x0, z0)
    return [(-math.sqrt(L * L - (z0 + G.REAR_TRAVEL * k / (n - 1)) ** 2), z0 + G.REAR_TRAVEL * k / (n - 1)) for k in range(n)]


AXLE_PATH = axle_path()


def seg_tyre_dist(p, q, n=240):
    """smallest distance from a bar axis to the rear tyre anywhere along its travel (tyre = cylinder R_R x +-TYRE_HALF_W)"""
    t = np.linspace(0.0, 1.0, n)[:, None]
    P = p[None, :] + (q - p)[None, :] * t
    axial = np.maximum(np.abs(P[:, 1]) - G.TYRE_HALF_W, 0.0)
    best = 1e9
    for ax, az in AXLE_PATH:
        radial = np.maximum(np.hypot(P[:, 0] - ax, P[:, 2] - az) - G.R_R, 0.0)
        best = min(best, float(np.sqrt(radial ** 2 + axial ** 2).min()))
    return best


def seg_zone_dist(p, q, name):
    return fr.seg_box_dist(p, q, ZONES[name])


def apply():
    """Override the solver's globals; the first frame is unaffected (separate process)."""
    fr.OUT = HERE
    fr.WHEEL_R = G.R_F
    fr.FRONT_AXLE, fr.REAR_AXLE, fr.FRONT_CONTACT = G.FRONT_AXLE.copy(), G.REAR_AXLE.copy(), G.FRONT_CONTACT.copy()
    fr.SHOCK_LOWER = G.SHOCK_LOWER.copy()
    fr.SHOCK_NODES = ["SHL", "SHR"]
    fr.RAKE, fr.STEER_AXIS = G.RAKE, G.STEER_AXIS.copy()
    fr.HIP, fr.PEG, fr.GRIP = G.HIP, G.PEG, G.GRIP
    fr.CENTRE = ("HT", "HB")
    return G.nodes(fr.E_XZ, fr.F_XZ, fr.MOUNT_Y)


def masses(pos, members, sizes):
    """Point masses (kg) on nodes: tube half-masses plus rider, pillion, tank, engine, misc."""
    m = {n: 0.0 for n in pos}
    for (a, b) in members:
        od, w = fr.TUBES[sizes[(a, b)]]
        area = math.pi / 4 * (od ** 2 - (od - 2 * w) ** 2)
        mm = fr.RHO * area * np.linalg.norm(pos[a] - pos[b])
        m[a] += mm / 2
        m[b] += mm / 2
    fuel = G.TANK_CAPACITY_L * 0.74
    pts = {
        "EL": fr.M_E, "ER": fr.M_E, "FL": fr.M_F, "FR": fr.M_F,               # engine, extras, drivetrain allowance
        "PL": 12.5, "PR": 12.5,                                               # rider legs on the pegs
        "QL": 20 + 11 + 5, "QR": 20 + 11 + 5,                                 # rider (40 on the seat), pillion, misc
        "SL": 12.5 + 4.5, "SR": 12.5 + 4.5,                                   # rider front, tank rear mounts
        "CL": 14 + 5, "CR": 14 + 5,                                           # pillion, tail light, fender, misc
        "DL": 12.5, "DR": 12.5,                                               # pillion legs (pegs not designed)
        "HT": 10 + (4.5 + fuel) - 2 * 4.5,                                    # bars, lights, instruments + tank front mount
    }
    for k, v in pts.items():
        m[k] += v
    return m


def allowed(pos, lmin=80.0, lmax=760.0, node_clear=20.0, cross=20.0):
    """All node pairs usable as bars, with the reason a pair is rejected."""
    names = list(pos)
    r_clear = fr.TUBES["M"][0] / 2 + fr.CLEAR + 0.5
    out = {}
    why = {}
    for a, b in itertools.combinations(names, 2):
        p, q = pos[a], pos[b]
        L = float(np.linalg.norm(p - q))
        reason = None
        if not (lmin <= L <= lmax):
            reason = "length"
        elif fr.seg_engine_dist(p, q) < r_clear:
            reason = "engine"
        elif min(seg_zone_dist(p, q, z) for z in ("airbox", "radiator", "exhaust_corridor", "intake_boot")) < 19.5:
            reason = "zone"
        elif seg_tyre_dist(p, q) < G.FENDER_GAP + 9.5 or seg_zone_dist(p, q, "seat") < 14.0:
            reason = "wheel or seat"
        elif seg_tank_dist(p, q) < (14.0 if (base(a) in ("S", "HT") or base(b) in ("S", "HT")) else 19.5):
            reason = "tank"            # the rails and the S nodes carry the tank on 3 mm pads (12.5 mm from the tank box); nothing else may come closer than 19.5
        elif any(fr_pt_seg(pos[c], p, q) < node_clear for c in names if c not in (a, b)):
            reason = "node"
        if reason:
            why[(a, b)] = reason
        else:
            out[frozenset((a, b))] = (a, b)
    return out, why


def base(n):
    return n[:-1] if n.endswith(("L", "R")) and n not in ("HT", "HB") else n


def fr_pt_seg(p, a, b):
    d = b - a
    t = max(0.0, min(1.0, float((p - a) @ d) / float(d @ d)))
    return float(np.linalg.norm(p - (a + d * t)))


def mirror(n):
    return n[:-1] + ("R" if n.endswith("L") else "L") if n.endswith(("L", "R")) else n


def crossings(pos, mem, thr=30.0):            # 30 mm between axes: a 28 mm and a 19 mm tube still have 6 mm of air
    n = 0
    bad = []
    for (a, b), (c, d) in itertools.combinations(mem, 2):
        if len({a, b, c, d}) < 4:
            continue
        if fr.seg_seg_dist(pos[a], pos[b], pos[c], pos[d]) < thr:
            n += 1
            bad.append(((a, b), (c, d)))
    return n, bad


def load_members():
    """the chosen bar set; the head tube must read ('HT', 'HB') so the solver gives it the 50 x 3 size"""
    mem = [tuple(m) for m in json.load(open(os.path.join(HERE, "members.json")))]
    return [("HT", "HB") if set(m) == {"HT", "HB"} else m for m in mem]


def run():
    pos = apply()
    names = list(pos)
    members = load_members()
    need = 3 * len(names) - 6
    rank = fr.rigidity_rank(names, pos, members)
    sizes, loads, info, sol = fr.size_members(names, pos, members, lambda sz: masses(pos, members, sz))
    rows = fr.member_table(names, pos, members, sizes, sol, loads)
    cuts = fr.cut_list(pos, rows)
    mass_tube = sum(r["length"] * math.pi / 4 * (r["od"] ** 2 - (r["od"] - 2 * r["wall"]) ** 2) * fr.RHO for r in rows)
    fails = [r["id"] for r in rows if r["sf_yield"] < fr.SF_MIN or r["sf_buckle"] < fr.SF_MIN]
    eng = {r["id"]: fr.seg_engine_dist(pos[r["a"]], pos[r["b"]]) - r["od"] / 2 for r in rows}
    zone_gap = {z: min(seg_zone_dist(pos[r["a"]], pos[r["b"]], z) - r["od"] / 2 for r in rows) for z in ZONES}
    rails = [r for r in rows if {r["a"][:-1] if r["a"].endswith(("L", "R")) else r["a"], r["b"][:-1] if r["b"].endswith(("L", "R")) else r["b"]} == {"HT", "S"}]
    tyre_gap = min(seg_tyre_dist(pos[r["a"]], pos[r["b"]]) - r["od"] / 2 for r in rows)
    tank_gap = min(seg_tank_dist(pos[r["a"]], pos[r["b"]]) - r["od"] / 2 for r in rows if r not in rails)
    rail_gap = min(seg_tank_dist(pos[r["a"]], pos[r["b"]]) - r["od"] / 2 for r in rails)
    ncross, cross_pairs = crossings(pos, [(r["a"], r["b"]) for r in rows])
    mgap = sorted((round(fr.seg_seg_dist(pos[r1["a"]], pos[r1["b"]], pos[r2["a"]], pos[r2["b"]]) - (r1["od"] + r2["od"]) / 2, 1), r1["id"], r2["id"])
                  for r1, r2 in itertools.combinations(rows, 2) if not ({r1["a"], r1["b"]} & {r2["a"], r2["b"]}))
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    zs = [p[2] for p in pos.values()]
    summary = {
        "nodes": len(names), "members": len(members), "rigidity_rank": rank, "isostatic_count": need, "redundant_members": len(members) - rank,
        "tube_length_mm": {k: round(sum(r["length"] for r in rows if r["size"] == k)) for k in fr.TUBES},
        "tube_mass_kg": round(mass_tube, 2), "min_stiffness_eig": sol["min_eig"],
        "min_sf_yield": round(min(r["sf_yield"] for r in rows), 2), "min_sf_buckle": round(min(r["sf_buckle"] for r in rows), 2),
        "failing_members": fails,
        "min_gap_to_engine_mm": round(min(eng.values()), 1), "closest_to_engine": sorted([(k, round(v, 1)) for k, v in eng.items()], key=lambda kv: kv[1])[:5],
        "zone_gap_mm": {k: round(v, 1) for k, v in zone_gap.items()},
        "tyre_gap_full_bump_mm": round(tyre_gap, 1), "rear_travel_mm": G.REAR_TRAVEL,
        "tank_gap_non_rail_mm": round(tank_gap, 1), "tank_rail_pad_gap_mm": round(rail_gap, 1),
        "crossings": ncross, "min_tube_to_tube_gap_mm": mgap[0][0] if mgap else None, "closest_tube_pairs": [list(x) for x in mgap[:3]],
        "cases": info, "extent_mm": {"x": [min(xs), max(xs)], "y": [min(ys), max(ys)], "z": [min(zs), max(zs)]},
        "u_max_mm": {c: sol["cases"][c]["u_max"] for c in loads},
        "geometry": dict(wheelbase=G.WHEELBASE, rake_deg=G.RAKE_DEG, trail_mm=round(G.TRAIL, 1), seat_height_mm=round(G.SEAT_HEIGHT, 1), front_tyre="100/90-19", rear_tyre="150/70-17",
                         ground_clearance_mm=round(-(fr.ENGINE["z"][0]) - (-G.GROUND_Z) * -1 + G.GROUND_Z * -1 - 0, 1)),
        "tank": {k: TANK[k] for k in ("capacity_l", "height_mm", "length_along_bottom_mm", "width_mm", "tilt_deg")},
        "engine": {"origin_mm": [float(x) for x in fr.ENGINE_ORIGIN], "wet_kg": fr.ENGINE_IF["mass_wet_kg"], "kg_on_each_E": round(fr.M_E, 2), "kg_on_each_F": round(fr.M_F, 2),
                   "mount_y_mm": fr.MOUNT_Y, "cg_vehicle_mm": [round(float(x), 1) for x in fr.ENGINE_CG]},
    }
    summary["geometry"]["ground_clearance_mm"] = round(fr.ENGINE["z"][0] - G.GROUND_Z, 1)
    json.dump({"summary": summary}, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    with open(os.path.join(HERE, "cutlist.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "tube_ODxwall_mm", "centreline_length_mm", "cut_length_mm(axis pierce to pierce)", "end_a_angle_deg", "end_a_coped_onto", "end_b_angle_deg", "end_b_coped_onto"])
        for c in cuts:
            w.writerow([c["id"], c["size"], "%.1f" % c["centre_len"], "%.1f" % c["cut_len"], "%.1f" % c["end_a_angle"] if c["end_a_angle"] != "" else "", c["end_a_onto"],
                        "%.1f" % c["end_b_angle"] if c["end_b_angle"] != "" else "", c["end_b_onto"]])
    pdata = {
        "nodes": {n: [float(x) for x in p] for n, p in pos.items()},
        "members": [{"id": r["id"], "a": r["a"], "b": r["b"], "size": r["size"], "od": r["od"], "wall": r["wall"], "len": round(r["length"], 1),
                     "forces": {k: round(v, 1) for k, v in r["forces"].items()},
                     "sf_yield": None if math.isinf(r["sf_yield"]) else round(r["sf_yield"], 2),
                     "sf_buckle": None if math.isinf(r["sf_buckle"]) else round(r["sf_buckle"], 2)} for r in rows],
        "engine": {"origin": [float(x) for x in fr.ENGINE_ORIGIN], "envelope": {k: [float(v[0]), float(v[1])] for k, v in fr.ENGINE.items()},
                   "boxes": {n: {k: [float(v[0]), float(v[1])] for k, v in b.items()} for n, b in fr.ENGINE_BOXES.items()},
                   "mounts": {"E": [float(fr.E_XZ[0]), float(fr.E_XZ[1])], "F": [float(fr.F_XZ[0]), float(fr.F_XZ[1])], "ear_outer_y": fr.EAR_OUTER_Y, "mount_y": fr.MOUNT_Y},
                   "airbox": {k: list(v) for k, v in ZONES["airbox"].items()}},
        "zones": {k: {a: list(v) for a, v in z.items()} for k, z in ZONES.items()},
        "front_axle": G.FRONT_AXLE.tolist(), "rear_axle": G.REAR_AXLE.tolist(), "wheel_r": G.R_F, "wheel_r_front": G.R_F, "wheel_r_rear": G.R_R,
        "hip": G.HIP, "peg": G.PEG, "grip": G.GRIP, "shock_lower": G.SHOCK_LOWER.tolist(), "shock_upper": G.SHOCK_UPPER.tolist(),
        "ground_z": G.GROUND_Z, "tank": TANK, "summary": summary,
    }
    json.dump(pdata, open(os.path.join(HERE, "preview_data.json"), "w"))
    print(json.dumps({k: summary[k] for k in ("nodes", "members", "rigidity_rank", "isostatic_count", "tube_mass_kg", "min_sf_yield", "min_sf_buckle", "failing_members",
                                              "min_gap_to_engine_mm", "zone_gap_mm", "tyre_gap_full_bump_mm", "tank_gap_non_rail_mm", "tank_rail_pad_gap_mm", "crossings", "min_tube_to_tube_gap_mm", "u_max_mm", "min_stiffness_eig")}, indent=1, default=float))
    return rows, pos


if __name__ == "__main__":
    run()
