
from robot_verification.model import RobotState

from robot_verification.actions import (
    drive_check_action,
    guarded_drive_move_action,
    look_behind_action,
    obstacle_appears_action,
)

from robot_verification.environment import is_safe


def make_initial_state():
    return RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )


def test_repair_stops_when_camera_is_misaligned():
    state = make_initial_state()

    checked = drive_check_action(state)
    camera_changed = look_behind_action(checked)

    result = guarded_drive_move_action(camera_changed)

    assert (result.x, result.y) == (2, 2)
    assert result.velocity == 0
    assert is_safe(result)


def test_repair_stops_when_obstacle_appears():
    state = make_initial_state()

    checked = drive_check_action(state)

    obstacle_added = obstacle_appears_action(
        checked,
        (2, 3),
    )

    result = guarded_drive_move_action(obstacle_added)

    assert (result.x, result.y) == (2, 2)
    assert result.velocity == 0
    assert is_safe(result)


def test_repair_allows_clear_aligned_movement():
    state = make_initial_state()

    checked = drive_check_action(state)

    result = guarded_drive_move_action(checked)

    assert (result.x, result.y) == (2, 3)
    assert result.velocity == 1
    assert is_safe(result)
