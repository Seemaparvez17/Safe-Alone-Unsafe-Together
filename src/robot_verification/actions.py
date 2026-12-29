
from dataclasses import replace

from robot_verification.model import RobotState
from robot_verification.skills import camera_detects_obstacle
from robot_verification.movement import move_forward


def drive_check_action(state: RobotState) -> RobotState:
    """Checks the camera view and cache the movement decision."""
    authorized = not camera_detects_obstacle(state)

    return replace(
        state,
        drive_authorized=authorized,
    )


def look_behind_action(state: RobotState) -> RobotState:
    """Turns the camera behind the robot."""
    directions = {
        "N": "S",
        "S": "N",
        "E": "W",
        "W": "E",
    }

    return replace(
        state,
        camera_direction=directions[state.heading],
    )


def drive_move_action(state: RobotState) -> RobotState:
    """Moves using the previously cached safety decision."""
    if not state.drive_authorized:
        return replace(state, velocity=0)

    moved_state = move_forward(state)

    return replace(
        moved_state,
        drive_authorized=False,
    )
