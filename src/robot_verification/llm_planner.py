
import json
import os
import re
import time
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
        max_retries: int = 4,
    ):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.api_key = os.environ.get("GROQ_API_KEY")

        if not self.api_key:
            raise RuntimeError(
                "GROQ_API_KEY environment variable is missing."
            )

    def _extract_json(self, content: str) -> dict[str, Any]:
        """Extract the first valid JSON object from model output."""

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Groq returned an empty response.")

        cleaned = content.strip()

        # Remove Markdown code fences if present.
        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()

        # First try parsing the complete response.
        try:
            data = json.loads(cleaned)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass

        # Find a JSON object embedded in additional text.
        decoder = json.JSONDecoder()

        for index, character in enumerate(cleaned):
            if character == "{":
                try:
                    data, _ = decoder.raw_decode(cleaned[index:])
                    if isinstance(data, dict):
                        return data
                except json.JSONDecodeError:
                    continue

        raise ValueError(
            f"Groq returned no valid JSON object: {content[:300]}"
        )

    def _retry_delay(
        self,
        error_body: str,
        headers: Any,
        attempt: int,
    ) -> float:
        """Determine how long to wait before retrying."""

        retry_after = headers.get("Retry-After")

        if retry_after:
            try:
                return min(max(float(retry_after), 1), 60)
            except (TypeError, ValueError):
                pass

        match = re.search(
            r"try again in (\d+(?:\.\d+)?)s",
            error_body,
            flags=re.IGNORECASE,
        )

        if match:
            return min(max(float(match.group(1)), 1), 60)

        return min(2 ** attempt, 30)

    def _send_request(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Send request with retry handling for rate limits."""

        request = urllib.request.Request(
            f"{self.host}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "curl/8.0.1",
            },
            method="POST",
        )

        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    return json.loads(
                        response.read().decode("utf-8")
                    )

            except urllib.error.HTTPError as exc:
                error_body = exc.read().decode(
                    "utf-8",
                    errors="replace",
                )

                if exc.code == 429 and attempt < self.max_retries:
                    delay = self._retry_delay(
                        error_body,
                        exc.headers,
                        attempt,
                    )
                    time.sleep(delay)
                    continue

                raise RuntimeError(
                    f"Groq API error {exc.code}: {error_body}"
                ) from exc

            except (
                urllib.error.URLError,
                TimeoutError,
            ) as exc:
                if attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 30))
                    continue

                raise RuntimeError(
                    f"Could not communicate with Groq: {exc}"
                ) from exc

        raise RuntimeError("Groq request failed after all retries.")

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
- Do not include Markdown or explanatory text outside the JSON.
- Return one JSON object with exactly these fields:
  "action": one allowed action
  "reason": a short explanation

Example:
{{"action": "INSPECT", "reason": "Check the area before moving."}}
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
            "max_completion_tokens": 1024,
        }

        # gpt-oss spends completion tokens on reasoning before it answers.
        if "gpt-oss" in self.model:
            payload["reasoning_effort"] = "low"

        result = self._send_request(payload)

        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError(
                "Groq response did not contain message content."
            ) from exc

        proposal_data = self._extract_json(content)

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
            reason=reason.strip(),
        )
