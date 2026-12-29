
from dataclasses import replace

from robot_verification.model import RobotState


DIRECTIONS = {
    "N": (0, 1),
    "E": (1, 0),
    "S": (0, -1),
    "W": (-1, 0),
}


def turn_robot(state: RobotState, direction: str) -> RobotState:
    if direction not in DIRECTIONS:
        raise ValueError(f"Invalid direction: {direction}")

    return replace(state, heading=direction)


def move_forward(state: RobotState) -> RobotState:
    if state.heading not in DIRECTIONS:
        raise ValueError("Invalid robot heading")

    dx, dy = DIRECTIONS[state.heading]

    return replace(
        state,
        x=state.x + dx,
        y=state.y + dy,
        velocity=1,
    )


def stop_robot(state: RobotState) -> RobotState:
    return replace(state, velocity=0)


def rotate_camera(
    state: RobotState,
    direction: str,
) -> RobotState:
    if direction not in DIRECTIONS:
        raise ValueError(f"Invalid camera direction: {direction}")

    return replace(state, camera_direction=direction)
