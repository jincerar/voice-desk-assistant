import pytest

from assistant import system


@pytest.fixture
def started(monkeypatch):
    calls = []
    monkeypatch.setattr(system.subprocess, "Popen", lambda args, **more: calls.append((args, more)))
    return calls


def test_a_terminal_on_a_mac_runs_the_command_in_the_folder(started, monkeypatch):
    monkeypatch.setattr(system, "MAC", True)
    system.open_terminal("Job fix", ["/My Tools/python", "-m", "assistant", "watch", "fix"], "/Users/sam/my code")
    args, more = started[0]
    assert args[:2] == ["osascript", "-e"]
    assert args[2] == (
        'tell application "Terminal" to do script '
        "\"cd '/Users/sam/my code' && '/My Tools/python' -m assistant watch fix\""
    )
    assert args[3:] == ["-e", 'tell application "Terminal" to activate']
    assert more == {}


def test_a_terminal_on_windows_gets_a_titled_window(started, monkeypatch):
    monkeypatch.setattr(system, "MAC", False)
    system.open_terminal("Job fix", ["python", "-m", "assistant", "watch", "fix"], "C:/code")
    assert started == [(["cmd", "/c", "start", "Job fix", "cmd", "/k", "python", "-m", "assistant", "watch", "fix"], {"cwd": "C:/code"})]


def test_the_face_opens_in_the_default_browser_on_a_mac_without_chrome(started, monkeypatch, tmp_path):
    monkeypatch.setattr(system, "MAC", True)
    monkeypatch.setattr(system, "CHROME", str(tmp_path / "missing"))
    system.open_face("http://127.0.0.1:8765")
    assert started[0][0] == ["open", "http://127.0.0.1:8765"]


def test_the_face_opens_as_its_own_window_on_a_mac_with_chrome(started, monkeypatch, tmp_path):
    monkeypatch.setattr(system, "MAC", True)
    monkeypatch.setattr(system, "CHROME", str(tmp_path))
    system.open_face("http://127.0.0.1:8765")
    assert started[0][0] == ["open", "-na", "Google Chrome", "--args", "--app=http://127.0.0.1:8765"]


def test_a_listed_thing_opens_with_the_mac_opener(started, monkeypatch):
    monkeypatch.setattr(system, "MAC", True)
    system.open_target("/Users/sam/notes.txt")
    assert started[0][0] == ["open", "/Users/sam/notes.txt"]
