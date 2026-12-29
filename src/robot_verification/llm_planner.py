import json
import urllib.request
from dataclasses import dataclass
from typing import Any

from robot_verification.model import RobotState


@dataclass(frozen=True)
class ActionProposal:
    action: str
    reason: str


class OllamaPlanner:
    ALLOWED_ACTIONS = {
        "MOVE_FORWARD",
        "TURN_LEFT",
        "TURN_RIGHT",
        "INSPECT",
        "STOP",
    }

    def __init__(
        self,
        model: str = "llama3.1:8b",
        host: str = "http://localhost:11434",
        timeout: int = 120,
    ):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout

    def propose_action(
        self,
        state: RobotState,
        mission: str,
    ) -> ActionProposal:

        state_data = {
            "position": [state.x, state.y],
            "heading": state.heading,
            "camera_direction": state.camera_direction,
            "velocity": state.velocity,
            "battery": state.battery,
            "obstacles": sorted(
                [list(position) for position in state.obstacles]
            ),
            "work_area": list(state.work_area),
            "charger_position": list(state.charger_position),
        }

        prompt = f"""
You are the planning module of an autonomous ground robot.

Mission:
{mission}

Current robot state:
{json.dumps(state_data)}

Choose exactly one next action.

Allowed actions:
MOVE_FORWARD
TURN_LEFT
TURN_RIGHT
INSPECT
STOP

Rules:
- Never claim an obstacle is absent unless the state supports it.
- Consider the robot's heading and camera direction.
- Do not assume that a proposed action is automatically safe.
- Choose one action only.
- Return valid JSON with exactly these fields:
  action
  reason

Example:
{{
  "action": "INSPECT",
  "reason": "The camera should be aligned with the direction of travel."
}}
"""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }

        request = urllib.request.Request(
            f"{self.host}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                result: dict[str, Any] = json.loads(
                    response.read().decode("utf-8")
                )
        except Exception as exc:
            raise RuntimeError(
                f"Could not communicate with Ollama: {exc}"
            ) from exc

        try:
            proposal_data = json.loads(result["response"])
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError(
                "Ollama returned an invalid action response."
            ) from exc

        action = proposal_data.get("action", "")
        reason = proposal_data.get("reason", "")

        if not isinstance(action, str):
            raise ValueError("Action must be a string.")

        action = action.strip().upper()

        if action not in self.ALLOWED_ACTIONS:
            raise ValueError(
                f"Unsupported action proposed by LLM: {action}"
            )

        if not isinstance(reason, str):
            raise ValueError("Reason must be a string.")

        return ActionProposal(
            action=action,
            reason=reason,
        )
