
from dataclasses import dataclass
from itertools import combinations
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
        reads=frozenset({"heading"}),
        writes=frozenset({"camera_direction"}),
        requires=frozenset({"valid_heading"}),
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
        requires=frozenset({"drive_authorized"}),
        guarantees=frozenset({
            "movement_attempted",
            "authorization_consumed",
        }),
    ),

    "obstacle_appears": SkillContract(
        name="obstacle_appears",
        reads=frozenset({"position"}),
        writes=frozenset({"obstacles"}),
        requires=frozenset({
            "obstacle_not_at_robot_position",
        }),
        guarantees=frozenset({"environment_updated"}),
    ),
}


def find_resource_conflicts(contracts):
    """Identifying read-write and write-write conflicts between skills."""

    conflicts = []

    for (_, first), (_, second) in combinations(
        sorted(contracts.items()), 2
    ):
        first_writes_second_reads = first.writes & second.reads
        second_writes_first_reads = second.writes & first.reads
        write_write = first.writes & second.writes

        for resource in sorted(first_writes_second_reads):
            conflicts.append({
                "skill_a": first.name,
                "skill_b": second.name,
                "resource": resource,
                "type": "write_read",
            })

        for resource in sorted(second_writes_first_reads):
            conflicts.append({
                "skill_a": first.name,
                "skill_b": second.name,
                "resource": resource,
                "type": "read_write",
            })

        for resource in sorted(write_write):
            conflicts.append({
                "skill_a": first.name,
                "skill_b": second.name,
                "resource": resource,
                "type": "write_write",
            })

    return conflicts
