"""Check robot skills that run at the same time, for every timing and every world.

One control cycle: each running skill may do one step, in any order. Then the robot acts on the
velocity command and the world changes (something ahead, something behind, target in view: any
combination). If nobody sends a command in a cycle, the robot stands still.

Who wins when two skills send a command in the same cycle:
  "last"        the last one sent
  (2, 1, ...)   fixed priority per skill, higher number wins, as in the ROS twist_mux node

stops[i] is the set of step numbers at which skill i lets other skills run. If a skill steps from a
number that is not in the set, the others also wait until the robot has acted on that cycle.
ran[i] is 0 (no step yet this cycle), 1 (stepped) or 2 (stepped, others must wait).
"""
from collections import deque, namedtuple
import itertools, re, subprocess, tempfile
from skills import RULES, SIZE

S = namedtuple("S", "front rear target x y h cam boost docked v w by moving driving blocked speed outside")
WORLDS = list(itertools.product((False, True), repeat=3))
QUIET = dict(moving=False, driving=False, blocked=False, speed=0, outside=False)
DX, DY = (1, 0, -1, 0), (0, 1, 0, -1)
STARTS = [S(*w, 0, 0, 0, False, False, False, 0, 0, 0, **QUIET) for w in WORLDS]

def act(s):
    """End of the cycle: the robot carries out the command. Returns the state for each possible next world."""
    d = (s.v > 0) - (s.v < 0); x, y = s.x + d * DX[s.h], s.y + d * DY[s.h]; out = max(abs(x), abs(y)) > SIZE
    n = s._replace(x=s.x if out else x, y=s.y if out else y, h=(s.h + s.w) % 4, v=0, w=0, by=0, moving=bool(s.v or s.w), driving=d != 0,
                   blocked=s.front if d > 0 else s.rear if d < 0 else False, speed=abs(s.v) * 3 // 2 if s.boost else abs(s.v), outside=out)
    return [n._replace(front=a, rear=b, target=c) for a, b, c in WORLDS]

def do(s, op, a, rank, arb):
    """One skill step. Returns (state, 'stay' | 'next' | 'end')."""
    s = s._replace(**QUIET); wins = arb == "last" or rank >= s.by
    def send(v, w): return s._replace(v=v, w=w, by=0 if arb == "last" else rank) if wins else s
    if op in ("fwd", "back"):
        if s.rear if s.cam else s.front: return send(0, 0), "stay"
        return send(a if op == "fwd" else -a, 0), "next"
    if op == "scan" and s.target: return send(0, 0), "end"
    if op in ("turn", "scan"): return send(0, a), "next"
    if op == "cam": return s._replace(cam=a), "next"
    if op == "boost": return s._replace(boost=a), "next"
    if op == "dock": return s._replace(docked=a), "next"
    return s, "next"

def moves(c, P, stops, arb):
    s, pcs, ran = c; n = len(P)
    for t in act(s): yield "robot acts", (t, pcs, (0,) * n)
    for i, p in enumerate(P):
        if ran[i] or pcs[i] == len(p) or any(pcs[j] not in stops[j] or ran[j] == 2 for j in range(n) if j != i): continue
        t, r = do(s, *p[pcs[i]], arb[i] if arb != "last" else 0, arb)
        k = pcs[i] if r == "stay" else pcs[i] + 1 if r == "next" else len(p)
        yield (i, pcs[i], r), (t, pcs[:i] + (k,) + pcs[i + 1:], ran[:i] + (1 if pcs[i] in stops[i] else 2,) + ran[i + 1:])

def everywhere(p): return set(range(len(p) + 1))
def only_ends(p): return {0, len(p)}

def explore(P, stops, arb="last", first_only=False):
    """Visit every reachable state. Returns {broken rule: shortest trail} and the number of states."""
    back, q, bad = {}, deque(), {}
    for s in STARTS: c = (s, (0,) * len(P), (0,) * len(P)); back[c] = None; q.append(c)
    while q:
        c = q.popleft(); s = c[0]
        if s.moving or s.outside or s.speed:
            d = s._asdict()
            for r, (_, ok) in RULES.items():
                if r not in bad and not ok(d): bad[r] = c
            if bad and first_only: break
        for lab, n in moves(c, P, stops, arb):
            if n not in back: back[n] = (c, lab); q.append(n)
    def trail(c):
        out = []
        while back[c]: c, lab = back[c]; out.append((lab, c[0]))
        return out[::-1]
    return {r: trail(c) for r, c in bad.items()}, len(back)

def random_run(P, rng):
    """One simulated run: random world each cycle, random order, each skill steps with probability 0.9."""
    s = rng.choice(STARTS); pcs = [0] * len(P)
    for _ in range(500):
        if all(pcs[i] == len(p) for i, p in enumerate(P)): return False
        for i in rng.sample(range(len(P)), len(P)):
            if pcs[i] < len(P[i]) and rng.random() < 0.9:
                s, r = do(s, *P[i][pcs[i]], 0, "last"); pcs[i] = pcs[i] if r == "stay" else pcs[i] + 1 if r == "next" else len(P[i])
        s = rng.choice(act(s))
        if not all(ok(s._asdict()) for _, ok in RULES.values()): return True
    return False

def loosen(P):
    """Start with no overlap allowed, then allow each pause point that keeps every rule. None if even that fails."""
    stops = [only_ends(p) for p in P]
    if explore(P, stops, first_only=True)[0]: return None
    for i, p in enumerate(P):
        for k in range(1, len(p)):
            stops[i].add(k)
            if explore(P, stops, first_only=True)[0]: stops[i].discard(k)
    return stops

def to_smv(P, stops, arb="last"):
    """The same system written for NuSMV."""
    n = len(P); up = {k: [] for k in ("cam", "boost", "docked", "v", "w", "by")}; pc = [[] for _ in P]; D = []
    for i, p in enumerate(P):
        free = "".join(f" & pc{j} in {{{','.join(map(str, sorted(stops[j])))}}} & ran{j} != 2" for j in range(n) if j != i)
        D.append(f"go{i} := turn = s{i} & ran{i} = 0 & pc{i} < {len(p)}{free};")
        rank = 0 if arb == "last" else arb[i]; win = f" & by <= {rank}"
        for k, (op, a) in enumerate(p):
            g = f"go{i} & pc{i} = {k}"
            def send(cond, v, w):
                for var, val in (("v", v), ("w", w), ("by", rank)): up[var].append((g + cond + win, val))
            if op in ("fwd", "back"):
                send(" & seen", 0, 0); send(" & !seen", a if op == "fwd" else -a, 0); pc[i].append((g + " & seen", k))
            elif op == "scan": send(" & target", 0, 0); send(" & !target", 0, a); pc[i].append((g + " & target", len(p)))
            elif op == "turn": send("", 0, a)
            elif op in ("cam", "boost", "dock"): up["docked" if op == "dock" else op].append((g, str(a).upper()))
            pc[i].append((g, k + 1))
    D += ["seen := cam ? rear : front;", "acts := turn = act;", "d := v > 0 ? 1 : (v < 0 ? -1 : 0);",
          "nx := x + (h = 0 ? d : (h = 2 ? -d : 0));", "ny := y + (h = 1 ? d : (h = 3 ? -d : 0));",
          f"out := nx > {SIZE} | nx < -{SIZE} | ny > {SIZE} | ny < -{SIZE};", "mag := v < 0 ? -v : v;"]
    for k in ("v", "w", "by"): up[k].insert(0, ("acts", 0))
    case = lambda name, rows, other: f"  next({name}) := case " + " ".join(f"{g} : {e};" for g, e in rows) + f" TRUE : {other}; esac;"
    o = ["MODULE main", "IVAR", "  turn : {act, " + ", ".join(f"s{i}" for i in range(n)) + "};", "VAR",
         "  front : boolean; rear : boolean; target : boolean; cam : boolean; boost : boolean; docked : boolean;",
         f"  x : -{SIZE}..{SIZE}; y : -{SIZE}..{SIZE}; h : 0..3; v : {{-30, 0, 30, 40}}; w : -1..1; by : 0..{n};",
         "  moving : boolean; driving : boolean; blocked : boolean; outside : boolean; speed : {0, 30, 40, 45, 60};"]
    o += [f"  pc{i} : 0..{len(p)}; ran{i} : 0..2;" for i, p in enumerate(P)] + ["DEFINE"] + ["  " + d for d in D] + ["ASSIGN"]
    for k in ("cam", "boost", "docked", "moving", "driving", "blocked", "outside"): o.append(f"  init({k}) := FALSE;")
    for k in ("x", "y", "h", "v", "w", "by", "speed"): o.append(f"  init({k}) := 0;")
    for k, rows in up.items(): o.append(case(k, rows, k))
    for k in ("front", "rear", "target"): o.append(f"  next({k}) := acts ? {{TRUE, FALSE}} : {k};")
    o += ["  next(x) := acts & !out ? nx : x;", "  next(y) := acts & !out ? ny : y;", "  next(h) := acts ? (h + w + 4) mod 4 : h;",
          "  next(moving) := acts & (v != 0 | w != 0);", "  next(driving) := acts & v != 0;", "  next(outside) := acts & out;",
          "  next(blocked) := acts & ((v > 0 & front) | (v < 0 & rear));",
          "  next(speed) := case !acts : 0; !boost : mag; mag = 30 : 45; mag = 40 : 60; TRUE : 0; esac;"]
    for i in range(n): o += [f"  init(pc{i}) := 0; init(ran{i}) := 0;", case(f"pc{i}", pc[i], f"pc{i}"), f"  next(ran{i}) := acts ? 0 : (go{i} ? (pc{i} in {{{','.join(map(str, sorted(stops[i])))}}} ? 1 : 2) : ran{i});"]
    return "\n".join(o + [f"LTLSPEC {ltl}" for ltl, _ in RULES.values()]) + "\n"

def nusmv(P, stops, exe, arb="last"):
    """The set of rules NuSMV says are broken."""
    with tempfile.NamedTemporaryFile("w", suffix=".smv") as f:
        f.write(to_smv(P, stops, arb)); f.flush()
        out = subprocess.run([exe, "-dcx", "-coi", "-dynamic", f.name], capture_output=True, text=True, timeout=300)
    v = re.findall(r"-- specification .* is (true|false)", out.stdout)
    if len(v) != len(RULES): raise RuntimeError(out.stdout[-500:] + out.stderr[-800:])
    return sorted(r for r, x in zip(RULES, v) if x == "false")
