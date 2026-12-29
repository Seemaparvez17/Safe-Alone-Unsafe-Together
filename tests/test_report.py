
import json

from robot_verification.model import RobotState
from robot_verification.scheduler import explore_interleavings
from robot_verification.report import build_report, save_report


def make_results():
    state = RobotState(
        x=2,
        y=2,
        heading="N",
        camera_direction="N",
    )

    return explore_interleavings(state, (2, 3))


def test_report_counts_all_schedules():
    report = build_report(make_results())

    assert report["total_schedules"] == 12

    assert (
        report["safe_schedules"]
        + report["unsafe_schedules"]
        == 12
    )


def test_report_contains_counterexamples():
    report = build_report(make_results())

    assert len(report["counterexamples"]) > 0

    for example in report["counterexamples"]:
        assert example["failed_action"]
        assert len(example["trace"]) > 1


def test_report_can_be_saved_as_json(tmp_path):
    output = tmp_path / "results" / "verification.json"

    save_report(make_results(), output)

    assert output.exists()

    with output.open(encoding="utf-8") as file:
        report = json.load(file)

    assert report["experiment"] == (
        "Ground Robot Skill Interleaving"
    )
