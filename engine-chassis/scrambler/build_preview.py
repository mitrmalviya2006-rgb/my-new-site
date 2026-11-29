#!/usr/bin/env python3
"""Inject preview_data.json, the tank mesh, the seat and the engine's outer-shell meshes into preview.template.html -> preview.html"""
import json
import math
import os

import cadquery as cq

d = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(d, "preview_data.json")))
tank = cq.importers.importStep(os.path.join(d, "tank_envelope.step")).val()
verts, tris = tank.tessellate(1.0, 0.2)
data["tank_mesh"] = {"v": [round(c, 1) for p in verts for c in (p.x, p.y, p.z)], "i": [int(i) for t in tris for i in t]}
import geometry as G
data["seat"] = {"x": [-520.0, 48.0], "y": [-150.0, 150.0], "z": [G.PAN_Z, G.SEAT_RAIL_Z + G.SEAT_TOP_ABOVE_RAIL]}
SHELL = ["upper_case", "bedplate", "oil_pan", "barrel", "head", "cam_cover", "cover_chain", "cover_gear", "pump_cover", "oil_filter", "throttle_body", "spark_coil", "output_flange"]
mesh_path = os.path.join(d, "..", "..", "engine-design", "mesh.json")
meshes = json.load(open(mesh_path))["meshes"]
data["engine_meshes"] = [{k: m[k] for k in ("part", "name", "lo", "span", "v", "i", "it")} for m in meshes if m["part"] in SHELL]
tpl = open(os.path.join(d, "preview.template.html")).read()
open(os.path.join(d, "preview.html"), "w").write(tpl.replace("__DATA__", json.dumps(data, separators=(",", ":"))))
print("preview.html written, %.2f MB" % (os.path.getsize(os.path.join(d, "preview.html")) / 1e6))
