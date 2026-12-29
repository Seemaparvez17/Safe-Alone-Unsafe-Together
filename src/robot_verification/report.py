
import json
from pathlib import Path

from robot_verification.scheduler import ScheduleResult


def serialize_state(state):
    return {
        "position": [state.x, state.y],
        "heading": state.heading,
        "camera_direction": state.camera_direction,
        "velocity": state.velocity,
        "battery": state.battery,
        "obstacles": [
            list(position)
            for position in sorted(state.obstacles)
        ],
        "drive_authorized": state.drive_authorized,
    }


def build_report(results):
    safe_results = [
        result for result in results if result.safe
    ]

    unsafe_results = [
        result for result in results if not result.safe
    ]

    counterexamples = []

    for result in unsafe_results:
        counterexamples.append({
            "schedule": list(result.schedule),
            "failed_action": result.failed_action,
            "trace": [
                serialize_state(state)
                for state in result.trace
            ],
        })

    return {
        "experiment": "Ground Robot Skill Interleaving",
        "total_schedules": len(results),
        "safe_schedules": len(safe_results),
        "unsafe_schedules": len(unsafe_results),
        "counterexamples": counterexamples,
    }


def save_report(results, output_path):
    report = build_report(results)

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    return path
