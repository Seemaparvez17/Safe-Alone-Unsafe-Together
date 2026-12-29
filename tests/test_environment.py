
from robot_verification.model import RobotState
from robot_verification.environment import is_safe


def test_valid_robot_state_is_safe():
    state = RobotState(x=2, y=3)
    assert is_safe(state)


def test_robot_inside_obstacle_is_unsafe():
    state = RobotState(
        x=2,
        y=3,
        obstacles=frozenset({(2, 3)})
    )
    assert not is_safe(state)


def test_robot_outside_work_area_is_unsafe():
    state = RobotState(x=12, y=3)
    assert not is_safe(state)


def test_invalid_heading_is_unsafe():
    state = RobotState(x=2, y=3, heading="INVALID")
    assert not is_safe(state)
