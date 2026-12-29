
import argparse
from pathlib import Path

from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings
from robot_verification.report import build_report, save_report


def run_experiment(output_path):
    # Defines the initial robot configuration.
    initial_state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    # Places an obstacle one cell ahead of the robot.
    obstacle_position = (2, 3)

    # Explores all valid action schedules.
    results = explore_interleavings(
        initial_state,
        obstacle_position,
    )

    # Generates and saves the verification report.
    report = build_report(results)
    saved_path = save_report(results, output_path)

    print("\nGROUND ROBOT VERIFICATION RESULTS")
    print(f"Schedules explored: {report['total_schedules']}")
    print(f"Safe schedules: {report['safe_schedules']}")
    print(f"Unsafe schedules: {report['unsafe_schedules']}")
    print(f"Counterexamples: {len(report['counterexamples'])}")
    print(f"Report saved to: {saved_path}")

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Run ground robot skill verification."
    )

    parser.add_argument(
        "output",
        default="results/verification.json",
        help="Path for the JSON verification report.",
    )

    args = parser.parse_args()
    run_experiment(Path(args.output))


if __name__ == "__main__":
    main()
