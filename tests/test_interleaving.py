
from robot_verification.model import RobotState
from robot_verification.environment import is_safe
from robot_verification.actions import (
    drive_check_action,
    drive_move_action,
    look_behind_action,
)


def test_interleaved_skills_can_invalidate_safety_check():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="E",
        obstacles=frozenset({(2, 3)}),
    )

    # Driving skill checks the camera's east-facing view.
    checked = drive_check_action(state)
    assert checked.drive_authorized

    # Another skill changes the shared camera resource.
    camera_changed = look_behind_action(checked)
    assert camera_changed.camera_direction == "S"

    # Driving resumes using its earlier authorization.
    result = drive_move_action(camera_changed)

    assert (result.x, result.y) == (2, 3)
    assert not is_safe(result)


def test_denied_drive_permission_prevents_movement():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
        obstacles=frozenset({(2, 3)}),
    )

    checked = drive_check_action(state)
    result = drive_move_action(checked)

    assert (result.x, result.y) == (2, 2)
    assert is_safe(result)
