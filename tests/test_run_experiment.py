
import json

from robot_verification.run_experiment import run_experiment


def test_complete_experiment_generates_report(tmp_path):
    output = tmp_path / "verification.json"

    report = run_experiment(output)

    assert output.exists()

    # Original single-configuration experiment
    assert report["baseline"]["total_schedules"] == 12
    assert report["baseline"]["safe_schedules"] == 7
    assert report["baseline"]["unsafe_schedules"] == 5

    assert report["repaired"]["total_schedules"] == 12
    assert report["repaired"]["safe_schedules"] == 12
    assert report["repaired"]["unsafe_schedules"] == 0

    # Multi-configuration experiment
    scenarios = report["scenario_analysis"]

    assert scenarios["configurations_tested"] == 16
    assert scenarios["schedules_per_configuration"] == 12

    assert scenarios["baseline_total_schedules"] == 192
    assert scenarios["repaired_total_schedules"] == 192

    assert (
        scenarios["baseline_safe_schedules"]
        + scenarios["baseline_unsafe_schedules"]
        == 192
    )

    assert (
        scenarios["repaired_safe_schedules"]
        + scenarios["repaired_unsafe_schedules"]
        == 192
    )

    assert scenarios["repaired_unsafe_schedules"] == 0

    # Verify that the JSON file contains the returned report
    with output.open(encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report == report
