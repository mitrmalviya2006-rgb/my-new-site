"""
Scrambler geometry: every number that defines the bike around the frame, in one place.
Vehicle frame: x forward, y left, z up, origin = swingarm pivot centre, mm.
Nodes are built in nodes(); frame_scrambler.py hands them to the solver in ../frame.py.
"""
import math

import numpy as np

# ---------------------------------------------------------------- wheels and tyres
def tyre_radius(width, aspect, rim_in):
    return (rim_in * 25.4 + 2 * width * aspect / 100.0) / 2.0


R_F = tyre_radius(100, 90, 19)          # 100/90-19 front, about 331 mm
R_R = tyre_radius(150, 70, 17)          # 150/70-17 rear, about 321 mm
PIVOT_H = 345.0                         # pivot height above ground
GROUND_Z = -PIVOT_H
WHEELBASE = 1450.0
SWINGARM_L = 580.0
REAR_AXLE = np.array([-SWINGARM_L, 0.0, GROUND_Z + R_R])
FRONT_AXLE = np.array([REAR_AXLE[0] + WHEELBASE, 0.0, GROUND_Z + R_F])
FRONT_CONTACT = np.array([FRONT_AXLE[0], 0.0, GROUND_Z])
RAKE_DEG, FORK_OFFSET, HEAD_TUBE_LEN, HB_Z = 26.0, 47.0, 140.0, 310.0
RAKE = math.radians(RAKE_DEG)
STEER_AXIS = np.array([-math.sin(RAKE), 0.0, math.cos(RAKE)])           # up and back
_P = np.array([math.cos(RAKE), 0.0, math.sin(RAKE)])                    # perpendicular to the axis, forward-up
AXIS_FOOT = FRONT_AXLE - FORK_OFFSET * _P                               # point of the steering axis nearest the axle
TRAIL = (R_F * math.sin(RAKE) - FORK_OFFSET) / math.cos(RAKE)
_sb = (HB_Z - AXIS_FOOT[2]) / STEER_AXIS[2]
HB = AXIS_FOOT + _sb * STEER_AXIS
HT = AXIS_FOOT + (_sb + HEAD_TUBE_LEN) * STEER_AXIS

# ---------------------------------------------------------------- seat, tank, rider
SEAT_RAIL_Z = 409.0                     # centreline of the seat rails; seat top about 808 mm above ground
PAN_Z = SEAT_RAIL_Z + 16.0               # underside of the seat pan and of the tank pads: clears the biggest tube (28 mm, radius 14) at the nodes by 2 mm
SEAT_TOP_ABOVE_RAIL = 16.0 + 3.0 + 35.0         # pan clearance, pan, foam
SEAT_HEIGHT = SEAT_RAIL_Z + SEAT_TOP_ABOVE_RAIL - GROUND_Z
TANK_CAPACITY_L = 15.0
TANK_FRONT_X = HT[0] - 70.0
TANK_LEN = 480.0
HIP = (-90.0, 0.0, 560.0)
PEG = (250.0, 0.0, 0.0)
GRIP = (520.0, 0.0, 730.0)

REAR_TRAVEL = 120.0                     # rear wheel travel at the axle (Scrambler 900: 120 mm)
TYRE_HALF_W = 85.0                      # half the 150 mm tyre plus 10 mm for sidewall bulge and chain-side clearance
FENDER_GAP = 15.0                       # room for a fender between tyre and frame at full bump

# ---------------------------------------------------------------- twin shocks
SHOCK_LEN = 350.0                       # eye to eye at ride height
SHOCK_LEAN = math.radians(20.0)         # leaning forward at the top
SHOCK_Y = 190.0
SHOCK_LOWER = np.array([-575.0, SHOCK_Y, 20.0])
SHOCK_UPPER = SHOCK_LOWER + SHOCK_LEN * np.array([math.sin(SHOCK_LEAN), 0.0, math.cos(SHOCK_LEAN)])

# ---------------------------------------------------------------- keep-out zones (no tubes inside)
ZONES = {
    "airbox": {"x": (100.0, 440.0), "y": (-85.0, 85.0), "z": (275.0, 390.0)},
    "radiator": {"x": (462.0, 508.0), "y": (-125.0, 125.0), "z": (-50.0, 140.0)},
    "exhaust_corridor": {"x": (400.0, 462.0), "y": (-40.0, 40.0), "z": (-175.0, 190.0)},
    "intake_boot": {"x": (95.0, 170.0), "y": (-45.0, 45.0), "z": (150.0, 300.0)},        # throttle body up and back into the airbox
}


def nodes(e_xz, f_xz, mount_y):
    """Node positions. e_xz / f_xz: engine front and rear mount (x, z) in the vehicle frame (from the engine interface)."""
    N = {"HT": HT.copy(), "HB": HB.copy(), "T": np.array([-280.0, 0.0, SEAT_RAIL_Z])}      # T: centre of the tail X-brace (stops the rear subframe racking)
    for s, sfx in ((1, "L"), (-1, "R")):
        N["S" + sfx] = np.array([50.0, s * 100.0, SEAT_RAIL_Z])       # tank rear mount / seat front
        N["Q" + sfx] = np.array([-190.0, s * 135.0, SEAT_RAIL_Z])           # mid seat (rider load)
        N["C" + sfx] = np.array([-480.0, s * 140.0, SEAT_RAIL_Z])           # tail (pillion load)
        N["SH" + sfx] = np.array([SHOCK_UPPER[0], s * SHOCK_Y, SHOCK_UPPER[2]])
        N["D" + sfx] = np.array([0.0, s * 160.0, 0.0])                      # swingarm pivot
        N["E" + sfx] = np.array([e_xz[0], s * mount_y, e_xz[1]])            # engine front-upper mount
        N["F" + sfx] = np.array([f_xz[0], s * mount_y, f_xz[1]])            # engine rear-upper mount
        N["P" + sfx] = np.array([250.0, s * 235.0, 0.0])                    # footpeg
    return N


if __name__ == "__main__":
    print("R_F %.1f R_R %.1f  rear axle %s  front axle %s" % (R_F, R_R, REAR_AXLE.round(1), FRONT_AXLE.round(1)))
    print("trail %.1f mm  HT %s  HB %s  seat height %.0f mm" % (TRAIL, HT.round(1), HB.round(1), SEAT_HEIGHT))
    print("shock upper %s lower %s" % (SHOCK_UPPER.round(1), SHOCK_LOWER.round(1)))
