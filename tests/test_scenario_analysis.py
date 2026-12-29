
from robot_verification.scenario_analysis import (
    run_scenario_analysis,
)


def test_all_sixteen_configurations_are_explored():
    results = run_scenario_analysis()

    assert len(results) == 16


def test_each_configuration_has_twelve_schedules():
    results = run_scenario_analysis()

    for result in results:
        assert result["baseline_total"] == 12
        assert result["repaired_total"] == 12


def test_repair_prevents_all_tested_collisions():
    results = run_scenario_analysis()

    for result in results:
        assert result["repaired_unsafe"] == 0


def test_baseline_contains_unsafe_scenarios():
    results = run_scenario_analysis()

    total_unsafe = sum(
        result["baseline_unsafe"]
        for result in results
    )

    assert total_unsafe > 0
