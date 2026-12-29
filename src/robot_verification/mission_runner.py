from dataclasses import dataclass
from typing import Tuple

from robot_verification.model import RobotState
from robot_verification.llm_planner import OllamaPlanner, ActionProposal
from robot_verification.autonomy import (
    ActionExecutionResult,
    execute_proposal,
)


@dataclass(frozen=True)
class MissionStep:
    step_number: int
    proposal: ActionProposal
    execution: ActionExecutionResult


@dataclass(frozen=True)
class MissionResult:
    completed: bool
    final_state: RobotState
    steps: Tuple[MissionStep, ...]
    message: str


def run_autonomous_mission(
    initial_state: RobotState,
    mission: str,
    max_steps: int = 20,
    planner: OllamaPlanner = None,
) -> MissionResult:

    if max_steps < 1:
        raise ValueError("max_steps must be at least 1.")

    if planner is None:
        planner = OllamaPlanner(model="llama3.1:8b")

    state = initial_state
    history = []
    feedback = ""

    for step_number in range(1, max_steps + 1):

        planning_context = mission

        if feedback:
            planning_context += (
                "\n\nLatest execution feedback:\n" + feedback
            )

        proposal = planner.propose_action(
            state,
            planning_context,
        )

        execution = execute_proposal(
            state,
            proposal.action,
            proposal.reason,
        )

        history.append(
            MissionStep(
                step_number=step_number,
                proposal=proposal,
                execution=execution,
            )
        )

        print(f"\nStep {step_number}")
        print("Proposed:", proposal.action)
        print("Approved:", execution.approved)
        print("Executed:", execution.executed)
        print("Feedback:", execution.reason)
        print(
            "Position:",
            (execution.state.x, execution.state.y),
        )
        print("Heading:", execution.state.heading)

        if execution.executed:
            state = execution.state

        if (state.x, state.y) == state.charger_position:
            return MissionResult(
                completed=True,
                final_state=state,
                steps=tuple(history),
                message="Charging station reached.",
            )

        if proposal.action == "STOP" and execution.executed:
            return MissionResult(
                completed=False,
                final_state=state,
                steps=tuple(history),
                message="Robot stopped before reaching the destination.",
            )

        if execution.approved and execution.action == "INSPECT":
            feedback = (
                "The robot inspected its surroundings. "
                + execution.reason
            )
        elif not execution.executed:
            feedback = (
                "Your previous action was not executed. "
                "Reason: " + execution.reason
                + " Propose a different safe action."
            )
        else:
            feedback = (
                "Previous action executed successfully. "
                f"Current position: ({state.x}, {state.y}). "
                f"Current heading: {state.heading}."
            )

    return MissionResult(
        completed=False,
        final_state=state,
        steps=tuple(history),
        message="Maximum planning steps reached.",
    )
