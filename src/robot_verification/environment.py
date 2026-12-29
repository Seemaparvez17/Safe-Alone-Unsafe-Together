
from robot_verification.model import RobotState


def inside_work_area(state: RobotState) -> bool:
    min_x, max_x, min_y, max_y = state.work_area

    return (
        min_x <= state.x <= max_x
        and min_y <= state.y <= max_y
    )


def obstacle_at_robot_position(state: RobotState) -> bool:
    return (state.x, state.y) in state.obstacles


def collision_free(state: RobotState) -> bool:
    return not obstacle_at_robot_position(state)


def valid_heading(heading: str) -> bool:
    return heading in {"N", "E", "S", "W"}


def valid_camera_direction(direction: str) -> bool:
    return direction in {"N", "E", "S", "W"}


def battery_valid(state: RobotState) -> bool:
    return 0 <= state.battery <= 100


def is_safe(state: RobotState) -> bool:
    return (
        inside_work_area(state)
        and collision_free(state)
        and valid_heading(state.heading)
        and valid_camera_direction(state.camera_direction)
        and battery_valid(state)
        and state.velocity >= 0
    )
