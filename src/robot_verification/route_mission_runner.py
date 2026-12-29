from dataclasses import dataclass
from typing import Tuple

from robot_verification.model import RobotState, Position
from robot_verification.llm_planner import OllamaPlanner, ActionProposal
from robot_verification.autonomy import execute_proposal
from robot_verification.path_planner import find_path


DIRECTION_ORDER = ["N", "E", "S", "W"]


@dataclass(frozen=True)
class RouteMissionStep:
    step_number: int
    waypoint: Position
    proposal: ActionProposal
    executed_action: str
    executed: bool
    llm_agreed: bool
    fallback_used: bool
    reason: str
    state: RobotState


@dataclass(frozen=True)
class RouteMissionResult:
    completed: bool
    final_state: RobotState
    steps: Tuple[RouteMissionStep, ...]
    message: str


def required_action(state: RobotState, waypoint: Position) -> str:
    dx = waypoint[0] - state.x
    dy = waypoint[1] - state.y

    desired_heading = {
        (0, 1): "N",
        (1, 0): "E",
        (0, -1): "S",
        (-1, 0): "W",
    }.get((dx, dy))

    if desired_heading is None:
        raise ValueError("Waypoint must be one adjacent grid cell.")

    if state.heading != desired_heading:
        current = DIRECTION_ORDER.index(state.heading)
        target = DIRECTION_ORDER.index(desired_heading)
        difference = (target - current) % 4

        return "TURN_RIGHT" if difference in (1, 2) else "TURN_LEFT"

    if state.camera_direction != state.heading:
        return "INSPECT"

    return "MOVE_FORWARD"


def run_route_mission(
    initial_state: RobotState,
    mission: str,
    max_steps: int = 60,
    planner: OllamaPlanner = None,
) -> RouteMissionResult:

    if max_steps < 1:
        raise ValueError("max_steps must be positive.")

    if planner is None:
        planner = OllamaPlanner(model="llama3.1:8b")

    state = initial_state
    history = []
    step_number = 0
    goal = state.charger_position

    while (state.x, state.y) != goal:

        path = find_path(state, goal)

        if path is None or not path:
            return RouteMissionResult(
                False,
                state,
                tuple(history),
                "No safe route to the charging station.",
            )

        waypoint = path[0]
        expected_action = required_action(state, waypoint)

        context = (
            f"{mission}\n"
            f"Current position: ({state.x}, {state.y})\n"
            f"Current heading: {state.heading}\n"
            f"Camera direction: {state.camera_direction}\n"
            f"Next BFS waypoint: {waypoint}\n"
            f"Required next action: {expected_action}\n"
            "Propose exactly the required next action."
        )

        proposal = planner.propose_action(state, context)

        llm_agreed = proposal.action == expected_action
        fallback_used = not llm_agreed

        if llm_agreed:
            selected_action = proposal.action
        else:
            selected_action = expected_action
            print(
                f"\nLLM proposal rejected: {proposal.action}. "
                f"Controller selected: {expected_action}."
            )

        execution = execute_proposal(
            state,
            selected_action,
            proposal.reason if llm_agreed else (
                "Deterministic route-controller fallback. "
                f"LLM proposed {proposal.action}; "
                f"required action was {expected_action}."
            ),
        )

        step_number += 1

        history.append(
            RouteMissionStep(
                step_number=step_number,
                waypoint=waypoint,
                proposal=proposal,
                executed_action=selected_action,
                executed=execution.executed,
                llm_agreed=llm_agreed,
                fallback_used=fallback_used,
                reason=execution.reason,
                state=execution.state,
            )
        )

        print(f"\nStep {step_number}")
        print("Waypoint:", waypoint)
        print("LLM proposed:", proposal.action)
        print("Required action:", expected_action)
        print("Executed action:", selected_action)
        print("LLM agreed:", llm_agreed)
        print("Fallback used:", fallback_used)
        print("Approved:", execution.approved)
        print("Executed:", execution.executed)
        print("Feedback:", execution.reason)
        print(
            "Position:",
            (execution.state.x, execution.state.y),
        )
        print("Heading:", execution.state.heading)

        if not execution.executed:
            return RouteMissionResult(
                False,
                state,
                tuple(history),
                "Safety verification rejected the selected action.",
            )

        state = execution.state

        if step_number >= max_steps and (state.x, state.y) != goal:
            return RouteMissionResult(
                False,
                state,
                tuple(history),
                "Maximum execution steps reached.",
            )

    return RouteMissionResult(
        True,
        state,
        tuple(history),
        "Charging station reached successfully.",
    )
