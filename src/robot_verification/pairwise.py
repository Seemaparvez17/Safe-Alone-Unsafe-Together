
from dataclasses import dataclass
from itertools import combinations
from typing import Dict

from robot_verification.model import RobotState
from robot_verification.verification import verify_pair, Skill


@dataclass(frozen=True)
class PairwiseRecord:
    first_skill: str
    second_skill: str
    first_then_second_safe: bool
    second_then_first_safe: bool
    classification: str


def analyze_skill_pairs(
    initial_state: RobotState,
    skills: Dict[str, Skill],
):
    records = []

    # Generate every unique pair of skills.
    for (first_name, first_skill), (
        second_name, second_skill
    ) in combinations(skills.items(), 2):

        result = verify_pair(
            initial_state,
            first_skill,
            second_skill,
        )

        forward_safe = result.first_then_second.safe
        reverse_safe = result.second_then_first.safe

        if forward_safe and reverse_safe:
            classification = "SAFE_BOTH_ORDERS"

        elif not forward_safe and not reverse_safe:
            classification = "UNSAFE_BOTH_ORDERS"

        else:
            classification = "ORDER_DEPENDENT"

        records.append(
            PairwiseRecord(
                first_skill=first_name,
                second_skill=second_name,
                first_then_second_safe=forward_safe,
                second_then_first_safe=reverse_safe,
                classification=classification,
            )
        )

    return records
