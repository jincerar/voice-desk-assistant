import json
from datetime import datetime

from assistant import watch
from assistant.watch import line, since_start

ENDED = {"time": "2026-12-02 10:56:06", "event": "job ended", "job": "fix", "status": "done", "branch": None, "summary": "All good."}


def todays_log(folder):
    (folder / "log").mkdir()
    return folder / "log" / f"{datetime.now():%Y-%m-%d}.jsonl"


def test_a_line_still_being_written_does_not_break_the_window(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(watch, "DATA", tmp_path)
    todays_log(tmp_path).write_text(json.dumps(STARTED) + "\n" + json.dumps(ENDED) + "\n" + '{"time": "2026-12', encoding="utf-8")
    watch.follow("fix")
    assert "ended: done" in capsys.readouterr().out


def test_the_window_waits_for_a_log_that_is_not_there_yet(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(watch, "DATA", tmp_path)
    path = todays_log(tmp_path)
    monkeypatch.setattr(watch.time, "sleep", lambda seconds: path.write_text(json.dumps(STARTED) + "\n" + json.dumps(ENDED) + "\n", encoding="utf-8"))
    watch.follow("fix")
    assert "ended: done" in capsys.readouterr().out


STARTED = {"time": "2026-12-02 10:55:45", "event": "job started", "job": "fix", "kind": "work", "folder": "C:/p", "task": "Fix it"}


def test_a_free_action_is_one_plain_line():
    row = {"time": "2026-12-02 10:55:48", "event": "action", "job": "fix", "tool": "Read", "input": {"file_path": "a.py"}, "tier": "free", "why": "inside the folder"}
    assert line(row) == "10:55:48  use Read on a.py"


def test_an_action_that_waits_says_where_to_click():
    row = {"time": "2026-12-02 10:55:51", "event": "action", "job": "fix", "tool": "Bash", "input": {"command": "git push"}, "tier": "ask", "why": "push"}
    assert line(row) == "10:55:51  run: git push   <- waiting for your click on the face (push)"


def test_a_refused_action_says_why():
    row = {"time": "2026-12-02 10:55:51", "event": "action", "job": "fix", "tool": "Read", "input": {"file_path": ".env"}, "tier": "never", "why": "a .env file"}
    assert line(row) == "10:55:51  use Read on .env   <- refused (a .env file)"


def test_the_start_the_answer_and_the_end_are_shown():
    assert line(STARTED) == "10:55:45  started a work job in C:/p: Fix it"
    answer = {"time": "2026-12-02 10:55:58", "event": "approval", "job": "fix", "action": "run: git push", "why": "push", "answer": "no"}
    assert line(answer) == "10:55:58  your answer: no"
    ended = {"time": "2026-12-02 10:56:06", "event": "job ended", "job": "fix", "status": "done", "branch": "pet/fix", "summary": "All good."}
    assert line(ended) == "10:56:06  ended: done, work is on the branch pet/fix\n\nAll good."


def test_other_events_are_left_out():
    assert line({"time": "2026-12-02 10:55:45", "event": "job tools", "job": "fix", "tools": []}) is None


def test_only_the_latest_run_of_a_job_name_is_shown():
    old = {"time": "2026-12-02 09:00:00", "event": "job ended", "job": "fix", "status": "done", "branch": None, "summary": "old"}
    other = {"time": "2026-12-02 10:55:46", "event": "action", "job": "other", "tool": "Read", "input": {}, "tier": "free", "why": ""}
    mine = {"time": "2026-12-02 10:55:47", "event": "action", "job": "fix", "tool": "Read", "input": {"file_path": "a.py"}, "tier": "free", "why": ""}
    assert since_start([STARTED, old, STARTED, other, mine], "fix") == [STARTED, mine]
