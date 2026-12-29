
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

from robot_verification.model import RobotState
from robot_verification.environment import is_safe


Skill = Callable[[RobotState], RobotState]


@dataclass(frozen=True)
class VerificationResult:
    safe: bool
    skill_order: Tuple[str, ...]
    trace: Tuple[RobotState, ...]
    failed_skill: Optional[str] = None
    failure_state: Optional[RobotState] = None


@dataclass(frozen=True)
class PairVerification:
    first_then_second: VerificationResult
    second_then_first: VerificationResult


def verify_sequence(
    initial_state: RobotState,
    skills: Tuple[Skill, ...],
) -> VerificationResult:

    trace = [initial_state]
    skill_order = tuple(skill.__name__ for skill in skills)

    if not is_safe(initial_state):
        return VerificationResult(
            safe=False,
            skill_order=skill_order,
            trace=tuple(trace),
            failure_state=initial_state,
        )

    current_state = initial_state

    for skill in skills:
        current_state = skill(current_state)
        trace.append(current_state)

        if not is_safe(current_state):
            return VerificationResult(
                safe=False,
                skill_order=skill_order,
                trace=tuple(trace),
                failed_skill=skill.__name__,
                failure_state=current_state,
            )

    return VerificationResult(
        safe=True,
        skill_order=skill_order,
        trace=tuple(trace),
    )


def verify_pair(
    initial_state: RobotState,
    first: Skill,
    second: Skill,
) -> PairVerification:

    first_then_second = verify_sequence(
        initial_state,
        (first, second),
    )

    second_then_first = verify_sequence(
        initial_state,
        (second, first),
    )

    return PairVerification(
        first_then_second=first_then_second,
        second_then_first=second_then_first,
    )
