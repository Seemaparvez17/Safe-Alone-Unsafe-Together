
from robot_verification.contracts import SKILL_CONTRACTS


def test_all_four_skills_have_contracts():
    assert set(SKILL_CONTRACTS) == {
        "drive_check",
        "look_behind",
        "drive_move",
        "obstacle_appears",
    }


def test_look_behind_writes_camera_direction():
    contract = SKILL_CONTRACTS["look_behind"]

    assert "camera_direction" in contract.writes
    assert "heading" in contract.reads


def test_drive_move_reads_camera_direction():
    contract = SKILL_CONTRACTS["drive_move"]

    assert "camera_direction" in contract.reads
    assert "position" in contract.writes


def test_look_behind_and_drive_move_share_camera_resource():
    look_contract = SKILL_CONTRACTS["look_behind"]
    drive_contract = SKILL_CONTRACTS["drive_move"]

    shared_resources = (
        look_contract.writes & drive_contract.reads
    )

    assert shared_resources == {"camera_direction"}


def test_obstacle_appears_modifies_obstacles():
    contract = SKILL_CONTRACTS["obstacle_appears"]

    assert "obstacles" in contract.writes
    assert "position" in contract.reads
