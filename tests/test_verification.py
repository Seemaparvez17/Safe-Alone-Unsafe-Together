
from robot_verification.model import RobotState
from robot_verification.skills import (
    drive_skill,
    look_behind_skill,
)
from robot_verification.verification import (
    verify_pair,
    verify_sequence,
)


def make_test_state():
    return RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
        obstacles=frozenset({(2, 3)}),
    )


def test_drive_skill_passes_individually():
    result = verify_sequence(
        make_test_state(),
        (drive_skill,),
    )

    assert result.safe


def test_look_skill_passes_individually():
    result = verify_sequence(
        make_test_state(),
        (look_behind_skill,),
    )

    assert result.safe


def test_verifier_discovers_unsafe_skill_order():
    result = verify_pair(
        make_test_state(),
        look_behind_skill,
        drive_skill,
    )

    assert result.first_then_second.safe is False
    assert result.second_then_first.safe is True

    assert (
        result.first_then_second.failed_skill
        == "drive_skill"
    )


def test_verifier_records_failure_trace():
    result = verify_sequence(
        make_test_state(),
        (look_behind_skill, drive_skill),
    )

    assert not result.safe
    assert len(result.trace) == 3
    assert result.failure_state is not None
    assert result.failure_state.x == 2
    assert result.failure_state.y == 3
