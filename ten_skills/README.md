# Ten robot skills: safe alone, unsafe together

Ten ground-robot skills, four safety rules in linear temporal logic, and a checker that tries every timing. Three of the skills follow the drive, find-object and bypass-object tasks in VASO (arXiv 2606.05395).

| File | What it does |
|---|---|
| `skills.py` | The ten skills and four rules |
| `check.py` | The Python checker, the NuSMV translation and the automatic repair |
| `run.py` | Checks every skill, pair and group of three. Writes `results.md` and `results.json` |
| `llm_repair.py` | Asks an LLM for a repair and lets the checker judge it. Writes `llm_results.md` and `llm_results.json` |

## Run
Python 3.10+, no packages.
```
cd ten_skills
python3 run.py                     # checker only
python3 run.py /path/to/NuSMV      # with NuSMV as a second opinion (results here used 2.5.4)

export GROQ_API_KEY=...            # never write the key in a file
python3 llm_repair.py --pairs 2    # quick test
python3 llm_repair.py              # all 22 pairs, about 30 minutes on Groq's free limits
```

## How the LLM part works
1. The LLM sees two skills, the rules and the pause points it can choose from. It is not told which answers are safe.
2. It chooses where each skill may be interrupted, and tries to keep as many pause points as it can.
3. The checker tries every timing. If a rule breaks, the LLM gets the shortest failure and tries again.
4. If the answer is safe, the LLM uses its remaining tries to keep more pause points. The best safe answer counts. Each pair gets up to 3 calls.

"Never pause" is always safe for these 22 pairs, so safety alone proves little. The score that matters is how many pause points the safe repairs keep. The results put the LLM next to random guessing, the automatic repair in `check.py` (no LLM) and the best possible answer, with time and number of calls. The automatic repair keeps 54 of the best possible 55, so there is almost no room for an LLM to beat it here. What the test shows is how much of that the LLM can work out from the rules and the failures alone. Every prompt and reply is saved in `llm_results.json`.

To see if the failure itself helps, run again with `--feedback verdict`, which only tells the LLM that its answer was unsafe.

## Limits
- The robot is a simplified model: a grid position, four headings, one camera that faces front or rear, and one speed setting. Nothing ran on a real robot or in a physics simulator.
- The camera is assumed to be right about what is in its view. If no skill sends a command in a cycle, the robot is assumed to stop.
- The skills and rules were written by hand. The LLM only chooses pause points. It doesn't write skills.
- Both checkers follow the same reading of the model, so their agreement rules out coding slips, not modelling mistakes.

Built with help from an AI assistant (Claude).
