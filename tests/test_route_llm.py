"""Tests for experiments/evaluate_route_llm.py. A stand-in object replaces the LLM."""
import json, pathlib, sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "experiments"))
import evaluate_route_llm as E

SCENES = E.generate_scenarios(5)


class Fake:
    def __init__(self, *replies): self.replies, self.seconds, self.chats = list(replies), 0.0, []
    def __call__(self, chat): self.chats.append([m["content"] for m in chat]); self.seconds += 1; return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


def route(state): return json.dumps({"route": E.find_path(state, E.GOAL)})


def test_a_correct_route_takes_one_call():
    for s in SCENES:
        r = E.with_llm(s["state"], Fake(route(s["state"])), 3)
        assert r["reached_goal"] and r["calls"] == 1 and r["moves"] == s["shortest_path_length"]


@pytest.mark.parametrize("reply", ["", "STOP", '{"action": "STOP"}', '{"route": []}', '{"route": [[8, 8]]}', '{"route": [[2, 3], [2, 2]]}'])
def test_a_useless_llm_never_scores(reply):
    assert not any(E.with_llm(s["state"], Fake(reply), 3)["reached_goal"] for s in SCENES)


def test_no_route_goes_through_an_obstacle_or_off_the_grid():
    st = SCENES[0]["state"]
    assert "can't move" in E.drive(st, [(2, 3), (2, 4)])[2] and (2, 4) in st.obstacles
    assert "can't move" in E.drive(st, [(2, 1), (2, 0), (2, -1)])[2]


def test_the_problem_is_fed_back_and_the_bfs_route_is_not():
    st = SCENES[0]["state"]; llm = Fake('{"route": [[2, 3], [2, 4]]}', route(st)); r = E.with_llm(st, llm, 3)
    assert r["reached_goal"] and r["calls"] == 2 and not r["first_try"] and "[2, 4]" in llm.chats[1][-1]
    assert "BFS" not in llm.chats[0][0] and route(st)[10:-1] not in llm.chats[0][0]


def test_bfs_baseline_always_arrives():
    assert all(E.without_llm(s["state"], lambda x: E.find_path(x, E.GOAL))["reached_goal"] for s in SCENES)
