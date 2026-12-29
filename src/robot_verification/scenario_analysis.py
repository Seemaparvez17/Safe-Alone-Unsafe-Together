
from itertools import product

from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings


DIRECTIONS = {
    "N": (0, 1),
    "E": (1, 0),
    "S": (0, -1),
    "W": (-1, 0),
}


def run_scenario_analysis():
    results = []

    for heading, camera_direction in product(
        DIRECTIONS,
        DIRECTIONS,
    ):
        dx, dy = DIRECTIONS[heading]

        initial_state = RobotState(
            x=5,
            y=5,
            heading=heading,
            camera_direction=camera_direction,
        )

        obstacle_position = (
            5 + dx,
            5 + dy,
        )

        baseline = explore_interleavings(
            initial_state,
            obstacle_position,
            use_repair=False,
        )

        repaired = explore_interleavings(
            initial_state,
            obstacle_position,
            use_repair=True,
        )

        results.append({
            "heading": heading,
            "camera_direction": camera_direction,
            "baseline_total": len(baseline),
            "baseline_unsafe": sum(
                not result.safe for result in baseline
            ),
            "repaired_total": len(repaired),
            "repaired_unsafe": sum(
                not result.safe for result in repaired
            ),
        })

    return results
