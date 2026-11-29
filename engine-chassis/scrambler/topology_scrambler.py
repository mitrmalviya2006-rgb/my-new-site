#!/usr/bin/env python3
"""
Annealing search for the 48-bar trellis set of the scrambler frame (isostatic, mirror symmetric, no crossings).
Cost = tube mass after S/M sizing + 40 per failing member + 30 per crossing + largest node movement (mm)
       - 0.1 per bar in the trellis template + penalties for ugly bars (pegs tied to the seat).
Usage: python topology_scrambler.py <seed> <seconds>      writes members_seed<seed>.json
"""
import itertools
import json
import math
import os
import random
import sys
import time

import numpy as np

import frame_scrambler as S

fr = S.fr
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
budget = float(sys.argv[2]) if len(sys.argv) > 2 else 90.0
pos = S.apply()
names = list(pos)
need = 3 * len(names) - 6
allowed, why = S.allowed(pos)
mirror = S.mirror

TEMPLATE = {frozenset(x) for x in [("HT", "SL"), ("HT", "SR"), ("SL", "QL"), ("SR", "QR"), ("QL", "CL"), ("QR", "CR"), ("EL", "SL"), ("ER", "SR"), ("FL", "SL"), ("FR", "SR"),
                                   ("HT", "EL"), ("HT", "ER"), ("HB", "EL"), ("HB", "ER"), ("EL", "FL"), ("ER", "FR"), ("FL", "DL"), ("FR", "DR"), ("DL", "QL"), ("DR", "QR"),
                                   ("SHL", "CL"), ("SHR", "CR"), ("SHL", "QL"), ("SHR", "QR"), ("SHL", "DL"), ("SHR", "DR"), ("DL", "PL"), ("DR", "PR"), ("EL", "PL"), ("ER", "PR"),
                                   ("FL", "PL"), ("FR", "PR"), ("CL", "CR")]}
UGLY = {frozenset(x) for x in [("PL", "SL"), ("PR", "SR"), ("PL", "QL"), ("PR", "QR"), ("PL", "QR"), ("PR", "QL")]}


def orbit_of(e):
    a, b = e
    return frozenset({frozenset((a, b)), frozenset((mirror(a), mirror(b)))})


orbits = {}
for k, e in allowed.items():
    o = orbit_of(e)
    if all(x in allowed for x in o):
        bars = [tuple(sorted(x)) for x in o]
        if len(bars) == 2:
            (a, b), (c, d) = bars
            if len({a, b, c, d}) == 4 and fr.seg_seg_dist(pos[a], pos[b], pos[c], pos[d]) < 30:
                continue
        orbits[o] = bars
LOCK = [("HT", "HB"), ("DL", "DR")] + [(a, b) for sfx in "LR" for a, b in (("HT", "S" + sfx), ("S" + sfx, "Q" + sfx), ("Q" + sfx, "C" + sfx))]
lock = set()
for e in LOCK:
    o = orbit_of(e)
    if o not in orbits:
        if frozenset(e) not in allowed:
            print("locked bar not allowed:", e, why.get(tuple(e), why.get(tuple(e)[::-1])))
        orbits[o] = [tuple(sorted(x)) for x in o]
    lock.add(o)
olist = list(orbits)
osize = {o: len(orbits[o]) for o in olist}
print("allowed bars %d, orbits %d, locked %d" % (len(allowed), len(olist), len(lock)), flush=True)


def members_of(sel):
    return [e for o in sel for e in orbits[o]]


def cost_of(sel):
    mem = members_of(sel)
    if len(mem) != need:
        return 1e6
    if fr.rigidity_rank(names, pos, mem) < need:
        return 5e3
    ncross, _ = S.crossings(pos, mem)
    sizes, loads, info, sol = fr.size_members(names, pos, mem, lambda sz: S.masses(pos, mem, sz))
    if sol["min_eig"] < 1e-3:
        return 4e3
    rows = fr.member_table(names, pos, mem, sizes, sol, loads)
    mass = sum(r["length"] * math.pi / 4 * (r["od"] ** 2 - (r["od"] - 2 * r["wall"]) ** 2) * fr.RHO for r in rows)
    nfail = sum(1 for r in rows if r["sf_yield"] < fr.SF_MIN or r["sf_buckle"] < fr.SF_MIN)
    umax = max(sol["cases"][c]["u_max"] for c in loads)
    ntemp = sum(1 for m in mem if frozenset(m) in TEMPLATE)
    nugly = sum(1 for m in mem if frozenset(m) in UGLY)
    return mass + 40 * nfail + 30 * ncross + umax - 0.1 * ntemp + 1.0 * nugly


random.seed(seed)
t0 = time.time()


def cost_any(sel):
    """cost of a bar set that may have more than 'need' bars; 1e9 if not rigid"""
    mem = members_of(sel)
    if len(mem) < need or fr.rigidity_rank(names, pos, mem) < need:
        return 1e9
    ncross, _ = S.crossings(pos, mem)
    sizes, loads, info, sol = fr.size_members(names, pos, mem, lambda sz: S.masses(pos, mem, sz))
    if sol["min_eig"] < 1e-3:
        return 1e9
    rows = fr.member_table(names, pos, mem, sizes, sol, loads)
    mass = sum(r["length"] * math.pi / 4 * (r["od"] ** 2 - (r["od"] - 2 * r["wall"]) ** 2) * fr.RHO for r in rows)
    nfail = sum(1 for r in rows if r["sf_yield"] < fr.SF_MIN or r["sf_buckle"] < fr.SF_MIN)
    umax = max(sol["cases"][c]["u_max"] for c in loads)
    ntemp = sum(1 for m in mem if frozenset(m) in TEMPLATE)
    nugly = sum(1 for m in mem if frozenset(m) in UGLY)
    return mass + 40 * nfail + 30 * ncross + umax - 0.1 * ntemp + 1.0 * nugly + 5.0 * max(0, len(mem) - need) * 0


def count(sel):
    return sum(osize[o] for o in sel)


def prune(rng):
    """start from every allowed bar (rigid, redundant) and drop the least useful bars until the count is 'need'"""
    sel = set(olist)
    while count(sel) > need:
        cands = []
        for o in sel:
            if o in lock or count(sel) - osize[o] < need:
                continue
            c = cost_any(sel - {o})
            if c < 1e8:
                cands.append((c, o))
        if not cands:
            return None
        cands.sort(key=lambda t: t[0])
        pick = cands[0] if rng.random() < 0.6 else rng.choice(cands[:min(4, len(cands))])
        sel = sel - {pick[1]}
    return sel


def improve(sel, rng, tries=250):
    cur = cost_any(sel)
    for _ in range(tries):
        movable = [o for o in sel if o not in lock]
        o_out = rng.choice(movable)
        same = [o for o in olist if o not in sel and osize[o] == osize[o_out]]
        if not same:
            continue
        new = (sel - {o_out}) | {rng.choice(same)}
        c2 = cost_any(new)
        if c2 < cur:
            sel, cur = new, c2
    return sel, cur


rng = random.Random(seed)
best = (1e18, None)
starts = 0
while time.time() - t0 < budget:
    sel = prune(rng)
    starts += 1
    if sel is None or count(sel) != need:
        continue
    sel, c = improve(sel, rng)
    if c < best[0]:
        best = (c, set(sel))
        print("  start %d: cost %.2f (%.0f s)" % (starts, c, time.time() - t0), flush=True)
mem = members_of(best[1]) if best[1] else []
print("seed %d: best cost %.2f after %.0f s (%d starts)" % (seed, best[0], time.time() - t0, starts))
json.dump(sorted(mem), open(os.path.join(S.HERE, "members_seed%d.json" % seed), "w"))
print(sorted(e for e in mem if not any(n.endswith("R") for n in e)))
print("L-R cross bars:", sorted(e for e in mem if any(n.endswith("R") for n in e) and any(n.endswith("L") for n in e) and mirror(e[0]) == e[1] or e in [("CL", "CR"), ("QL", "QR"), ("SHL", "SHR"), ("DL", "DR")]))
