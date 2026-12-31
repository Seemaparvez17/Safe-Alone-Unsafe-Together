"""Ask an LLM to repair unsafe pairs of robot skills, and let the checker decide if each repair is safe.

For each pair that is unsafe only when the skills overlap, the LLM chooses the pause points: the steps at
which a skill lets the other one run. The checker then tries every timing. If it finds a failure, the LLM
gets that failure and tries again. If the answer is safe, the LLM uses its remaining tries to keep more pause
points, and the best safe answer counts. The LLM never decides what is safe, and it is never told the answer.

  export GROQ_API_KEY=...            the key is read from the environment only
  python3 llm_repair.py              all 22 pairs, up to 3 tries each (at most 66 requests)
  python3 llm_repair.py --pairs 2    a quick first test
  python3 llm_repair.py --feedback verdict    only says "unsafe", without the failure, for comparison
"""
import argparse, itertools, json, os, pathlib, random, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from check import everywhere, explore, loosen, only_ends
from skills import RULES, SIZE, SKILLS as P

NAME = {"fwd": "if the camera sees something, send stop and retry this step next cycle; otherwise drive one cell forward at {a} cm/s",
        "back": "if the camera sees something, send stop and retry this step next cycle; otherwise drive one cell backward at {a} cm/s",
        "scan": "finish the skill if the target is in view; otherwise turn left 90 degrees", "wait": "do nothing for one cycle"}

def describe(op, a):
    if op == "turn": return f"turn {'left' if a > 0 else 'right'} 90 degrees"
    if op == "cam": return f"point the camera to the {'rear' if a else 'front'}"
    if op == "boost": return f"set the shared 1.5x speed scale {'on' if a else 'off'}"
    if op == "dock": return "connect to the charger" if a else "disconnect from the charger"
    return NAME[op].format(a=a)

def prompt(pair):
    skills = "\n".join(f"Skill {k}:\n" + "\n".join(f"  step {i + 1}: {describe(*s)}" for i, s in enumerate(P[k])) for k in pair)
    choices = "\n".join(f"  {k}: " + (f"any of {list(range(1, len(P[k])))}" if len(P[k]) > 1 else "none available") for k in pair)
    return f"""Two skills run at the same time on one ground robot. Choose where each skill may be interrupted so that no timing breaks a safety rule.

Robot: starts at (0, 0), camera facing front, speed scale off, not on the charger. It has one camera, which sees only the side it faces.
Obstacles and people can appear or vanish ahead or behind in every control cycle.
In each cycle, each skill may do at most one step, in any order. Then the robot carries out the last velocity command sent in that cycle.
If no command was sent, it stands still. Either skill may start at any time.

{skills}

Safety rules:
{chr(10).join('- ' + r for r in RULES)}
The work area reaches {SIZE} cells from the start on each axis.

Pause points: pause point n of a skill is the moment after its step n and before its step n + 1. If you list it, the other skill may run there.
If you leave it out, the other skill must wait until this skill gets past that moment. The other skill can always run before a skill starts and after it ends.
Pause points you can choose from:
{choices}

Keep as many pause points as you can while making every timing safe. A checker will test your answer against every timing.
Reply with one JSON object only:
{{"pause_points": {{{', '.join(f'"{k}": [numbers]' for k in pair)}}}, "reason": "one short sentence"}}"""

def read_answer(text, pair):
    """Pull the pause points out of the reply. Raises ValueError with a reason the LLM can act on."""
    data = None
    for m in re.finditer(r"\{", text or ""):
        try: d, _ = json.JSONDecoder().raw_decode(text[m.start():])
        except ValueError: continue
        if isinstance(d, dict) and "pause_points" in d: data = d; break
    if data is None: raise ValueError("The reply had no JSON object with pause_points.")
    pp = data["pause_points"]
    if not isinstance(pp, dict) or set(pp) != set(pair): raise ValueError(f"pause_points must have exactly these keys: {', '.join(pair)}.")
    for k in pair:
        ok = set(range(1, len(P[k])))
        if not isinstance(pp[k], list) or any(type(n) is not int or n not in ok for n in pp[k]): raise ValueError(f"Pause points for {k} must be a list of numbers from {sorted(ok)}.")
    return [sorted(set(pp[k])) for k in pair]

def check(pair, points):
    """Every timing, by the checker. Returns {broken rule: shortest failure}."""
    return explore([P[k] for k in pair], [only_ends(P[k]) | set(s) for k, s in zip(pair, points)])[0]

def tell(pair, trail):
    out = []
    for lab, s in trail:
        if lab == "robot acts": out.append("- end of cycle: the robot carries out the command. In this cycle, ahead was " + ("blocked" if s.front else "clear") + " and behind was " + ("blocked" if s.rear else "clear"))
        else:
            i, k, r = lab; out.append(f"- {pair[i]} step {k + 1}: " + ("the camera sees something, sends stop" if r == "stay" else "target in view, finishes" if r == "end" else describe(*P[pair[i]][k]).split("otherwise ")[-1]))
    return "\n".join(out)

class Stop(Exception): """The run can't go on (bad key or daily limit)."""

class Groq:
    def __init__(self, model, host, delay):
        self.key = os.environ.get("GROQ_API_KEY", "").strip()
        if not self.key: sys.exit("GROQ_API_KEY is not set. Set it in your terminal or as a GitHub Actions secret, never in a file.")
        self.model, self.url, self.delay, self.last, self.requests, self.tokens, self.seconds = model, host.rstrip("/") + "/chat/completions", delay, 0, 0, 0, 0.0
    def __call__(self, messages):
        body = dict(model=self.model, messages=messages, temperature=0.2, max_completion_tokens=2500)
        if "gpt-oss" in self.model: body["reasoning_effort"] = "low"
        for attempt in range(4):
            time.sleep(max(0, self.last + self.delay - time.time())); self.last = time.time(); self.requests += 1
            req = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}", "User-Agent": "ten-skills/1.0"})
            try:
                t = time.time()
                with urllib.request.urlopen(req, timeout=90) as r: d = json.load(r)
                self.seconds += time.time() - t          # time the LLM took, without our own waiting between requests
                self.tokens += d.get("usage", {}).get("total_tokens", 0)
                return d["choices"][0]["message"].get("content") or ""
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace").replace(self.key, "[key]")[:400]
                if e.code in (400, 401, 403, 404): raise Stop(f"Groq refused the request ({e.code}): {msg}")
                try: wait = float(e.headers.get("Retry-After") or 5 * 2 ** attempt)
                except ValueError: wait = 5 * 2 ** attempt
                if e.code == 429 and (wait > 180 or "per day" in msg): raise Stop(f"Groq daily limit reached: {msg}")
                why = f"{e.code}: {msg}"; time.sleep(min(wait, 180) if self.delay else 0)
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError) as e: why = f"{type(e).__name__}: {e}"; time.sleep(5 * 2 ** attempt if self.delay else 0)
        raise Stop(f"Groq failed 4 times in a row. Last error: {why}")

def repair(pair, ask, tries, feedback):
    chat, log, seen = [{"role": "user", "content": prompt(pair)}], [], []
    total = sum(len(P[k]) - 1 for k in pair)
    for _ in range(tries):
        text = ask(chat); step = dict(reply=text); log.append(step)
        try: points = read_answer(text, pair)
        except ValueError as e: step["result"] = "not usable"; say = f"{e} Reply again with one JSON object only."
        else:
            bad = check(pair, points); step.update(pause_points=points, broken=sorted(bad), result="unsafe" if bad else "safe")
            kept = sum(map(len, points))
            if not bad and (points in seen or kept == total): break      # nothing new to learn
            seen.append(points)
            if bad:
                rule, trail = min(bad.items(), key=lambda x: len(x[1]))
                say = "The checker found a timing that breaks a rule. " + (f'Rule broken: "{rule}". The shortest failure:\n{tell(pair, trail)}\n' if feedback == "failure" else "") + "Change the pause points and reply with one JSON object only."
            else: say = f"Safe for every timing. It keeps {kept} of {total} pause points. If you think more can be kept safely, reply with a better answer. If not, repeat this answer. One JSON object only."
        chat += [{"role": "assistant", "content": text or "(empty)"}, {"role": "user", "content": say}]
    return log

def best_safe(log):
    """The safe answer that keeps the most pause points, or None."""
    return max((sum(map(len, t["pause_points"])) for t in log if t["result"] == "safe"), default=None)

def references(pair, tries, runs=300):
    """What the LLM should be compared with: the best possible answer, and random guessing with the same number of tries,
    and the automatic repair in check.py, which uses no LLM."""
    inner = [(i, k) for i, s in enumerate(pair) for k in range(1, len(P[s]))]; seen = {}
    def safe(c):
        if c not in seen: seen[c] = not explore([P[k] for k in pair], [only_ends(P[k]) | {n for i, n in c if i == j} for j, k in enumerate(pair)], first_only=True)[0]
        return seen[c]
    best = next(m for m in range(len(inner), -1, -1) if any(safe(frozenset(c)) for c in itertools.combinations(inner, m)))
    rng, kept, first, won = random.Random("+".join(pair)), 0, 0, 0
    for _ in range(runs):
        draws = [frozenset(x for x in inner if rng.random() < 0.5) for _ in range(tries)]; good = [len(c) for c in draws if safe(c)]
        kept += max(good, default=0); won += bool(good); first += safe(draws[0])
    t = time.time(); auto = sum(len(x) - 2 for x in loosen([P[k] for k in pair]))
    return dict(automatic=auto, automatic_seconds=round(time.time() - t, 3), best=best, available=len(inner), random_kept=kept / runs, random_first=first / runs, random_safe=won / runs)

def summary(d):
    R = d["pairs"]; n = len(R); s = lambda k: sum(r[k] for r in R)
    L = [f"Model: `{d['model']}` · started {d['started']} · up to {d['tries']} tries per pair · feedback: {d['feedback']} · {d['requests']} requests, {d['tokens']} tokens", ""]
    if d["stopped"] or n < d["pairs_planned"]: L += [f"**Incomplete: {n} of {d['pairs_planned']} pairs finished.** {d['stopped'] or ''}", ""]
    if n: L += ["| | LLM | Random guessing | Automatic repair, no LLM | Best possible |", "|---|---|---|---|---|",
          f"| Safe on the first try | {sum(r['tries'][0]['result'] == 'safe' for r in R)}/{n} | {s('random_first'):.1f}/{n} | {n}/{n} | {n}/{n} |",
          f"| Safe within {d['tries']} tries | {sum(r['kept'] is not None for r in R)}/{n} | {s('random_safe'):.1f}/{n} | {n}/{n} | {n}/{n} |",
          f"| Pause points kept in safe repairs | {sum(r['kept'] or 0 for r in R)} | {s('random_kept'):.1f} | {s('automatic')} | {s('best')} |",
          f"| LLM calls per pair | {sum(len(r['tries']) for r in R) / n:.1f} | 0 | 0 | |",
          f"| Seconds per pair | {s('llm_seconds') / n:.2f} | | {s('automatic_seconds') / n:.2f} | |", "",
          f"LLM seconds count only the time spent waiting for replies, not the pauses between requests for Groq's limits. Replies that could not be used: {sum(t['result'] == 'not usable' for r in R for t in r['tries'])}.", "",
          "| Pair | What happened | Pause points kept | Automatic | Best possible |", "|---|---|---|---|---|"]
    return "\n".join(L + [f"| {' + '.join(r['pair'])} | {', then '.join(t['result'] for t in r['tries'])} | {'none safe' if r['kept'] is None else r['kept']} | {r['automatic']} | {r['best']} |" for r in R]) + "\n"

def main(argv=None):
    a = argparse.ArgumentParser(description="LLM repair of unsafe skill pairs")
    a.add_argument("--model", default="openai/gpt-oss-20b"); a.add_argument("--host", default="https://api.groq.com/openai/v1")
    a.add_argument("--pairs", type=int, default=99, help="how many pairs to run"); a.add_argument("--tries", type=int, default=3)
    a.add_argument("--feedback", choices=("failure", "verdict"), default="failure"); a.add_argument("--delay", type=float, default=25, help="seconds between requests (free Groq limits)")
    a.add_argument("--out", default="llm_results"); a = a.parse_args(argv)
    if a.tries < 1 or a.pairs < 1: sys.exit("--tries and --pairs must be at least 1.")
    ask = Groq(a.model, a.host, a.delay)
    # The pairs the checker itself finds safe one after the other but unsafe when they overlap.
    overlap_only = (p for p in itertools.combinations(P, 2) if explore([P[k] for k in p], [everywhere(P[k]) for k in p], first_only=True)[0] and not check(p, [[], []]))
    todo = list(itertools.islice(overlap_only, a.pairs))
    d = dict(model=a.model, started=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), tries=a.tries, feedback=a.feedback, pairs_planned=len(todo), stopped=None, requests=0, tokens=0, pairs=[])
    for i, p in enumerate(todo, 1):
        t0 = ask.seconds
        try: log = repair(p, ask, a.tries, a.feedback)
        except Stop as e: d["stopped"] = str(e)
        else: d["pairs"].append(dict(pair=p, prompt=prompt(p), tries=log, kept=best_safe(log), llm_seconds=round(ask.seconds - t0, 3), **references(p, a.tries))); print(f"{i}/{len(todo)} {' + '.join(p)}: {', then '.join(t['result'] for t in log)}", flush=True)
        d.update(requests=ask.requests, tokens=ask.tokens)
        pathlib.Path(a.out + ".json").write_text(json.dumps(d, indent=1)); pathlib.Path(a.out + ".md").write_text(summary(d))
        if d["stopped"]: break
    print("\n" + summary(d)); return 1 if d["stopped"] else 0

if __name__ == "__main__": sys.exit(main())
