from robot_verification.model import RobotState
from robot_verification.path_planner import find_path


def test_finds_path_around_obstacles():
    state = RobotState(
        x=2,
        y=2,
        obstacles=frozenset({
            (2, 3),
            (3, 4),
        }),
        charger_position=(2, 6),
    )

    path = find_path(state, state.charger_position)

    assert path is not None
    assert path[-1] == (2, 6)
    assert (2, 3) not in path
    assert (3, 4) not in path
    assert len(path) == 6


def test_returns_empty_path_when_already_at_goal():
    state = RobotState(x=2, y=2)

    path = find_path(state, (2, 2))

    assert path == tuple()


def test_returns_none_when_goal_is_unreachable():
    state = RobotState(
        x=0,
        y=0,
        work_area=(0, 2, 0, 2),
        obstacles=frozenset({
            (1, 0),
            (1, 1),
            (1, 2),
        }),
    )

    path = find_path(state, (2, 0))

    assert path is None


def test_does_not_enter_obstacles():
    state = RobotState(
        x=2,
        y=2,
        obstacles=frozenset({(2, 3)}),
    )

    path = find_path(state, (2, 4))

    assert path is not None

    for position in path:
        assert position not in state.obstacles
