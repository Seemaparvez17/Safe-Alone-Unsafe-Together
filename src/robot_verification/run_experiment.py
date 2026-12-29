
import argparse
import json
from pathlib import Path

from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings
from robot_verification.report import build_report
from robot_verification.scenario_analysis import run_scenario_analysis
from robot_verification.visualization import save_scenario_chart


def run_experiment(output_path):
    # Initial ground robot state
    initial_state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    obstacle_position = (2, 3)

    # Runs baseline experiment
    baseline_results = explore_interleavings(
        initial_state,
        obstacle_position,
        use_repair=False,
    )

    # Runs repaired experiment
    repaired_results = explore_interleavings(
        initial_state,
        obstacle_position,
        use_repair=True,
    )

    baseline = build_report(baseline_results)
    repaired = build_report(repaired_results)

    # Analyzes all 16 heading and camera configurations
    scenarios = run_scenario_analysis()

    scenario_summary = {
        "configurations_tested": len(scenarios),
        "schedules_per_configuration": 12,
        "baseline_total_schedules": sum(
            item["baseline_total"] for item in scenarios
        ),
        "baseline_unsafe_schedules": sum(
            item["baseline_unsafe"] for item in scenarios
        ),
        "baseline_safe_schedules": sum(
            item["baseline_total"] - item["baseline_unsafe"]
            for item in scenarios
        ),
        "repaired_total_schedules": sum(
            item["repaired_total"] for item in scenarios
        ),
        "repaired_unsafe_schedules": sum(
            item["repaired_unsafe"] for item in scenarios
        ),
        "repaired_safe_schedules": sum(
            item["repaired_total"] - item["repaired_unsafe"]
            for item in scenarios
        ),
        "per_configuration": scenarios,
    }

    # Generates the SVG comparison chart
    output_path = Path(output_path)
    chart_path = output_path.parent / "scenario_comparison.svg"

    save_scenario_chart(scenarios, chart_path)

    # Builds complete experiment report
    comparison = {
        "experiment": "Ground Robot Skill Interleaving",
        "baseline": baseline,
        "repaired": repaired,
        "scenario_analysis": scenario_summary,
        "comparison": {
            "baseline_unsafe": baseline["unsafe_schedules"],
            "repaired_unsafe": repaired["unsafe_schedules"],
            "baseline_safe": baseline["safe_schedules"],
            "repaired_safe": repaired["safe_schedules"],
        },
    }

    # Save JSON report
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(comparison, file, indent=2)

    # Print experiment summary
    print("\nGround Robot Skill Interleaving")
   

    print(
        f"Baseline: {baseline['unsafe_schedules']} unsafe / "
        f"{baseline['total_schedules']} schedules"
    )

    print(
        f"Repaired: {repaired['unsafe_schedules']} unsafe / "
        f"{repaired['total_schedules']} schedules"
    )

    print("\n16-Configuration Scenario Analysis")
  

    print(f"Configurations: {scenario_summary['configurations_tested']}")

    print(
        f"Baseline: {scenario_summary['baseline_unsafe_schedules']} "
        f"unsafe / {scenario_summary['baseline_total_schedules']} schedules"
    )

    print(
        f"Repaired: {scenario_summary['repaired_unsafe_schedules']} "
        f"unsafe / {scenario_summary['repaired_total_schedules']} schedules"
    )

    print(f"\nJSON report saved to: {output_path}")
    print(f"SVG chart saved to: {chart_path}")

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
