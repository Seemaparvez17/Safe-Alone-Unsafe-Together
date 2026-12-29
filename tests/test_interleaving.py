
from robot_verification.model import RobotState
from robot_verification.environment import is_safe

from robot_verification.actions import (
    drive_check_action,
    drive_move_action,
    look_behind_action,
    obstacle_appears_action,
)


def make_initial_state():
    return RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )


def test_driving_alone_handles_new_obstacle():
    state = make_initial_state()

    checked = drive_check_action(state)
    obstacle_added = obstacle_appears_action(
        checked, (2, 3)
    )
    result = drive_move_action(obstacle_added)

    assert (result.x, result.y) == (2, 2)
    assert is_safe(result)


def test_look_behind_alone_is_safe():
    state = make_initial_state()

    result = look_behind_action(state)

    assert result.camera_direction == "S"
    assert is_safe(result)


def test_interaction_causes_collision():
    state = make_initial_state()

    checked = drive_check_action(state)
    assert checked.drive_authorized

    camera_changed = look_behind_action(checked)
    assert camera_changed.camera_direction == "S"

    obstacle_added = obstacle_appears_action(
        camera_changed, (2, 3)
    )

    result = drive_move_action(obstacle_added)

    assert (result.x, result.y) == (2, 3)
    assert not is_safe(result)


def test_obstacle_cannot_appear_under_robot():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    result = obstacle_appears_action(state, (2, 2))

    assert result == state
    assert is_safe(result)

