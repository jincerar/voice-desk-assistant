import posixpath
from types import SimpleNamespace

import pytest

from assistant import gate
from assistant.gate import claude_blocked, decide

FOLDER = "/Users/sam/projects/play"
BLOCKED = ["/Users/sam/Documents/Bank"]
OWN = ["/Users/sam/pet/config", "/Users/sam/pet/data/log"]


@pytest.fixture(autouse=True)
def on_a_mac(monkeypatch):
    monkeypatch.setattr(gate, "WINDOWS", False)
    monkeypatch.setattr(gate, "os", SimpleNamespace(path=posixpath))
    monkeypatch.setenv("HOME", "/Users/sam")


def tier(tool, tool_input, kind="work", blocked=BLOCKED):
    return decide(tool, tool_input, kind, FOLDER, set(), blocked, OWN)[0]


def shell(command, kind="work"):
    return tier("Bash", {"command": command}, kind)


@pytest.mark.parametrize(
    "tool, tool_input, expected",
    [
        ("Read", {"file_path": FOLDER + "/src/app.py"}, "free"),
        ("Edit", {"file_path": FOLDER + "/src/app.py"}, "free"),
        ("Edit", {"file_path": "/Users/Sam/Projects/PLAY/src/app.py"}, "free"),
        ("Write", {"file_path": "src/new.py"}, "free"),
        ("Edit", {"file_path": "/Users/sam/projects/other/app.py"}, "ask"),
        ("Read", {"file_path": "/etc/passwd"}, "ask"),
        ("Read", {"file_path": "/Users/sam/Documents/Bank/statement.pdf"}, "never"),
        ("Read", {"file_path": "~/Documents/Bank/statement.pdf"}, "never"),
        ("Glob", {"pattern": "/Users/sam/Documents/Bank/**/*"}, "never"),
        ("Grep", {"pattern": "x", "path": "/Users/sam/Documents"}, "never"),
        ("Write", {"file_path": "/Users/sam/pet/config/settings.toml"}, "never"),
        ("Read", {"file_path": FOLDER + "/.env"}, "never"),
    ],
)
def test_files_on_a_mac(tool, tool_input, expected):
    assert tier(tool, tool_input) == expected


@pytest.mark.parametrize(
    "command, expected",
    [
        ("ls src", "free"),
        ("git status", "free"),
        ("cat /Users/sam/projects/play/notes.txt", "free"),
        ("cd /Users/sam/projects/play && git log --oneline", "free"),
        ("cat /Users/sam/projects/other/notes.txt", "ask"),
        ("cat ../other/notes.txt", "ask"),
        ("cat /etc/passwd", "ask"),
        ("cat ~/notes.txt", "ask"),
        ("git push", "ask"),
        ("brew install jq", "ask"),
        ("cat /Users/sam/Documents/Bank/a.txt", "never"),
        ("cat ~/Documents/Bank/a.txt", "never"),
        ('cat "/Users/sam/Documents/Ba"nk/a.txt', "never"),
        ("cat .env", "never"),
    ],
)
def test_commands_on_a_mac(command, expected):
    assert shell(command) == expected


def test_a_look_job_reads_inside_its_folder_only():
    assert shell("cat /Users/sam/projects/play/notes.txt", "look") == "free"
    assert shell("cat /Users/sam/projects/other/notes.txt", "look") == "never"
    assert shell("cat /etc/passwd", "look") == "never"


@pytest.mark.parametrize(
    "tool, tool_input",
    [
        ("Read", {"file_path": "//Users/sam/Documents/Bank/a.pdf"}),
        ("Glob", {"pattern": "//Users/sam/Documents/Bank/*"}),
        ("Write", {"file_path": "//Users/sam/pet/config/settings.toml"}),
    ],
)
def test_a_doubled_first_slash_does_not_soften_a_refusal(tool, tool_input):
    assert tier(tool, tool_input) == "never"


def test_the_private_spelling_of_a_system_folder_is_the_same_folder():
    assert tier("Read", {"file_path": "/private/tmp/secret/a.txt"}, blocked=["/tmp/secret"]) == "never"
    assert tier("Read", {"file_path": "/tmp/secret/a.txt"}, blocked=["/private/tmp/secret"]) == "never"
    assert gate._norm("/private/var/folders/x", ".") == "/var/folders/x"
    assert gate._norm("/private/notes", ".") == "/private/notes"


def test_a_short_folder_name_is_not_read_as_a_drive():
    assert gate._norm("/c/work/a.txt", ".") == "/c/work/a.txt"
    assert tier("Read", {"file_path": "/a/b.txt"}) == "ask"


def test_a_protected_folder_inside_the_job_folder_by_its_short_path():
    blocked = [FOLDER + "/tools/pet"]
    assert tier("Bash", {"command": "cat tools/pet/gate.py"}, "look", blocked) == "never"
    assert tier("Bash", {"command": "cat tools/pet-notes/a.txt"}, "look", blocked) == "free"


def test_deny_rules_written_for_a_mac(tmp_path):
    settings = tmp_path / "settings.json"
    settings.write_text(
        '{"permissions": {"deny": ["Read(//Users/sam/Legal/**)", "Read(~/Documents/Bank/**)"]}}', encoding="utf-8"
    )
    assert claude_blocked(settings) == ["/Users/sam/Legal", "~/Documents/Bank"]
