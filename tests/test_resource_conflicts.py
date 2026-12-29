
from robot_verification.contracts import (
    SKILL_CONTRACTS,
    SkillContract,
    find_resource_conflicts,
)


def test_detector_finds_camera_conflicts():
    conflicts = find_resource_conflicts(SKILL_CONTRACTS)

    camera_conflicts = [
        conflict
        for conflict in conflicts
        if conflict["resource"] == "camera_direction"
    ]

    assert len(camera_conflicts) == 2

    detected_pairs = {
        frozenset((item["skill_a"], item["skill_b"]))
        for item in camera_conflicts
    }

    assert detected_pairs == {
        frozenset(("drive_check", "look_behind")),
        frozenset(("drive_move", "look_behind")),
    }


def test_detector_finds_authorization_conflict():
    conflicts = find_resource_conflicts(SKILL_CONTRACTS)

    authorization_conflicts = [
        conflict
        for conflict in conflicts
        if conflict["resource"] == "drive_authorized"
    ]

    assert authorization_conflicts


def test_detector_finds_obstacle_conflicts():
    conflicts = find_resource_conflicts(SKILL_CONTRACTS)

    obstacle_conflicts = [
        conflict
        for conflict in conflicts
        if conflict["resource"] == "obstacles"
    ]

    assert obstacle_conflicts


def test_conflicts_have_required_fields():
    conflicts = find_resource_conflicts(SKILL_CONTRACTS)

    for conflict in conflicts:
        assert "skill_a" in conflict
        assert "skill_b" in conflict
        assert "resource" in conflict
        assert conflict["type"] in {
            "write_read",
            "read_write",
            "write_write",
        }


def test_detector_returns_empty_for_independent_skills():
    independent = {
        "skill_a": SkillContract(
            name="skill_a",
            reads=frozenset({"battery"}),
            writes=frozenset({"temperature"}),
            requires=frozenset(),
            guarantees=frozenset(),
        ),
        "skill_b": SkillContract(
            name="skill_b",
            reads=frozenset({"position"}),
            writes=frozenset({"heading"}),
            requires=frozenset(),
            guarantees=frozenset(),
        ),
    }

    assert find_resource_conflicts(independent) == []
