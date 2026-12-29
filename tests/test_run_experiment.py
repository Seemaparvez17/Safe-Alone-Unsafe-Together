
import json

from robot_verification.run_experiment import run_experiment


def test_complete_experiment_generates_report(tmp_path):
    output = tmp_path / "verification.json"

    report = run_experiment(output)

    assert output.exists()

    
    assert report["baseline"]["total_schedules"] == 12
    assert report["baseline"]["safe_schedules"] == 7
    assert report["baseline"]["unsafe_schedules"] == 5

 
    assert report["repaired"]["total_schedules"] == 12
    assert report["repaired"]["safe_schedules"] == 12
    assert report["repaired"]["unsafe_schedules"] == 0

    
    assert report["comparison"]["baseline_unsafe"] == 5
    assert report["comparison"]["repaired_unsafe"] == 0


    with output.open(encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report == report
