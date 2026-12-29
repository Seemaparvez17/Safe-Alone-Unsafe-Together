
import json

from robot_verification.run_experiment import run_experiment


def test_complete_experiment_generates_report(tmp_path):
    output = tmp_path / "verification.json"

    report = run_experiment(output)

    assert output.exists()
    assert report["total_schedules"] == 12

    assert (
        report["safe_schedules"]
        + report["unsafe_schedules"]
        == 12
    )

    with output.open(encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report["total_schedules"] == 12
    assert len(saved_report["counterexamples"]) > 0
