
from dataclasses import replace

from robot_verification.model import RobotState
from robot_verification.skills import camera_detects_obstacle
from robot_verification.movement import move_forward


def drive_check_action(state: RobotState) -> RobotState:
    """Checks the current camera view."""
    authorized = not camera_detects_obstacle(state)

    return replace(
        state,
        drive_authorized=authorized,
    )


def look_behind_action(state: RobotState) -> RobotState:
    """Rotates camera opposite to robot heading."""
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



def obstacle_appears_action(
    state: RobotState,
    position: tuple[int, int],
) -> RobotState:
    """Add an obstacle only to an unoccupied grid cell."""

    # An obstacle cannot materialize inside the robot.
    if position == (state.x, state.y):
        return state

    return replace(
        state,
        obstacles=state.obstacles | {position},
    )


def drive_move_action(state: RobotState) -> RobotState:
    """Rechecks the current camera before moving."""
    if not state.drive_authorized:
        return replace(state, velocity=0)

    if camera_detects_obstacle(state):
        return replace(
            state,
            velocity=0,
            drive_authorized=False,
        )

    moved_state = move_forward(state)

    return replace(
        moved_state,
        drive_authorized=False,
    )


def guarded_drive_move_action(state: RobotState) -> RobotState:
    """
    Revalidate camera alignment and obstacle clearance
    immediately before movement.
    """

    if not state.drive_authorized:
        return replace(state, velocity=0)

    #Camera must face the direction of travel.
    if state.camera_direction != state.heading:
        return replace(
            state,
            velocity=0,
            drive_authorized=False,
        )

    #Checks the current environment again.
    if camera_detects_obstacle(state):
        return replace(
            state,
            velocity=0,
            drive_authorized=False,
        )

    moved_state = move_forward(state)

    return replace(
        moved_state,
        drive_authorized=False,
    )

