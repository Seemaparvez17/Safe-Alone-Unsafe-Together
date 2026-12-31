"""Tests for ten_skills/. No network and no key: a local fake server stands in for Groq."""
import http.server, json, pathlib, sys, threading

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "ten_skills"))
import llm_repair as L
from check import everywhere, explore
from skills import SKILLS as P

PAIR = ("drive", "look_behind")
answer = lambda **k: json.dumps({"pause_points": k, "reason": "x"})
ALL, SAFE = answer(drive=[1, 2], look_behind=[1, 2]), answer(drive=[1, 2], look_behind=[])


@pytest.fixture
def groq(tmp_path, monkeypatch):
    replies, seen = [], []
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            code, body = replies.pop(0) if len(replies) > 1 else replies[0]
            if code == 200: body = json.dumps({"choices": [{"message": {"content": body}}], "usage": {"total_tokens": 10}})
            self.send_response(code); self.end_headers(); self.wfile.write(body.encode())
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("GROQ_API_KEY", "fake-key-for-tests"); monkeypatch.chdir(tmp_path)
    def run(*r, **kw):
        replies[:] = r; args = ["--host", f"http://127.0.0.1:{s.server_port}", "--delay", "0"]
        for k, v in kw.items(): args += [f"--{k}", str(v)]
        code = L.main(args); text = (tmp_path / "llm_results.json").read_text(); assert "fake-key-for-tests" not in text
        return code, json.loads(text), seen, (tmp_path / "llm_results.md").read_text()
    yield run
    s.shutdown()


def test_every_skill_is_safe_alone():
    assert all(not explore([p], [everywhere(p)])[0] for p in P.values())


def test_checker_judges_the_answer():
    assert L.check(PAIR, [[1, 2], [1, 2]]) and not L.check(PAIR, [[1, 2], []])


def test_prompt_does_not_contain_the_answer_or_the_verdict():
    text = L.prompt(PAIR)
    assert "unsafe" not in text and "any of [1, 2]" in text and "repair" not in text.lower()


@pytest.mark.parametrize("bad", ["", "no json", answer(drive=[1]), answer(drive=[9], look_behind=[]), answer(drive=[True], look_behind=[]), answer(drive="1", look_behind=[]), '{"pause_points": [1]}'])
def test_unusable_replies_are_rejected(bad):
    with pytest.raises(ValueError): L.read_answer(bad, PAIR)


def test_reply_inside_other_text_is_read():
    assert L.read_answer("Sure {ok}\n```json\n" + SAFE + "\n```", PAIR) == [[1, 2], []]


def test_failure_is_fed_back_and_then_repaired(groq):
    # the second pair the tool runs is drive + look_behind; the first is drive + back_up
    code, d, seen, md = groq((200, answer(drive=[1, 2], back_up=[1, 2])), *[(200, answer(drive=[1, 2], back_up=[]))] * 2, (200, "junk"), (200, SAFE), pairs=2)
    assert code == 0 and [t["result"] for t in d["pairs"][0]["tries"]] == ["unsafe", "safe", "safe"] and [t["result"] for t in d["pairs"][1]["tries"]] == ["not usable", "safe", "safe"]
    assert "The shortest failure" in seen[1][1]["messages"][-1]["content"] and "Safe within 3 tries | 2/2" in md


def test_verdict_only_feedback_hides_the_failure(groq):
    _, _, seen, _ = groq((200, answer(drive=[1, 2], back_up=[1, 2])), pairs=1, feedback="verdict")
    assert len(seen) == 3 and "shortest failure" not in seen[1][1]["messages"][-1]["content"]


def test_an_llm_that_always_gives_the_same_bad_answer_scores_zero(groq):
    _, d, _, md = groq((200, answer(drive=[1, 2], back_up=[1, 2])), pairs=1)
    assert "Safe within 3 tries | 0/1" in md and "Pause points kept in safe repairs | 0" in md


def test_a_safe_answer_can_be_improved_and_the_best_one_counts(groq):
    none, more, broken = answer(drive=[], back_up=[]), answer(drive=[1, 2], back_up=[]), answer(drive=[1, 2], back_up=[1])
    _, d, seen, _ = groq((200, none), (200, more), (200, broken), pairs=1)
    assert [t["result"] for t in d["pairs"][0]["tries"]] == ["safe", "safe", "unsafe"] and d["pairs"][0]["kept"] == 2
    assert "keeps 0 of 4" in seen[1][1]["messages"][-1]["content"]


def test_repeating_a_safe_answer_ends_early(groq):
    _, d, seen, _ = groq((200, answer(drive=[1], back_up=[])), pairs=1)
    assert len(seen) == 2 and d["pairs"][0]["kept"] == 1


def test_bad_key_and_daily_limit_stop_the_run_and_are_reported(groq):
    code, d, seen, md = groq((401, '{"error": "Invalid API Key fake-key-for-tests"}'))
    assert code == 1 and len(seen) == 1 and "Incomplete: 0 of 22" in md
    code, d, _, md = groq(*[(200, answer(drive=[1, 2], back_up=[]))] * 2, (429, "limit on requests per day"))
    assert code == 1 and "Incomplete: 1 of 22" in md and "daily limit" in d["stopped"]


def test_short_rate_limit_is_retried(groq):
    code, d, seen, _ = groq((429, "slow down"), (200, answer(drive=[1, 2], back_up=[])), pairs=1)
    assert code == 0 and len(seen) == 3 and d["requests"] == 3


def test_missing_key_is_explained(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="GROQ_API_KEY is not set"): L.main([])
