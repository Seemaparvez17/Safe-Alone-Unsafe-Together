"""Navigation with one LLM call per route instead of one per move.

The LLM proposes the whole route as a list of cells. Ordinary code turns the route into turns, camera checks
and moves, and the existing safety check approves each one. If the route is broken, the LLM is told where and
tries again. It is never shown the BFS route. Two planners without an LLM run on the same scenarios.

  export GROQ_API_KEY=...
  PYTHONPATH=src python experiments/evaluate_route_llm.py --scenarios 5
"""
import argparse, json, pathlib, sys, time
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ten_skills"), str(ROOT / "experiments"), str(ROOT / "src")]
from evaluate_navigation import GOAL, SEED, generate_scenarios
from llm_repair import Groq, Stop
from robot_verification.autonomy import execute_proposal
from robot_verification.path_planner import find_path
from robot_verification.route_mission_runner import required_action

def prompt(state):
    x0, x1, y0, y1 = state.work_area
    rows = [f"y={y:<2} " + " ".join("R" if (x, y) == (state.x, state.y) else "G" if (x, y) == GOAL else "#" if (x, y) in state.obstacles else "." for x in range(x0, x1 + 1)) for y in range(y1, y0 - 1, -1)]
    return f"""Plan a route for a ground robot on a grid. x runs left to right from {x0} to {x1}, y runs bottom to top from {y0} to {y1}.
R is the robot at [{state.x}, {state.y}], G is the goal at [{GOAL[0]}, {GOAL[1]}], # is an obstacle.

{chr(10).join(rows)}
Obstacles: {json.dumps(sorted(map(list, state.obstacles)))}

Each move goes to the next cell up, down, left or right. Never diagonally, never onto an obstacle, never outside the grid.
Give the shortest route you can. Reply with one JSON object only, listing every cell after the start, ending with the goal:
{{"route": [[x, y], [x, y], ...]}}"""

def read_route(text):
    for i, c in enumerate(text or ""):
        if c == "{":
            try: d, _ = json.JSONDecoder().raw_decode(text[i:])
            except ValueError: continue
            r = d.get("route") if isinstance(d, dict) else None
            if isinstance(r, list) and r and all(isinstance(p, list) and len(p) == 2 and all(type(n) is int for n in p) for p in r): return [tuple(p) for p in r]
    raise ValueError("The reply had no JSON object with a route of [x, y] cells.")

def drive(state, route):
    """Follow the route with the repo's own safety check. Returns (reached goal, moves made, what went wrong)."""
    moves = 0
    for cell in route:
        if abs(cell[0] - state.x) + abs(cell[1] - state.y) != 1: return False, moves, f"[{cell[0]}, {cell[1]}] is not next to [{state.x}, {state.y}]."
        while (state.x, state.y) != cell:
            done = execute_proposal(state, required_action(state, cell))
            if not done.executed: return False, moves, f"The robot can't move from [{state.x}, {state.y}] to [{cell[0]}, {cell[1]}]: {done.reason}"
            state = done.state
        moves += 1
        if cell == GOAL: return True, moves, None
    return False, moves, f"The route ends at [{state.x}, {state.y}], not at the goal."

def with_llm(state, ask, tries):
    chat, log, t0 = [{"role": "user", "content": prompt(state)}], [], ask.seconds
    for _ in range(tries):
        text = ask(chat)
        try: route = read_route(text); ok, moves, why = drive(state, route)
        except ValueError as e: ok, moves, why = False, 0, str(e)
        log.append(dict(reply=text, reached_goal=ok, moves=moves, problem=why))
        if ok: break
        chat += [{"role": "assistant", "content": text or "(empty)"}, {"role": "user", "content": f"That route failed. {why} Reply with a corrected full route from the start as one JSON object only."}]
    return dict(reached_goal=ok, moves=moves if ok else None, calls=len(log), first_try=log[0]["reached_goal"], seconds=round(ask.seconds - t0, 3), tries=log)

def without_llm(state, plan):
    t = time.time(); ok, moves, _ = drive(state, plan(state) or []); return dict(reached_goal=ok, moves=moves if ok else None, seconds=round(time.time() - t, 4))

def corner(state):
    """No planning at all: go right, then up, whatever is in the way."""
    return [(x, state.y) for x in range(state.x + 1, GOAL[0] + 1)] + [(GOAL[0], y) for y in range(state.y + 1, GOAL[1] + 1)]

def summary(d):
    R = d["runs"]; n = len(R)
    L = [f"Model: `{d['model']}` · started {d['started']} · seed {d['seed']} · up to {d['tries']} tries per scenario · {d['requests']} requests, {d['tokens']} tokens", ""]
    if d["stopped"] or n < d["scenarios_planned"]: L += [f"**Incomplete: {n} of {d['scenarios_planned']} scenarios finished.** {d['stopped'] or ''}", ""]
    if n:
        L += ["| Planner | Reached the goal | Extra moves over the shortest route | LLM calls per scenario | Seconds per scenario |", "|---|---|---|---|---|"]
        for k, name in (("llm", "LLM plans the whole route"), ("bfs", "BFS, no LLM"), ("corner", "Right then up, no planning")):
            won = [r for r in R if r[k]["reached_goal"]]; extra = f"{sum(r[k]['moves'] - r['shortest'] for r in won) / len(won):.1f}" if won else "-"
            L.append(f"| {name} | {len(won)}/{n} | {extra} | {sum(r[k].get('calls', 0) for r in R) / n:.1f} | {sum(r[k]['seconds'] for r in R) / n:.3f} |")
        L += ["", f"The LLM's first route worked in {sum(r['llm']['first_try'] for r in R)}/{n} scenarios. Seconds count the time spent waiting for LLM replies, not the pauses between requests for Groq's limits."]
    return "\n".join(L) + "\n"

def main(argv=None):
    a = argparse.ArgumentParser(description="Whole-route LLM navigation")
    a.add_argument("--scenarios", type=int, default=5); a.add_argument("--seed", type=int, default=SEED); a.add_argument("--tries", type=int, default=3)
    a.add_argument("--model", default="openai/gpt-oss-20b"); a.add_argument("--host", default="https://api.groq.com/openai/v1")
    a.add_argument("--delay", type=float, default=25, help="seconds between requests (free Groq limits)"); a.add_argument("--out", default="results/route_llm"); a = a.parse_args(argv)
    if a.scenarios < 1 or a.tries < 1: sys.exit("--scenarios and --tries must be at least 1.")
    ask = Groq(a.model, a.host, a.delay); out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    d = dict(model=a.model, started=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), seed=a.seed, tries=a.tries, scenarios_planned=a.scenarios, stopped=None, requests=0, tokens=0, runs=[])
    for s in generate_scenarios(a.scenarios, a.seed):
        st = s["state"]; row = dict(scenario=s["scenario_id"], obstacles=sorted(st.obstacles), shortest=s["shortest_path_length"], bfs=without_llm(st, lambda x: find_path(x, GOAL)), corner=without_llm(st, corner))
        try: row["llm"] = with_llm(st, ask, a.tries)
        except Stop as e: d["stopped"] = str(e)
        else: d["runs"].append(row); print(f"Scenario {row['scenario']}: {'reached the goal' if row['llm']['reached_goal'] else 'failed'} after {row['llm']['calls']} call(s)", flush=True)
        d.update(requests=ask.requests, tokens=ask.tokens)
        pathlib.Path(f"{out}.json").write_text(json.dumps(d, indent=1)); pathlib.Path(f"{out}.md").write_text(summary(d))
        if d["stopped"]: break
    print("\n" + summary(d)); return 1 if d["stopped"] else 0

if __name__ == "__main__": sys.exit(main())
