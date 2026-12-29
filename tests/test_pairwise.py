
from robot_verification.model import RobotState
from robot_verification.skills import (
    drive_skill,
    look_behind_skill,
)
from robot_verification.pairwise import analyze_skill_pairs


def test_pairwise_analysis_finds_order_dependent_pair():

    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
        obstacles=frozenset({(2, 3)}),
    )

    skills = {
        "drive": drive_skill,
        "look_behind": look_behind_skill,
    }

    records = analyze_skill_pairs(state, skills)

    assert len(records) == 1
    assert records[0].classification == "ORDER_DEPENDENT"


def test_pairwise_analysis_checks_every_unique_pair():

    state = RobotState(x=2, y=2)

    skills = {
        "drive": drive_skill,
        "look_behind": look_behind_skill,
        "another_drive": drive_skill,
    }

    records = analyze_skill_pairs(state, skills)

    assert len(records) == 3
