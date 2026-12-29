
import argparse
import json
from pathlib import Path

from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings
from robot_verification.report import build_report


def run_experiment(output_path):
    initial_state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    obstacle_position = (2, 3)


    baseline_results = explore_interleavings(
        initial_state,
        obstacle_position,
        use_repair=False,
    )

  
    repaired_results = explore_interleavings(
        initial_state,
        obstacle_position,
        use_repair=True,
    )

    baseline = build_report(baseline_results)
    repaired = build_report(repaired_results)

    comparison = {
        "experiment": "Ground Robot Skill Interleaving",
        "baseline": baseline,
        "repaired": repaired,
        "comparison": {
            "baseline_unsafe": baseline["unsafe_schedules"],
            "repaired_unsafe": repaired["unsafe_schedules"],
            "baseline_safe": baseline["safe_schedules"],
            "repaired_safe": repaired["safe_schedules"],
        },
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(comparison, file, indent=2)

    print("\nBASELINE VS REPAIRED")
    print(
        "Baseline unsafe:",
        baseline["unsafe_schedules"],
    )
    print(
        "Repaired unsafe:",
        repaired["unsafe_schedules"],
    )
    print(
        "Baseline safe:",
        baseline["safe_schedules"],
    )
    print(
        "Repaired safe:",
        repaired["safe_schedules"],
    )
    print("Report saved:", output_path)

    return comparison


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "output",
        nargs="?",
        default="results/verification.json",
    )

    args = parser.parse_args()
    run_experiment(args.output)


if __name__ == "__main__":
    main()
