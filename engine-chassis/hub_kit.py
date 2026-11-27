#!/usr/bin/env python3
"""
Hub-and-tube kit: the frame split into 15 machined node hubs + 39 plain straight tubes (square cut) + plates.

Each hub is a solid core with one arm per member; each arm has a blind socket (tube OD + 0.2 mm, 25 mm deep) drilled
along the member axis. The tube is pushed into the socket and welded all round. Hubs are meant for JLCCNC-style
5-axis machining (or 3+2). Run after frame.py:  python hub_kit.py     Writes hub-kit/.
"""
import csv
import itertools
import json
import math
import os

import numpy as np
import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import frame as fr

OUT = os.path.join(fr.OUT, "hub-kit")
os.makedirs(os.path.join(OUT, "hubs"), exist_ok=True)
SOCKET_DEPTH = 25.0
FIT = 0.2            # bore = tube OD + FIT
WALL = 3.0           # steel left around each socket
WEB = 2.0            # minimum steel between two neighbouring sockets
RHO = fr.RHO

pos = fr.build_nodes()
names = list(pos)
members = fr.base_members()
sizes, loads, info, sol = fr.size_members(names, pos, members, lambda sz: fr.masses(pos, members, sz))
rows = fr.member_table(names, pos, members, sizes, sol, loads)
V = lambda p: cq.Vector(float(p[0]), float(p[1]), float(p[2]))

at = {}
for r in rows:
    at.setdefault(r["a"], []).append(r)
    at.setdefault(r["b"], []).append(r)


def arm_dir(r, node):
    other = r["b"] if r["a"] == node else r["a"]
    w = pos[other] - pos[node]
    return w / np.linalg.norm(w)


# socket-bottom distance d0 from the node centre for each (member, end): neighbouring sockets must keep WEB of steel between them
d0 = {}
for node, rs in at.items():
    for r in rs:
        need = 15.0
        for o in rs:
            if o is r:
                continue
            ang = math.acos(max(-1, min(1, float(arm_dir(r, node) @ arm_dir(o, node)))))
            s = math.sin(ang / 2)
            if s < 1e-6:
                continue
            need = max(need, ((r["od"] + o["od"]) / 2 + FIT + WEB) / (2 * s))
        d0[(r["id"], node)] = need


def hub_solid(node):
    rs = at[node]
    outer, bores = [], []
    for r in rs:
        w = arm_dir(r, node)
        base = d0[(r["id"], node)]
        ro = r["od"] / 2 + FIT / 2 + WALL
        outer.append(cq.Solid.makeCylinder(ro, base + SOCKET_DEPTH, V(pos[node]), V(w)))
        bores.append(cq.Solid.makeCylinder(r["od"] / 2 + FIT / 2, SOCKET_DEPTH + 1, V(pos[node] + w * base), V(w)))
    body = outer[0].fuse(*outer[1:]).clean()
    for b in bores:
        body = body.cut(b)
    return body


hubs, rows_out = {}, []
for node in names:
    h = hub_solid(node)
    hubs[node] = h
    bb = h.BoundingBox()
    rows_out.append(dict(node=node, sockets=len(at[node]), valid=h.isValid(), solids=len(h.Solids()), mass_kg=h.Volume() * RHO,
                         bbox="%.0f x %.0f x %.0f" % (bb.xlen, bb.ylen, bb.zlen), max_d0=max(d0[(r["id"], node)] for r in at[node])))
    cq.exporters.export(cq.Workplane("XY").newObject([h]), os.path.join(OUT, "hubs", "HUB_%s.step" % node))

# tubes: straight, square cut, from socket bottom to socket bottom
tube_rows = []
tube_solids = {}
for r in rows:
    pa, pb = pos[r["a"]], pos[r["b"]]
    L = float(np.linalg.norm(pb - pa))
    u = (pb - pa) / L
    da, db = d0[(r["id"], r["a"])], d0[(r["id"], r["b"])]
    Lc = L - da - db
    tube_rows.append((r["id"], "%gx%g" % (r["od"], r["wall"]), L, Lc, Lc - 2 * SOCKET_DEPTH))
    t = cq.Solid.makeCylinder(r["od"] / 2, Lc, V(pa + u * da), V(u)).cut(cq.Solid.makeCylinder(r["od"] / 2 - r["wall"], Lc, V(pa + u * da), V(u)))
    tube_solids[r["id"]] = t

# checks
bad_tubes = [t for t in tube_rows if t[3] < 40.0]
assy = cq.Assembly(name="hub_kit")
for n, h in hubs.items():
    assy.add(h, name="HUB_" + n, color=cq.Color(0.9, 0.55, 0.1, 1))
for k, t in tube_solids.items():
    assy.add(t, name="TUBE_" + k, color=cq.Color(0.55, 0.57, 0.62, 1))
assy.save(os.path.join(OUT, "hub_kit_assembly.step"))

# hub vs engine clearance boxes
mind = 1e9
for n, h in hubs.items():
    hb = h.BoundingBox()
    for b in fr.ENGINE_BOXES.values():
        bx = cq.Solid.makeBox(b["x"][1] - b["x"][0], b["y"][1] - b["y"][0], b["z"][1] - b["z"][0], cq.Vector(b["x"][0], b["y"][0], b["z"][0]))
        if hb.xmin > b["x"][1] + 30 or hb.xmax < b["x"][0] - 30 or hb.ymin > b["y"][1] + 30 or hb.ymax < b["y"][0] - 30 or hb.zmin > b["z"][1] + 30 or hb.zmax < b["z"][0] - 30:
            continue
        d = BRepExtrema_DistShapeShape(h.wrapped, bx.wrapped)
        d.Perform()
        mind = min(mind, d.Value())
# hub vs hub overlap
ov = 0.0
for (a, ha), (b, hb) in itertools.combinations(hubs.items(), 2):
    A, B = ha.BoundingBox(), hb.BoundingBox()
    if A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin or A.zmax < B.zmin or B.zmax < A.zmin:
        continue
    ov = max(ov, ha.intersect(hb).Volume())

hub_mass = sum(r["mass_kg"] for r in rows_out)
tube_mass = sum(math.pi / 4 * (r["od"] ** 2 - (r["od"] - 2 * r["wall"]) ** 2) * t[3] * RHO for r, t in zip(rows, tube_rows))
with open(os.path.join(OUT, "hub_table.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["hub", "sockets", "bounding_box_mm", "mass_kg (mild steel)", "valid", "largest_socket_bottom_from_node_mm"])
    for r in rows_out:
        w.writerow([r["node"], r["sockets"], r["bbox"], "%.2f" % r["mass_kg"], r["valid"], "%.0f" % r["max_d0"]])
with open(os.path.join(OUT, "hub_kit_tubes.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["tube", "size_mm", "node_to_node_mm", "CUT_LENGTH_mm (square cut)", "visible_between_hubs_mm"])
    for t in tube_rows:
        w.writerow([t[0], t[1], "%.1f" % t[2], "%.1f" % t[3], "%.1f" % t[4]])
res = dict(hubs=len(hubs), hub_mass_kg=round(hub_mass, 2), tube_mass_kg=round(tube_mass, 2), frame_mass_kg=round(hub_mass + tube_mass, 2),
           hubs_invalid=[r["node"] for r in rows_out if not (r["valid"] and r["solids"] == 1)], tubes_shorter_than_40mm=[t[0] for t in bad_tubes],
           min_hub_to_engine_box_mm=round(mind, 1), max_hub_overlap_mm3=round(ov, 2), heaviest=sorted([(r["node"], round(r["mass_kg"], 2)) for r in rows_out], key=lambda x: -x[1])[:4])
json.dump(res, open(os.path.join(OUT, "hub_kit_results.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
for r in rows_out:
    print("%-4s sockets %d  %s  %.2f kg  max d0 %.0f" % (r["node"], r["sockets"], r["bbox"], r["mass_kg"], r["max_d0"]))
