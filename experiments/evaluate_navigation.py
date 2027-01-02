import argparse
import json
import random
import time
from pathlib import Path

from robot_verification.model import RobotState
from robot_verification.path_planner import find_path
from robot_verification.llm_planner import OllamaPlanner
from robot_verification.mission_runner import run_autonomous_mission
from robot_verification.route_mission_runner import (
    run_route_mission,
    required_action,
)
from robot_verification.autonomy import execute_proposal


START = (2, 2)
GOAL = (8, 8)
WORK_AREA = (0, 10, 0, 10)
OBSTACLE_COUNT = 12
SEED = 42


def generate_scenarios(count=50, seed=SEED):
    rng = random.Random(seed)

    candidates = [
        (x, y)
        for x in range(1, 10)
        for y in range(1, 10)
        if (x, y) not in {START, GOAL}
    ]

    scenarios = []
    seen = set()

    while len(scenarios) < count:
        obstacles = frozenset(
            rng.sample(candidates, OBSTACLE_COUNT)
        )

        if obstacles in seen:
            continue

        state = RobotState(
            x=START[0],
            y=START[1],
            heading="N",
            camera_direction="N",
            battery=80,
            obstacles=obstacles,
            work_area=WORK_AREA,
            charger_position=GOAL,
        )

        path = find_path(state, GOAL)

        if path is None:
            continue

        seen.add(obstacles)

        scenarios.append({
            "scenario_id": len(scenarios) + 1,
            "state": state,
            "shortest_path_length": len(path),
        })

    return scenarios


def run_bfs_only(initial_state, max_steps=100):
    state = initial_state
    decisions = 0
    rejected = 0

    while (state.x, state.y) != GOAL and decisions < max_steps:
        path = find_path(state, GOAL)

        if path is None or not path:
            break

        action = required_action(state, path[0])
        result = execute_proposal(state, action)

        decisions += 1

        if not result.executed:
            rejected += 1
            break

        state = result.state

    completed = (state.x, state.y) == GOAL

    return {
        "completed": completed,
        "final_position": [state.x, state.y],
        "decisions": decisions,
        "rejected_actions": rejected,
        "fallbacks": 0,
        "llm_agreements": None,
    }


def run_llm_only(initial_state, planner, max_steps=30):
    result = run_autonomous_mission(
        initial_state=initial_state,
        mission=(
            f"Navigate to the charging station at {GOAL}. "
            "Avoid all known obstacles and stay within the work area."
        ),
        max_steps=max_steps,
        planner=planner,
    )

    rejected = sum(
        not step.execution.executed
        for step in result.steps
    )

    return {
        "completed": result.completed,
        "final_position": [
            result.final_state.x,
            result.final_state.y,
        ],
        "decisions": len(result.steps),
        "rejected_actions": rejected,
        "fallbacks": 0,
        "llm_agreements": None,
    }


def run_hybrid(initial_state, planner, max_steps=100):
    result = run_route_mission(
        initial_state=initial_state,
        mission=(
            f"Navigate to the charging station at {GOAL}, "
            "avoiding all known obstacles."
        ),
        max_steps=max_steps,
        planner=planner,
    )

    return {
        "completed": result.completed,
        "final_position": [
            result.final_state.x,
            result.final_state.y,
        ],
        "decisions": len(result.steps),
        "rejected_actions": sum(
            not step.executed for step in result.steps
        ),
        "fallbacks": sum(
            step.fallback_used for step in result.steps
        ),
        "llm_agreements": sum(
            step.llm_agreed for step in result.steps
        ),
    }


def summarize(results):
    summary = {}

    for approach in ("llm_only", "bfs_only", "hybrid"):
        runs = [
            row[approach]
            for row in results
            if row[approach].get("error") is None
        ]

        completed = sum(run["completed"] for run in runs)
        total = len(runs)

        summary[approach] = {
            "scenarios": len(results),
            "errors": len(results) - total,
            "runs": total,
            "completed": completed,
            "failed": total - completed,
            "completion_rate_percent": (
                round(100 * completed / total, 2)
                if total else None
            ),
            "average_decisions": (
                round(
                    sum(run["decisions"] for run in runs) / total,
                    2,
                )
                if total else None
            ),
            "total_rejected_actions": sum(
                run["rejected_actions"] for run in runs
            ),
            "total_fallbacks": sum(
                run["fallbacks"] for run in runs
            ),
        }

        if approach == "hybrid":
            agreements = sum(
                run["llm_agreements"] or 0 for run in runs
            )
            decisions = sum(run["decisions"] for run in runs)

            summary[approach]["llm_agreements"] = agreements
            summary[approach]["llm_agreement_rate_percent"] = (
                round(100 * agreements / decisions, 2)
                if decisions else None
            )

    return summary


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenarios",
        type=int,
        default=50,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=SEED,
    )

    parser.add_argument(
        "--output",
        default="results/navigation_evaluation.json",
    )

    args = parser.parse_args()

    if args.scenarios < 1:
        raise ValueError("Scenario count must be positive.")

    scenarios = generate_scenarios(
        count=args.scenarios,
        seed=args.seed,
    )

    planner = OllamaPlanner(model="openai/gpt-oss-20b")

    results = []

    print(f"Evaluating {len(scenarios)} scenarios.")
    print(f"Random seed: {args.seed}")
    print(f"Start: {START}, Goal: {GOAL}")
    print(f"Obstacles per scenario: {OBSTACLE_COUNT}")

    for scenario in scenarios:
        scenario_id = scenario["scenario_id"]
        state = scenario["state"]

        print(
            f"\nScenario {scenario_id}/{len(scenarios)}"
        )

        row = {
            "scenario_id": scenario_id,
            "obstacles": sorted(state.obstacles),
            "shortest_path_length": scenario[
                "shortest_path_length"
            ],
        }

        approaches = (
            ("llm_only", lambda: run_llm_only(state, planner)),
            ("bfs_only", lambda: run_bfs_only(state)),
            ("hybrid", lambda: run_hybrid(state, planner)),
        )

        for name, run_function in approaches:
            started = time.time()

            try:
                run_result = run_function()
                run_result["error"] = None
            except Exception as exc:
                run_result = {
                    "completed": False,
                    "final_position": None,
                    "decisions": 0,
                    "rejected_actions": 0,
                    "fallbacks": 0,
                    "llm_agreements": None,
                    "error": str(exc),
                }

            run_result["runtime_seconds"] = round(
                time.time() - started, 2
            )

            row[name] = run_result

            print(
                f"  {name}: "
                f"completed={run_result['completed']}, "
                f"decisions={run_result['decisions']}, "
                f"runtime={run_result['runtime_seconds']}s"
            )

            if run_result["error"]:
                print(f"  {name} ERROR: {run_result['error'][:500]}")

        results.append(row)

    report = {
        "experiment": "Ground Robot Navigation Evaluation",
        "seed": args.seed,
        "scenario_count": len(scenarios),
        "start": START,
        "goal": GOAL,
        "obstacle_count_per_scenario": OBSTACLE_COUNT,
        "models": {
            "llm": "openai/gpt-oss-20b",
        },
        "approaches": [
            "llm_only",
            "bfs_only",
            "hybrid",
        ],
        "summary": summarize(results),
        "individual_results": results,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n EVALUATION SUMMARY ")
    print(json.dumps(report["summary"], indent=2))
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()
