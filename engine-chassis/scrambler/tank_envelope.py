#!/usr/bin/env python3
"""
GT 650-style slab fuel tank envelope for the scrambler frame (no official GT 650 tank data is published).

The tank rests on the two top rails (HT-S) on 3 mm rubber pads, with one front mount between the rails
and two rear mounts on the S nodes. Height is tuned until the CAD volume gives TANK_CAPACITY_L of usable fuel.
Writes tank_envelope.step, tank_outline.dxf, tank_spec.json (read by frame_scrambler.py and the viewer).
"""
import json
import math
import os

import numpy as np
import cadquery as cq
import ezdxf

import geometry as G

HERE = os.path.dirname(os.path.abspath(__file__))
PAD = 6.5            # rubber pad: tank bottom = rail top + 6.5 mm (= pan clearance 16 mm above the rail centreline)
RAIL_R = 9.5
USABLE = 0.95            # share of the shell volume that is fuel (wall, baffles, pump module, air gap)

# bottom plane: through the rail tops, 3 mm pad above them
x_rear = G.TANK_FRONT_X - G.TANK_LEN
x_front = G.TANK_FRONT_X


def rail_z(x):
    """z of the rail centreline HT-S at x (S at x = 50)."""
    return G.SEAT_RAIL_Z + (x - 50.0) / (G.HT[0] - 50.0) * (G.HT[2] - G.SEAT_RAIL_Z)


z_rear = rail_z(x_rear) + RAIL_R + PAD
z_front = rail_z(x_front) + RAIL_R + PAD
TILT = math.atan2(z_front - z_rear, x_front - x_rear)
L = G.TANK_LEN / math.cos(TILT)            # length along the bottom plane

PLAN = [(0, 105), (70, 112), (160, 118), (260, 135), (400, 145), (460, 128), (L, 85)]    # (u, half width): waisted at the knees, wide at the shoulders
TAPER_DEG = 19.0                                                                   # sides lean in towards the top (GT 650 style)
KNEE = dict(u0=170.0, u1=340.0, v0=15.0, v1=105.0, depth=28.0)               # side scoops for the knees


def local_solid(H):
    prof = [(0, 0), (L, 0), (L, 70), (L - 12, 140 * H / 205), (L - 45, 180 * H / 205), (L - 100, 0.97 * H), (300, H), (120, H),
            (40, 0.93 * H), (0, 0.72 * H)]
    side = cq.Workplane("XZ").polyline(prof).close().extrude(160, both=True)
    plan_pts = [(u, w) for u, w in PLAN] + [(u, -w) for u, w in reversed(PLAN)]
    plan = cq.Workplane("XY").polyline(plan_pts).close().extrude(H + 40, taper=TAPER_DEG)
    body = side.intersect(plan)
    try:
        body = body.edges().fillet(20)
    except Exception:
        try:
            body = body.edges().fillet(10)
        except Exception:
            pass
    for sgn in (1, -1):
        w_out = 145.0
        scoop = cq.Workplane("XY").box(KNEE["u1"] - KNEE["u0"], KNEE["depth"] + 5, KNEE["v1"] - KNEE["v0"], centered=False).translate(
            (KNEE["u0"], (w_out - KNEE["depth"]) if sgn > 0 else -(w_out + 5), KNEE["v0"]))
        body = body.cut(scoop)
    return body


def usable_litres(H):
    return local_solid(H).val().Volume() * USABLE / 1e6


def tune():
    lo, hi = 120.0, 320.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if usable_litres(mid) < G.TANK_CAPACITY_L:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def to_vehicle(shape):
    s = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -math.degrees(TILT))
    return s.translate(cq.Vector(x_rear, 0, z_rear))


def local_to_vehicle(u, w, v):
    c, s = math.cos(TILT), math.sin(TILT)
    return (x_rear + u * c - v * s, w, z_rear + u * s + v * c)


if __name__ == "__main__":
    H = tune()
    body = local_solid(H)
    vol_l = body.val().Volume() / 1e6
    solid_v = to_vehicle(body.val())
    cq.exporters.export(cq.Workplane("XY").newObject([solid_v]), os.path.join(HERE, "tank_envelope.step"))
    bb = solid_v.BoundingBox()
    mounts = {
        "front_mount": dict(local=(430.0, 0.0, 0.0), vehicle=local_to_vehicle(430.0, 0.0, 0.0), note="M8 stud with rubber grommet, on a cross plate between the two rails"),
        "rear_mount_left": dict(local=(15.0, 97.5, 0.0), vehicle=local_to_vehicle(15.0, 97.5, 0.0), note="M8 on a tab on the left rail just ahead of node SL"),
        "rear_mount_right": dict(local=(15.0, -97.5, 0.0), vehicle=local_to_vehicle(15.0, -97.5, 0.0), note="M8 on a tab on the right rail just ahead of node SR"),
        "fuel_pump_flange": dict(local=(250.0, 0.0, 0.0), vehicle=local_to_vehicle(250.0, 0.0, 0.0), note="75 mm flange on the underside between the rails (rails are about 110 mm apart there, 91 mm clear between the tubes)"),
        "filler_cap": dict(local=(330.0, 0.0, H), vehicle=local_to_vehicle(330.0, 0.0, H), note="centre top, GT 650 style flip or screw cap"),
    }
    spec = dict(capacity_l=G.TANK_CAPACITY_L, shell_volume_l=vol_l, height_mm=H, length_along_bottom_mm=L, width_mm=290.0, taper_deg=TAPER_DEG, tilt_deg=math.degrees(TILT),
                x_range=[bb.xmin, bb.xmax], y_range=[bb.ymin, bb.ymax], z_range=[bb.zmin, bb.zmax], bottom_z_rear=z_rear, bottom_z_front=z_front,
                origin_vehicle=[x_rear, 0.0, z_rear], plan=PLAN, knee=KNEE, mounts=mounts)
    json.dump(spec, open(os.path.join(HERE, "tank_spec.json"), "w"), indent=1)
    # outlines for the tank maker (local frame, 1:1): side profile and plan
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    prof = [(0, 0), (L, 0), (L, 70), (L - 12, 140 * H / 205), (L - 45, 180 * H / 205), (L - 100, 0.97 * H), (300, H), (120, H), (40, 0.93 * H), (0, 0.72 * H)]
    msp.add_lwpolyline(prof, close=True)
    msp.add_text("SIDE (tank frame: u forward along the bottom plane, v up)", height=8, dxfattribs={"insert": (0, -25)})
    off = -(H + 120)
    plan_pts = [(u, off + w) for u, w in PLAN] + [(u, off - w) for u, w in reversed(PLAN)]
    msp.add_lwpolyline(plan_pts, close=True)
    msp.add_text("PLAN (u forward, width across)", height=8, dxfattribs={"insert": (0, off - 175)})
    for k, m in mounts.items():
        u, w, v = m["local"]
        msp.add_circle((u, v), 5)
        msp.add_text(k, height=6, dxfattribs={"insert": (u + 8, v + 8)})
        msp.add_circle((u, off + w), 5)
    doc.saveas(os.path.join(HERE, "tank_outline.dxf"))
    print("H %.1f mm  shell %.2f L  usable %.2f L  tilt %.2f deg  bbox x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f" % (
        H, vol_l, vol_l * USABLE, math.degrees(TILT), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
