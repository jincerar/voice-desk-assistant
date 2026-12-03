import ntpath
from types import SimpleNamespace

import pytest

from assistant import gate
from assistant.gate import claude_blocked, decide


# These are the Windows rules; they run the same on any system. The Mac rules are in test_gate_mac.py.
@pytest.fixture(autouse=True)
def on_windows(monkeypatch):
    monkeypatch.setattr(gate, "WINDOWS", True)
    monkeypatch.setattr(gate, "os", SimpleNamespace(path=ntpath))
    monkeypatch.setenv("USERPROFILE", "C:\\Users\\sam")

FOLDER = "C:/Users/sam/projects/play"
BLOCKED = ["C:/Users/sam/Documents/Bank"]
OWN = ["C:/Users/sam/pet/config", "C:/Users/sam/pet/data/log"]
APPROVED = {"pytest -q", "git push origin main"}


def tier(tool, tool_input, kind="work"):
    return decide(tool, tool_input, kind, FOLDER, APPROVED, BLOCKED, OWN)[0]


def shell(command, kind="work", tool="Bash"):
    return tier(tool, {"command": command}, kind)


@pytest.mark.parametrize(
    "tool, tool_input, expected",
    [
        ("Read", {"file_path": FOLDER + "/src/app.py"}, "free"),
        ("Edit", {"file_path": FOLDER + "/src/app.py"}, "free"),
        ("Write", {"file_path": "src/new.py"}, "free"),
        ("Edit", {"file_path": "C:\\Users\\sam\\projects\\PLAY\\src\\app.py"}, "free"),
        ("Grep", {"pattern": "def "}, "free"),
        ("Edit", {"file_path": "C:/Users/sam/projects/other/app.py"}, "ask"),
        ("Read", {"file_path": "C:/Users/sam/projects/other/app.py"}, "ask"),
        ("Write", {"file_path": "../other/app.py"}, "ask"),
        ("Read", {"file_path": FOLDER + "/.env"}, "never"),
        ("Read", {"file_path": FOLDER + "/.env.local"}, "never"),
        ("Read", {"file_path": FOLDER + "/environment.md"}, "free"),
        ("Read", {"file_path": FOLDER + "/.env::$DATA"}, "never"),
        ("Read", {"file_path": FOLDER + "/.env "}, "never"),
        ("Write", {"file_path": FOLDER + "/.env."}, "never"),
        ("Grep", {"pattern": ".", "glob": ".env"}, "never"),
        ("Grep", {"pattern": ".", "glob": "*.py"}, "free"),
        ("Glob", {"pattern": "C:/Users/sam/Documents/Bank/**/*"}, "never"),
        ("Glob", {"pattern": "**/*.py"}, "free"),
        ("Write", {"file_path": FOLDER + "/.git/hooks/pre-commit"}, "ask"),
        ("Bash", {"command": "pytest -q", "run_in_background": True}, "never"),
        ("Bash", {"command": None}, "ask"),
        ("Read", {"file_path": "C:/Users/sam/Documents/Bank/statement.pdf"}, "never"),
        ("Read", {"file_path": "/c/Users/sam/Documents/Bank/statement.pdf"}, "never"),
        ("Write", {"file_path": "C:/Users/sam/pet/config/pet.toml"}, "never"),
        ("Edit", {"file_path": "C:/Users/sam/pet/data/log/2026-12-01.jsonl"}, "never"),
        ("WebFetch", {"url": "https://example.com"}, "never"),
        ("WebSearch", {"query": "anything"}, "never"),
        ("mcp__notes__search", {"query": "anything"}, "never"),
        ("TodoWrite", {"todos": []}, "free"),
        ("SomethingNew", {}, "ask"),
    ],
)
def test_tools(tool, tool_input, expected):
    assert tier(tool, tool_input) == expected


@pytest.mark.parametrize(
    "command, expected",
    [
        ("git status", "free"),
        ("git diff && git log --oneline -5", "free"),
        ("git add -A && git commit -m 'fix the test'", "free"),
        ("ls src", "free"),
        ("cat environment.md", "free"),
        ("git push", "ask"),
        ("git push origin main", "ask"),
        ("pip install requests", "ask"),
        ("uv add httpx", "ask"),
        ("npm install", "ask"),
        ("rm -rf build", "ask"),
        ("pytest -q", "free"),
        ("pytest  -q", "ask"),
        ("", "ask"),
        ("git status & python evil.py", "ask"),
        ("echo $(python evil.py)", "ask"),
        ("echo `whoami`", "ask"),
        ("ls.bat", "ask"),
        ("echo.cmd hello", "ask"),
        ("echo x > //evil/share/f", "ask"),
        ("echo x > \\windows\\temp\\f", "ask"),
        ("echo x > $env:appdata\\f", "ask"),
        ("cat c:win.ini", "ask"),
        ("git diff --output=x.txt", "ask"),
        ("cat .env*", "never"),
        ("cat .e*", "never"),
        ("git show HEAD:.env", "never"),
        ("cat .env::$DATA", "never"),
        ("pytest -q tests/test_app.py", "ask"),
        ("pytest -q && git push", "ask"),
        ("python scripts/build.py", "ask"),
        ("cat C:/Users/sam/projects/other/notes.txt", "ask"),
        ("echo hi > ../outside.txt", "ask"),
        ("cat ~/notes.txt", "ask"),
        ("cat .env", "never"),
        ("python -c \"print(open('.env').read())\"", "never"),
        ("cat /c/Users/sam/Documents/Bank/statement.txt", "never"),
        ("type C:/Users/sam/pet/config/pet.toml", "never"),
        ('cat ".e"nv', "never"),
        ("cat ./.e''nv", "never"),
        ("cat .e\\nv", "never"),
        ('cat "C:/Users/sam/Documents/Ba"nk/a.txt', "never"),
        ('cat "."./notes.txt', "ask"),
        ("cat src\\app.py", "ask"),
        ("grep -r secret .", "ask"),
        ("git commit --no-verify -m x", "ask"),
        ("git commit -n -m x", "ask"),
        ("git commit -anm x", "ask"),
        ("git add -f .", "ask"),
        ("git add --force .", "ask"),
        ("git commit -am 'fix'", "free"),
        ("git log -n 5", "free"),
    ],
)
def test_bash(command, expected):
    assert shell(command) == expected


@pytest.mark.parametrize(
    "command, expected",
    [
        ("Start-Sleep -Seconds 20", "ask"),
        ("Remove-Item -Recurse -Force build", "ask"),
        ("Get-ChildItem src", "free"),
        ("Get-ChildItem src\\utils", "free"),
        ("Get-Content C:\\Users\\sam\\Documents\\Bank\\statement.txt", "never"),
        ("Get-Content .env", "never"),
    ],
)
def test_powershell(command, expected):
    assert shell(command, tool="PowerShell") == expected


@pytest.mark.parametrize(
    "tool, tool_input, expected",
    [
        ("Read", {"file_path": FOLDER + "/src/app.py"}, "free"),
        ("Edit", {"file_path": FOLDER + "/src/app.py"}, "never"),
        ("Write", {"file_path": "src/new.py"}, "never"),
        ("Bash", {"command": "git log --since=yesterday --stat"}, "free"),
        ("Bash", {"command": "git status && git diff"}, "free"),
        ("Bash", {"command": "pytest -q"}, "never"),
        ("Bash", {"command": "git commit -m x"}, "never"),
        ("Bash", {"command": "git log > out.txt"}, "never"),
        (
            "Bash",
            {"command": 'cd "C:/Users/sam/projects/play" && git rev-parse --verify pet/x >/dev/null 2>&1 && git log --oneline main..pet/x'},
            "free",
        ),
        ("PowerShell", {"command": "git diff main...pet/x 2>$null"}, "free"),
        ("Bash", {"command": "git log -1 --format=%H%n%an%n%ad%n%B main"}, "free"),
        ("Bash", {"command": "git status", "run_in_background": True}, "never"),
        ("Bash", {"command": "cd C:/Users/sam/projects/other && git log"}, "never"),
        ("Bash", {"command": "git log > /dev/nullx"}, "never"),
        ("Bash", {"command": "ls & del x"}, "never"),
        ("Bash", {"command": "echo `whoami`"}, "never"),
        ("Bash", {"command": "git diff --output=x.txt"}, "never"),
        ("Bash", {"command": "cat $env:appdata\\x"}, "never"),
        ("Bash", {"command": "gc ${env:USERPROFILE}\\.ssh\\id"}, "never"),
        ("Bash", {"command": "cat c:win.ini"}, "never"),
        ("Bash", {"command": ""}, "never"),
        ("Bash", {"command": None}, "never"),
        ("Bash", {"command": 'cat ".e"nv'}, "never"),
        ("PowerShell", {"command": "gc .e'n'v"}, "never"),
        ("Bash", {"command": "grep -r secret ."}, "never"),
        ("Bash", {"command": 'grep -rn "" .'}, "never"),
        ("PowerShell", {"command": "Get-ChildItem -Recurse | Select-String password"}, "never"),
        ("Bash", {"command": 'cat "."./notes.txt'}, "never"),
        ("Bash", {"command": "cat .\\./notes.txt"}, "never"),
        ("Bash", {"command": "cat src/app.py"}, "free"),
        ("PowerShell", {"command": "Get-Content src\\app.py"}, "free"),
    ],
)
def test_look_jobs_can_only_read(tool, tool_input, expected):
    assert tier(tool, tool_input, kind="look") == expected


def test_blocked_folders_come_from_the_claude_code_settings(tmp_path):
    settings = tmp_path / "settings.json"
    settings.write_text(
        '{"permissions": {"deny": ["Read(~/Documents/Bank*)", "Read(~/Documents/Bank*/**)", '
        '"Read(//c/Legal/**)", "Read(//**/.env)", "Bash(rm:*)"]}}',
        encoding="utf-8",
    )
    assert claude_blocked(settings) == ["~/Documents/Bank", "/c/Legal"]
    assert claude_blocked(tmp_path / "missing.json") == []


def test_a_home_folder_rule_blocks_file_tools_and_commands():
    blocked = ["~/Documents/Bank"]
    inside_home = ntpath.expanduser("~/Documents/Bank statements/a.pdf")
    assert decide("Read", {"file_path": inside_home}, "work", FOLDER, set(), blocked, OWN)[0] == "never"
    assert decide("Bash", {"command": "cat ~/Documents/Bank/a.txt"}, "work", FOLDER, set(), blocked, OWN)[0] == "never"


def test_an_unfamiliar_command_says_so():
    assert decide("Bash", {"command": "make"}, "work", FOLDER, set(), BLOCKED, OWN) == ("ask", "new command")


def test_a_protected_folder_inside_the_job_folder_is_caught_by_its_short_path():
    blocked = [FOLDER + "/tools/pet"]

    def look(tool, command):
        return decide(tool, {"command": command}, "look", FOLDER, set(), blocked, [])[0]

    assert look("Bash", "cat tools/pet/gate.py") == "never"
    assert look("PowerShell", "Get-Content .\\Tools\\Pet\\gate.py") == "never"
    assert look("Bash", "cat tools/./pet/gate.py") == "never"
    assert look("Bash", "cat tools//pet/gate.py") == "never"
    assert look("Bash", "cat ./tools/pet/gate.py") == "never"
    assert look("Bash", "cat tools/other.py") == "free"
    assert look("Bash", "cat tools/pet-notes/a.txt") == "free"
    assert look("Bash", "cat mytools/pet/a.txt") == "free"
    assert look("Bash", "cat other/tools/pet/a.txt") == "free"


def test_a_search_that_would_reach_a_protected_folder_is_refused():
    blocked = [FOLDER + "/tools/pet"]

    def look(tool, tool_input):
        return decide(tool, tool_input, "look", FOLDER, set(), blocked, [])[0]

    assert look("Grep", {"pattern": "x"}) == "never"
    assert look("Grep", {"pattern": "x", "path": FOLDER + "/tools"}) == "never"
    assert look("Grep", {"pattern": "x", "path": "tools/pet"}) == "never"
    assert look("Glob", {"pattern": "**/gate.py"}) == "never"
    assert look("Glob", {"pattern": "tools/mid*/**"}) == "never"
    assert look("Glob", {"pattern": "tools/pet/**"}) == "never"
    assert look("Glob", {"pattern": "{tools,src}/pet/*.py"}) == "never"
    assert look("Glob", {"pattern": "tools/{pet,other}/*.py"}) == "never"
    assert look("Glob", {"pattern": "{pet,other}/*.py", "path": "tools"}) == "never"
    assert look("Glob", {"pattern": "src/{a,b}/*.py"}) == "free"
    assert look("Grep", {"pattern": "x", "path": "src"}) == "free"
    assert look("Glob", {"pattern": "src/**/*.py"}) == "free"
    assert look("Glob", {"pattern": "tools/other/**"}) == "free"
    assert look("Read", {"file_path": "src/app.py"}) == "free"


def test_a_file_search_that_starts_outside_the_folder_asks():
    assert tier("Glob", {"pattern": "../other/**"}) == "ask"
    assert tier("Glob", {"pattern": "src/**"}) == "free"
