# Safe Alone, Unsafe Together

Robot skills that are each safe alone can break a safety rule when they run together. This repo finds those failures in simplified ground-robot simulations, and tests what a language model can and can't add. Nothing here has run on a physical robot.

## 1. Ten skills, every timing (`ten_skills/`)
Ten skills share one robot and must keep four safety rules written in linear temporal logic. A checker tries every order in which their steps can overlap.

- All 10 skills are safe alone.
- Of 45 pairs, 22 are safe, 22 are unsafe only when they overlap, and 1 is unsafe even one after the other.
- NuSMV, a separate model checker, agrees on every rule for all 45 pairs.
- Fixed priority between velocity commands makes only 2 of the 23 unsafe pairs safe.
- Choosing where each skill may pause for the other fixes all 22 overlap pairs.

**Example:** one skill turns the camera to look behind. Another checks the camera, sees nothing in the way, and drives forward into something it can't see.

## 2. An LLM proposes repairs, the checker decides (`ten_skills/llm_repair.py`)
For each of the 22 pairs, an LLM chooses the pause points. The checker tries every timing. If the answer is unsafe, the LLM gets the failure and tries again. If it is safe, the LLM tries to keep more pause points. The LLM never decides what is safe.

The results are compared with random guessing and with an automatic repair that uses no LLM, on safety, pause points kept, number of calls and time.

**Results: not run yet.** <!-- After a full run, replace this line with the table at the top of llm_results.md, including the model name and date. -->

## 3. One pair in detail (`src/robot_verification/`)
A smaller model of driving while another skill turns the camera and an obstacle appears. With the robot and camera both facing north, 5 of 12 step orders end in a collision. Checking the camera direction again just before moving brings that to 0 of 12. `docs/index.html` is an interactive version.

## 4. LLM navigation pilot (`experiments/`)
Three planners drive to a charger on a grid with 12 obstacles: five scenarios, one run each, Llama 3.1 8B running locally in Ollama.

| Planner | Reached the goal | Average time per run |
|---|---|---|
| LLM only (30-decision limit) | 0 of 5 | 144.6 s |
| BFS path planner only | 5 of 5 | under 0.01 s |
| Hybrid | 5 of 5 | 105.6 s |

**How to read this**
- In the hybrid, BFS works out each move and the prompt tells the LLM what it is. If the LLM answers differently, the BFS move is used. The hybrid therefore reaches the goal whatever the LLM says.
- The LLM matched the given move in 81 of 98 decisions. That measures following an instruction, not planning.
- After a turn, the robot must INSPECT before it can move, and the LLM-only prompt doesn't say so. This may explain part of the 0 of 5.
- These results show no benefit from the LLM over BFS.
- `evaluate_navigation.py` now calls `openai/gpt-oss-20b` on Groq, so running it again will not reproduce the Llama numbers.

## 5. One call per route (`experiments/evaluate_route_llm.py`)
The pilot asks the LLM about every move. Here it plans the whole route in one call, and ordinary code handles the turns, camera checks and moves. The safety check from part 3 approves each move. If the route is broken, the LLM is told where and tries again, up to 3 calls. It is never shown the BFS route. BFS and a "right, then up" rule with no planning run on the same scenarios.

**Results: not run yet.** <!-- After a run, replace this line with the table in results/route_llm.md, including the model name and date. -->

The pilot used Llama on a local computer and this uses a different model on Groq, so a drop in seconds can't be credited to the design alone. The number of calls can.

## Run
Python 3.10+.
```
pip install pytest
PYTHONPATH=src python -m pytest -q
PYTHONPATH=src python -m robot_verification.run_experiment results/verification.json
cd ten_skills && python run.py
```
The LLM parts need a Groq key in the `GROQ_API_KEY` environment variable or a GitHub Actions secret with that name. Never put the key in a file. To run part 2 on GitHub: **Actions > LLM skill repair (Groq) > Run workflow**. For part 5, choose **LLM route planner (Groq)**.

## Related work
Part 1 builds on VASO, *Formally Verifiable Self-Evolving Skills for Physical AI Agents* ([arXiv 2606.05395](https://arxiv.org/abs/2606.05395)), which verifies skills one at a time and names interacting skills as future work.

`ten_skills/` and `experiments/evaluate_route_llm.py` were built with help from an AI assistant (Claude).
