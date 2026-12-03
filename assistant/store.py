import json
from datetime import datetime
from pathlib import Path

from assistant.keys import mask

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


# Text written to disk passes through mask, so a key never reaches a file.
def _append(path, line):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(mask(line) + "\n")


def log(event, **fields):
    now = datetime.now()
    record = {"time": now.strftime("%Y-%m-%d %H:%M:%S"), "event": event, **fields}
    _append(DATA / "log" / f"{now:%Y-%m-%d}.jsonl", json.dumps(record, default=str))


def remember(text):
    _append(DATA / "notes.md", f"- {datetime.now():%Y-%m-%d} {text}")


def notes():
    path = DATA / "notes.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def save_job(job):
    path = DATA / "jobs" / f"{job['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(mask(json.dumps(job, indent=2, default=str)), encoding="utf-8")


def jobs():
    folder = DATA / "jobs"
    if not folder.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def _approved_file():
    path = DATA / "approved.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def approved(folder):
    return set(_approved_file().get(str(folder), []))


def approve(folder, command):
    everything = _approved_file()
    commands = set(everything.get(str(folder), []))
    commands.add(command)
    everything[str(folder)] = sorted(commands)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "approved.json").write_text(json.dumps(everything, indent=2), encoding="utf-8")


def projects():
    path = DATA / "projects.json"
    try:
        found = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def add_project(name, folder):
    everything = projects()
    everything[name] = folder
    DATA.mkdir(parents=True, exist_ok=True)
    # Written to a new file and swapped in, so a crash cannot leave half a list.
    fresh = DATA / "projects.json.new"
    fresh.write_text(json.dumps(everything, indent=2), encoding="utf-8")
    fresh.replace(DATA / "projects.json")
