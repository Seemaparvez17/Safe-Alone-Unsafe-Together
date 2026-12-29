
from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings


def make_initial_state():
    return RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )


def test_baseline_has_five_unsafe_schedules():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    unsafe = [result for result in results if not result.safe]

    assert len(results) == 12
    assert len(unsafe) == 5


def test_repaired_model_has_no_unsafe_schedules():
    results = explore_interleavings(
        make_initial_state(),
        (2, 3),
        use_repair=True,
    )

    unsafe = [result for result in results if not result.safe]

    assert len(results) == 12
    assert len(unsafe) == 0


def test_baseline_and_repair_use_same_schedules():
    baseline = explore_interleavings(
        make_initial_state(),
        (2, 3),
    )

    repaired = explore_interleavings(
        make_initial_state(),
        (2, 3),
        use_repair=True,
    )

    baseline_schedules = {
        result.schedule for result in baseline
    }

    repaired_schedules = {
        result.schedule for result in repaired
    }

    assert baseline_schedules == repaired_schedules
