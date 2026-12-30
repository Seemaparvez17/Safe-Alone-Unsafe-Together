
import json
import os
import urllib.request
import urllib.error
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
        model: str = "openai/gpt-oss-20b",
        host: str = "https://api.groq.com/openai/v1",
        timeout: int = 60,
    ):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.api_key = os.environ.get("GROQ_API_KEY")

        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY environment variable is missing.")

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
- Do not assume a proposed action is automatically safe.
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
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "temperature": 0.2,
            "max_completion_tokens": 512,
            "response_format": {"type": "json_object"},
        }

        request = urllib.request.Request(
            f"{self.host}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "curl/8.0.1",
},,
            },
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

        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Groq API error {exc.code}: {error_body}"
            ) from exc

        except Exception as exc:
            raise RuntimeError(
                f"Could not communicate with Groq API: {exc}"
            ) from exc

        try:
            content = result["choices"][0]["message"]["content"]
            proposal_data = json.loads(content)

        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError(
                "Groq returned an invalid action response."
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
