
from dataclasses import dataclass
from itertools import permutations
from typing import Callable, Tuple

from robot_verification.model import RobotState
from robot_verification.environment import is_safe

from robot_verification.actions import (
    drive_check_action,
    drive_move_action,
    guarded_drive_move_action,
    look_behind_action,
    obstacle_appears_action,
)


@dataclass(frozen=True)
class ScheduleResult:
    safe: bool
    schedule: Tuple[str, ...]
    trace: Tuple[RobotState, ...]
    failed_action: str = ""


def explore_interleavings(
    initial_state: RobotState,
    obstacle_position: tuple[int, int],
    use_repair: bool = False,
):
    move_action: Callable = (
        guarded_drive_move_action
        if use_repair
        else drive_move_action
    )

    actions = {
        "drive_check": drive_check_action,
        "drive_move": move_action,
        "look_behind": look_behind_action,
        "obstacle_appears": lambda state: obstacle_appears_action(
            state, obstacle_position
        ),
    }

    results = []

    for schedule in permutations(actions.keys()):

        if schedule.index("drive_check") > schedule.index("drive_move"):
            continue

        current_state = initial_state
        trace = [current_state]
        failed_action = ""

        for action_name in schedule:
            current_state = actions[action_name](current_state)
            trace.append(current_state)

            if not is_safe(current_state):
                failed_action = action_name
                break

        results.append(
            ScheduleResult(
                safe=not bool(failed_action),
                schedule=schedule,
                trace=tuple(trace),
                failed_action=failed_action,
            )
        )

    return results
