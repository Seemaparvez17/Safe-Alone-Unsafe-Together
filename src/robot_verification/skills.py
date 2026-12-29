
from dataclasses import replace

from robot_verification.model import RobotState
from robot_verification.movement import move_forward


DIRECTIONS = {
    "N": (0, 1),
    "E": (1, 0),
    "S": (0, -1),
    "W": (-1, 0),
}

OPPOSITE = {
    "N": "S",
    "S": "N",
    "E": "W",
    "W": "E",
}


def look_behind_skill(state: RobotState) -> RobotState:
    """Rotates the camera opposite to the robot's heading."""
    return replace(
        state,
        camera_direction=OPPOSITE[state.heading],
    )


def camera_detects_obstacle(state: RobotState) -> bool:
    """Checks the grid cell immediately in front of the camera."""
    dx, dy = DIRECTIONS[state.camera_direction]

    camera_target = (
        state.x + dx,
        state.y + dy,
    )

    return camera_target in state.obstacles


def drive_skill(state: RobotState) -> RobotState:
    """Drives forward only if the camera reports a clear path."""
    if camera_detects_obstacle(state):
        return replace(state, velocity=0)

    return move_forward(state)
