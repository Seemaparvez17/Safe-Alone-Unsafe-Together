from collections import deque
from typing import Optional, Tuple

from robot_verification.model import Position, RobotState


DIRECTIONS = {
    "N": (0, 1),
    "E": (1, 0),
    "S": (0, -1),
    "W": (-1, 0),
}


def find_path(
    state: RobotState,
    goal: Position,
) -> Optional[Tuple[Position, ...]]:
    """
    Find the shortest obstacle-free route using BFS.

    Returns:
        A tuple of positions excluding the starting position
        and including the goal.

        None if no valid route exists.
    """

    start = (state.x, state.y)
    min_x, max_x, min_y, max_y = state.work_area

    def valid_position(position: Position) -> bool:
        x, y = position

        return (
            min_x <= x <= max_x
            and min_y <= y <= max_y
            and position not in state.obstacles
        )

    if not valid_position(start):
        return None

    if not valid_position(goal):
        return None

    if start == goal:
        return tuple()

    queue = deque([start])
    parent = {start: None}

    while queue:
        current = queue.popleft()

        if current == goal:
            break

        for dx, dy in DIRECTIONS.values():
            neighbor = (
                current[0] + dx,
                current[1] + dy,
            )

            if neighbor in parent:
                continue

            if not valid_position(neighbor):
                continue

            parent[neighbor] = current
            queue.append(neighbor)

    if goal not in parent:
        return None

    path = []
    current = goal

    while current != start:
        path.append(current)
        current = parent[current]

    path.reverse()

    return tuple(path)
