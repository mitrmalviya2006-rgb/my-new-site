"""Make-pack settings for the scrambler trellis frame.   Run from engine-chassis/:  PACK_CONFIG=scrambler/pack_config.py python make_pack.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame_scrambler as S
import geometry as G

OUT_DIR = os.path.join(HERE, "make-pack")
TITLE = "Scrambler trellis frame, 349cc single, prototype"
DWG_NO = "CH-002"
WHEELBASE = G.WHEELBASE
RAKE_DEG = G.RAKE_DEG
CASES_TEXT = "static 1 g, bump 3 g and braking 1 g, all with rider, pillion and a full 15 L tank"
PLATE_NOTE = "; tank tabs 4 mm"
ROLES = {"HT": "head tube top", "HB": "head tube bottom", "S": "tank rear / seat front", "Q": "mid seat", "C": "tail", "SH": "shock top",
         "T": "tail brace centre", "D": "swingarm pivot", "E": "engine front mount", "F": "engine rear mount", "P": "footpeg"}
PLATE_KINDS = {"LUG": (70, 90, 6, 13), "PIVOT": (110, 150, 6, 0), "PEG": (50, 60, 6, 10), "SHOCK": (50, 70, 6, 12.5),
               "TANKF": (40, 80, 4, 8.5), "TANKR": (30, 30, 4, 8.5)}
OPEN_DETAILS = ("OPEN DETAILS (not designed): swingarm (pivot at D; shock lower lugs at x -575, z 20, in the shock plane about 214 mm from the centreline); "
                "the fuel tank itself (build it to tank_spec); seat pan and fender; exhaust (corridor kept free in front of and under the engine); radiator (zone kept free); "
                "pillion pegs, footpeg, brake and gear-lever brackets; lights.")
PLATE_NOTES = ("plate: cut as drawn, slide over the tubes, weld all round. Peg and shock plates sit outboard of their node (shock eye on an M12 stud). "
               "Tank tabs are flat on top of the rails, with M8 rubber-grommet mounts.")
DIAGONALS = [("HT", "DL"), ("HT", "DR"), ("HB", "DL"), ("HB", "DR"), ("EL", "ER"), ("FL", "FR"), ("CL", "CR"), ("QL", "QR"), ("SHL", "SHR"), ("SL", "DR"),
             ("SR", "DL"), ("EL", "FR"), ("ER", "FL"), ("PL", "PR"), ("CL", "SR"), ("CR", "SL"), ("HT", "CL"), ("HT", "CR"), ("HT", "T")]


def setup():
    pos = S.apply()
    members = S.load_members()
    return pos, members, (lambda sz: S.masses(pos, members, sz))


def rail_top(x):
    """top of the HT-S rail tube (19 mm) at x"""
    return G.SEAT_RAIL_Z + (x - 50.0) / (G.HT[0] - 50.0) * (G.HT[2] - G.SEAT_RAIL_Z) + 9.5


def plate_layout(pos):
    tank = json.load(open(os.path.join(HERE, "tank_spec.json")))
    out = []
    for sfx, s in (("L", 1), ("R", -1)):
        out += [("LUG", "E" + sfx, s, "in", None), ("LUG", "F" + sfx, s, "in", None), ("PIVOT", "D" + sfx, s, "in", None),
                ("PEG", "P" + sfx, s, "out", None), ("SHOCK", "SH" + sfx, s, "out", None)]
        m = tank["mounts"]["rear_mount_left" if sfx == "L" else "rear_mount_right"]["vehicle"]
        out.append(("TANKR", "S" + sfx, s, "flat", (m[0], m[1], rail_top(m[0]) + 2.0)))
    f = tank["mounts"]["front_mount"]["vehicle"]
    out.append(("TANKF", "HT", 0, "flat", (f[0], 0.0, rail_top(f[0]) + 2.0)))
    return out
