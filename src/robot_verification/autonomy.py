from dataclasses import dataclass, replace
from typing import Optional

from robot_verification.model import RobotState
from robot_verification.movement import (
    DIRECTIONS,
    rotate_camera,
    stop_robot,
    turn_robot,
)
from robot_verification.skills import camera_detects_obstacle
from robot_verification.actions import (
    drive_check_action,
    guarded_drive_move_action,
)
from robot_verification.environment import inside_work_area
from robot_verification.verification import (
    VerificationResult,
    verify_sequence,
)


DIRECTION_ORDER = ["N", "E", "S", "W"]


@dataclass(frozen=True)
class ActionExecutionResult:
    approved: bool
    executed: bool
    action: str
    reason: str
    state: RobotState
    verification: Optional[VerificationResult] = None
    obstacle_detected: Optional[bool] = None


def execute_proposal(
    state: RobotState,
    action: str,
    reason: str = "",
) -> ActionExecutionResult:

    action = action.strip().upper()

    if action == "MOVE_FORWARD":

        if state.camera_direction != state.heading:
            return ActionExecutionResult(
                False, False, action,
                "Camera is not aligned with travel direction.",
                state,
            )

        dx, dy = DIRECTIONS[state.heading]

        next_state = replace(
            state,
            x=state.x + dx,
            y=state.y + dy,
        )

        if not inside_work_area(next_state):
            return ActionExecutionResult(
                False, False, action,
                "Movement would leave the work area.",
                state,
            )

        if camera_detects_obstacle(state):
            return ActionExecutionResult(
                False, False, action,
                "Obstacle detected in the direction of travel.",
                state,
                obstacle_detected=True,
            )

        verification = verify_sequence(
            state,
            (
                drive_check_action,
                guarded_drive_move_action,
            ),
        )

        if not verification.safe:
            return ActionExecutionResult(
                False, False, action,
                "Verification engine rejected movement.",
                state,
                verification,
            )

        return ActionExecutionResult(
            True, True, action,
            reason or "Movement verified and executed.",
            verification.trace[-1],
            verification,
            obstacle_detected=False,
        )

    elif action == "TURN_LEFT":
        index = DIRECTION_ORDER.index(state.heading)
        new_heading = DIRECTION_ORDER[(index - 1) % 4]
        skill = lambda current: turn_robot(current, new_heading)

    elif action == "TURN_RIGHT":
        index = DIRECTION_ORDER.index(state.heading)
        new_heading = DIRECTION_ORDER[(index + 1) % 4]
        skill = lambda current: turn_robot(current, new_heading)

    elif action == "INSPECT":
        skill = lambda current: rotate_camera(
            current,
            current.heading,
        )

    elif action == "STOP":
        skill = stop_robot

    else:
        return ActionExecutionResult(
            False, False, action,
            "Unknown or unsupported action.",
            state,
        )

    verification = verify_sequence(state, (skill,))

    if not verification.safe:
        return ActionExecutionResult(
            False, False, action,
            "Verification engine rejected the action.",
            state,
            verification,
        )

    final_state = verification.trace[-1]

    if action == "INSPECT":
        detected = camera_detects_obstacle(final_state)

        observation = (
            "Obstacle detected in the camera direction."
            if detected
            else "No obstacle detected in the camera direction."
        )

        return ActionExecutionResult(
            True,
            True,
            action,
            observation,
            final_state,
            verification,
            obstacle_detected=detected,
        )

    return ActionExecutionResult(
        True,
        True,
        action,
        reason or "Action verified and executed.",
        final_state,
        verification,
    )
