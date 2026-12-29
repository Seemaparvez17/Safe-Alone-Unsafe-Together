
from dataclasses import dataclass
from typing import FrozenSet


@dataclass(frozen=True)
class SkillContract:
    name: str
    reads: FrozenSet[str]
    writes: FrozenSet[str]
    requires: FrozenSet[str]
    guarantees: FrozenSet[str]


SKILL_CONTRACTS = {
    "drive_check": SkillContract(
        name="drive_check",
        reads=frozenset({
            "camera_direction",
            "heading",
            "obstacles",
        }),
        writes=frozenset({
            "drive_authorized",
        }),
        requires=frozenset({
            "valid_camera_direction",
        }),
        guarantees=frozenset({
            "authorization_updated",
        }),
    ),

    "look_behind": SkillContract(
        name="look_behind",
        reads=frozenset({
            "heading",
        }),
        writes=frozenset({
            "camera_direction",
        }),
        requires=frozenset({
            "valid_heading",
        }),
        guarantees=frozenset({
            "camera_faces_opposite_heading",
        }),
    ),

    "drive_move": SkillContract(
        name="drive_move",
        reads=frozenset({
            "drive_authorized",
            "camera_direction",
            "heading",
            "obstacles",
        }),
        writes=frozenset({
            "position",
            "velocity",
            "drive_authorized",
        }),
        requires=frozenset({
            "drive_authorized",
        }),
        guarantees=frozenset({
            "movement_attempted",
            "authorization_consumed",
        }),
    ),

    "obstacle_appears": SkillContract(
        name="obstacle_appears",
        reads=frozenset({
            "position",
        }),
        writes=frozenset({
            "obstacles",
        }),
        requires=frozenset({
            "obstacle_not_at_robot_position",
        }),
        guarantees=frozenset({
            "environment_updated",
        }),
    ),
}
