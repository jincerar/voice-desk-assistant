import json

import pytest

from assistant import store

FAKE = "sk-" + "ant-" + "x" * 40


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path / "data")
    return tmp_path / "data"


def test_nothing_stored_yet_is_not_an_error():
    assert store.notes() == ""
    assert store.jobs() == []
    assert store.approved("C:/some/project") == set()


def test_log_writes_one_readable_line_and_hides_keys(data):
    store.log("request", text="use " + FAKE + " please", job="fix-tests")
    files = list((data / "log").glob("*.jsonl"))
    assert len(files) == 1
    lines = files[0].read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["event"] == "request"
    assert record["job"] == "fix-tests"
    assert "x" * 40 not in lines[0]
    assert "[key hidden]" in record["text"]


def test_notes_are_kept_and_hide_keys():
    store.remember("the next thing for the playground is the login page")
    store.remember("my key is " + FAKE)
    text = store.notes()
    assert "login page" in text
    assert "x" * 40 not in text
    assert len(text.splitlines()) == 2


def test_job_history_round_trip():
    store.save_job({"id": "fix-tests", "kind": "work", "status": "done", "task": "fix " + FAKE})
    store.save_job({"id": "fix-tests", "kind": "work", "status": "stopped", "task": "fix"})
    store.save_job({"id": "look-around", "kind": "look", "status": "done", "task": "look"})
    jobs = {job["id"]: job for job in store.jobs()}
    assert set(jobs) == {"fix-tests", "look-around"}
    assert jobs["fix-tests"]["status"] == "stopped"


def test_approved_commands_are_kept_per_project():
    store.approve("C:/some/project", "pytest -q")
    store.approve("C:/some/project", "pytest -q")
    store.approve("C:/other/project", "npm test")
    assert store.approved("C:/some/project") == {"pytest -q"}
    assert store.approved("C:/other/project") == {"npm test"}


def test_projects_survive_a_broken_file(data):
    assert store.projects() == {}
    store.add_project("recipe box", "C:/p/recipe-box")
    assert store.projects() == {"recipe box": "C:/p/recipe-box"}
    (data / "projects.json").write_text('{"recipe box": "C:/p', encoding="utf-8")
    assert store.projects() == {}
    (data / "projects.json").write_text('["a list"]', encoding="utf-8")
    assert store.projects() == {}
    store.add_project("other", "C:/p/other")
    assert store.projects() == {"other": "C:/p/other"}
