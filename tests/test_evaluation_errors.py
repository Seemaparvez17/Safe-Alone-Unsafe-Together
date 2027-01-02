import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "experiments"))
from evaluate_navigation import summarize


def run(completed, error=None, agreements=None):
    return dict(completed=completed, decisions=0 if error else 10, rejected_actions=0,
                fallbacks=0, llm_agreements=agreements, error=error)


def test_api_errors_are_counted_and_not_reported_as_a_rate():
    rows = [
        dict(llm_only=run(False, "429"), bfs_only=run(True), hybrid=run(True, agreements=10)),
        dict(llm_only=run(False, "empty"), bfs_only=run(True), hybrid=run(False, "429")),
    ]
    s = summarize(rows)
    assert (s["llm_only"]["errors"], s["llm_only"]["completion_rate_percent"]) == (2, None)
    assert (s["hybrid"]["scenarios"], s["hybrid"]["errors"], s["hybrid"]["runs"]) == (2, 1, 1)
    assert s["bfs_only"]["errors"] == 0
