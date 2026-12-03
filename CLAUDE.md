# Voice desk assistant

A voice assistant for one person, on Windows or macOS. A small agent (`assistant/creature.py`) hands coding work to **jobs**: Claude Code sessions without a window. Every action of a job passes the **gate** (`assistant/gate.py`), which sorts it into free, ask or never.

## Run and test
- Start: `uv run python -m assistant`, or `Start.cmd` (Windows) or `start.command` (Mac). The owner runs `key set` and `voice setup` once.
- Tests: `uv run pytest -q`.
- `python -m scripts.make_playground` rebuilds the throwaway project that jobs are tested in.

## Rules that hold
- Approval is a click on the face. Typed and spoken words can refuse and stop; only a typed line can quit or kill.
- A work job runs on its own branch, named after the assistant, and the folder returns to the branch it started on.
- Protected folders match by how the path starts. Keep that strict.
- The program's own folder is closed to jobs.
- Sound stays in memory, and the microphone is open only while the talk key is held.
- Text passes `keys.mask` before it is logged, shown or spoken. The API key lives in the system's key store and the owner enters it.
- What differs by system lives in `assistant/system.py`. The gate's path rules switch on `gate.WINDOWS`, and both sets of rules are tested on any machine (`tests/test_gate.py`, `tests/test_gate_mac.py`).
- Comments are one line and say why.

## Where to tune
- `config/settings.toml`: the names, models, folders, keys and ports.
- `config/personality.md`: the character. `{name}` and `{owner}` are filled in from the settings.
- `assistant/face_page/`: the face. `?state=idle` on the page address previews a mood.
- `data/` (ignored by git): the log, notes, approvals, voices and the projects the assistant created.
