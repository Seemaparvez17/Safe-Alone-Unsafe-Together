
from dataclasses import dataclass
from typing import FrozenSet, Tuple

Position = Tuple[int, int]


@dataclass(frozen=True)
class RobotState:
    # Robot's physical position
    x: int
    y: int

    # Robot's physical orientation
    heading: str = "N"

    # Shared camera resource
    camera_direction: str = "N"

    # Motion state
    velocity: int = 0

    # Battery level
    battery: int = 100

    # Environment
    obstacles: FrozenSet[Position] = frozenset()

    # Operating boundary: (min_x, max_x, min_y, max_y)
    work_area: Tuple[int, int, int, int] = (0, 10, 0, 10)

    # Charging station
    charger_position: Position = (0, 0)

    # Cached permission from the driving skill's safety check
    drive_authorized: bool = False
