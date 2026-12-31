"""Check every skill alone, every pair, and every group of three. Writes results.json and results.md.
usage: python3 run.py [path to NuSMV]     (without NuSMV, only the Python checker runs)
"""
import itertools, json, pathlib, random, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from check import *
from skills import SKILLS as P

EXE = sys.argv[1] if len(sys.argv) > 1 else shutil.which("NuSMV")
NAME = {"fwd": "drive forward", "back": "drive backward", "turn": "turn", "scan": "scan", "cam": "camera", "boost": "speed boost", "dock": "charger", "wait": "wait"}

def show(names, trail):
    out = []
    for lab, s in trail:
        if lab == "robot acts": out.append(f"robot acts, with ahead {'blocked' if s.front else 'clear'}, behind {'blocked' if s.rear else 'clear'}"); continue
        i, k, r = lab; op, a = P[names[i]][k]
        extra = {"cam": " to the rear" if a else " to the front", "boost": " on" if a else " off", "dock": " connected" if a else " disconnected"}.get(op, f" at {a} cm/s" if op in ("fwd", "back") else "")
        out.append(f"{names[i]}: " + ("sees something, sends stop" if r == "stay" else NAME[op] + extra))
    return out

def pair(ab):
    ps = [P[k] for k in ab]; free = [everywhere(p) for p in ps]
    bad, n = explore(ps, free); r = dict(pair=ab, states=n, broken=sorted(bad), kind="safe")
    if EXE: r["nusmv"] = nusmv(ps, free, EXE)
    if not bad: return r
    r["shortest_failure"] = show(ab, min(bad.values(), key=len))
    r["priority_orders_that_fix_it"] = sum(not explore(ps, free, o)[0] for o in ((1, 2), (2, 1)))
    if EXE: r["nusmv_priority"] = sum(not nusmv(ps, free, EXE, o) for o in ((1, 2), (2, 1)))
    rng = random.Random("+".join(ab)); r["random_failure_rate"] = sum(random_run(ps, rng) for _ in range(5000)) / 5000
    st = loosen(ps); r["kind"] = "unsafe only when they overlap" if st else "unsafe one after the other"
    if st:
        r["pause_points"] = [sorted(s) for s in st]; r["kept"] = [sum(len(s) - 2 for s in st), sum(len(p) - 1 for p in ps)]
        if EXE: r["nusmv_repaired"] = nusmv(ps, st, EXE)
    return r

def triple(a):
    names, stops = a; bad, n = explore([P[k] for k in names], stops)
    return dict(skills=names, states=n, broken=sorted(bad), shortest_failure=show(names, min(bad.values(), key=len)) if bad else None)

if __name__ == "__main__":
    alone = {k: sorted(explore([p], [everywhere(p)])[0]) for k, p in P.items()}
    with ProcessPoolExecutor() as ex:
        pairs = list(ex.map(pair, itertools.combinations(P, 2)))
        # Do pair checks cover three skills at once? Each skill keeps only the pause points that are safe with every partner.
        stops = {k: everywhere(p) for k, p in P.items()}; kind = {r["pair"]: r["kind"] for r in pairs}
        for r in pairs:
            for k, s in zip(r["pair"], r.get("pause_points", [])): stops[k] &= set(s)
        ok3 = [t for t in itertools.combinations(P, 3) if all(kind[c] != "unsafe one after the other" for c in itertools.combinations(t, 2))]
        triples = list(ex.map(triple, [(t, [stops[k] for k in t]) for t in ok3]))
    pathlib.Path("results.json").write_text(json.dumps(dict(alone=alone, pairs=pairs, triples=triples), indent=1))
    bad = [r for r in pairs if r["broken"]]; rep = [r for r in bad if "pause_points" in r]; miss = lambda k: sum((1 - r["random_failure_rate"]) ** k for r in bad)
    L = [f"Skills that keep every rule alone: **{sum(not v for v in alone.values())}/{len(alone)}**", "", "| Pairs of skills | Count |", "|---|---|"]
    L += [f"| {k} | {sum(r['kind'] == k for r in pairs)} |" for k in ("safe", "unsafe only when they overlap", "unsafe one after the other")] + [f"| **Total** | {len(pairs)} |", ""]
    if EXE: L += [f"NuSMV and the Python checker agree on every rule for **{sum(r['nusmv'] == r['broken'] for r in pairs)}/{len(pairs)}** pairs. NuSMV confirms **{sum(not r['nusmv_repaired'] for r in rep)}/{len(rep)}** repaired pairs. The two agree on priority for {sum(r['nusmv_priority'] == r['priority_orders_that_fix_it'] for r in bad)}/{len(bad)}.", ""]
    L += [f"Fixed priority between the two skills makes {sum(r['priority_orders_that_fix_it'] > 0 for r in bad)} of {len(bad)} unsafe pairs safe, even when the better of the two orders is picked.", "",
          f"Repair keeps {sum(r['kept'][0] for r in rep)} of {sum(r['kept'][1] for r in rep)} pause points.", "",
          f"Random testing: of {len(bad)} unsafe pairs, about {miss(1):.1f} would look safe after 1 run, {miss(5):.1f} after 5 and {miss(20):.1f} after 20 (expected values, 5,000 simulated runs per pair).", "",
          f"Groups of three with the repaired pause points: {len(triples)} checked, {sum(bool(t['broken']) for t in triples)} still unsafe.", "",
          "| Pair | Result | Rule broken | Priority orders that fix it | Random runs that fail |", "|---|---|---|---|---|"]
    L += [f"| {' + '.join(r['pair'])} | {r['kind']} | {'; '.join(r['broken'])} | {r['priority_orders_that_fix_it']} of 2 | {r['random_failure_rate']:.1%} |" for r in bad]
    pathlib.Path("results.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
