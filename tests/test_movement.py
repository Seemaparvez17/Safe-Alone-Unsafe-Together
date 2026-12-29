
from robot_verification.model import RobotState
from robot_verification.movement import (
    move_forward,
    rotate_camera,
    stop_robot,
    turn_robot,
)


def test_robot_moves_north():
    state = RobotState(x=2, y=2, heading="N")
    result = move_forward(state)

    assert (result.x, result.y) == (2, 3)
    assert result.velocity == 1


def test_robot_turns_east():
    state = RobotState(x=2, y=2)
    result = turn_robot(state, "E")

    assert result.heading == "E"


def test_camera_rotates_without_moving_robot():
    state = RobotState(x=2, y=2, heading="N")
    result = rotate_camera(state, "S")

    assert result.camera_direction == "S"
    assert result.heading == "N"
    assert (result.x, result.y) == (2, 2)


def test_robot_stops():
    state = RobotState(x=2, y=2, velocity=1)
    result = stop_robot(state)

    assert result.velocity == 0
