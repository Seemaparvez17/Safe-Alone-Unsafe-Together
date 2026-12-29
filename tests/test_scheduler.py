
from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings


def make_initial_state():
    return RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )


def test_explorer_checks_all_valid_schedules():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    assert len(results) == 12


def test_explorer_finds_unsafe_interleaving():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    unsafe = [result for result in results if not result.safe]

    assert len(unsafe) > 0


def test_explorer_finds_safe_interleavings():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    safe = [result for result in results if result.safe]

    assert len(safe) > 0


def test_counterexample_preserves_skill_order():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    unsafe = [result for result in results if not result.safe]

    for result in unsafe:
        assert (
            result.schedule.index("drive_check")
            < result.schedule.index("drive_move")
        )
