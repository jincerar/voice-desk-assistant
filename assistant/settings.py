import os
import re
import tomllib
from pathlib import Path

from assistant import store, system
from assistant.gate import claude_blocked
from assistant.keys import mask
from assistant.store import ROOT

CONTEXT_LIMIT = 20000


def context(folder):
    if not folder:
        return ""
    folder = Path(os.path.expandvars(os.path.expanduser(folder)))
    if not folder.is_dir():
        return ""
    files = [path for path in sorted(folder.iterdir()) if path.is_file() and path.suffix.lower() in (".md", ".txt")]
    parts = [f"## {path.name}\n{path.read_text(encoding='utf-8', errors='replace').strip()}" for path in files]
    return mask("\n\n".join(parts))[:CONTEXT_LIMIT]


def fill(text, config):
    return text.replace("{name}", config["name"]).replace("{owner}", config["owner"])


def load():
    config = tomllib.loads((ROOT / "config" / "settings.toml").read_text(encoding="utf-8"))
    if system.MAC:
        config.update(config.get("mac", {}))
    config.setdefault("name", "Assistant")
    config.setdefault("owner", "the owner")
    # Job branches carry the assistant's name, such as midna/fix-tests.
    config["branch"] = "-".join(re.findall(r"[a-z0-9]+", config["name"].lower())) or "job"
    # Projects the assistant created join the list; a name from the settings file wins.
    config["folders"] = {name: folder for name, folder in store.projects().items() if os.path.isdir(folder)} | {
        name: os.path.expandvars(os.path.expanduser(path)).replace("\\", "/")
        for name, path in config.get("folders", {}).items()
    }
    config["new_projects"] = os.path.expandvars(os.path.expanduser(config.get("new_projects_folder", ""))).replace("\\", "/")
    config["apps"] = {name: os.path.expanduser(os.path.expandvars(target)) for name, target in config.get("apps", {}).items()}
    # The program's own folder is closed to jobs.
    config["blocked"] = [str(ROOT)] + config.get("blocked_folders", []) + claude_blocked()
    config["own"] = [str(ROOT / "config"), str(ROOT / "data")]
    config["context"] = context(config.get("context_folder"))
    return config
