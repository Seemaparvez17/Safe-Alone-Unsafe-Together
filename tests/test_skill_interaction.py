
from robot_verification.model import RobotState
from robot_verification.environment import is_safe
from robot_verification.skills import (
    drive_skill,
    look_behind_skill,
)


def test_drive_skill_is_safe_alone():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
        obstacles=frozenset({(2, 3)}),
    )

    result = drive_skill(state)

    assert (result.x, result.y) == (2, 2)
    assert is_safe(result)


def test_look_behind_skill_is_safe_alone():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    result = look_behind_skill(state)

    assert result.camera_direction == "S"
    assert (result.x, result.y) == (2, 2)
    assert is_safe(result)


def test_combined_skills_can_create_collision():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
        obstacles=frozenset({(2, 3)}),
    )

    after_looking = look_behind_skill(state)
    after_driving = drive_skill(after_looking)

    assert (after_driving.x, after_driving.y) == (2, 3)
    assert not is_safe(after_driving)
