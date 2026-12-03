import asyncio
import subprocess

import pytest

from assistant import approval, jobs


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs.store, "log", lambda *args, **fields: None)
    monkeypatch.setattr(jobs.store, "save_job", lambda job: None)
    monkeypatch.setattr(jobs, "JOBS", {})

    async def no_run(*args):
        pass

    monkeypatch.setattr(jobs, "_run", no_run)

    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "--no-verify", "-m", "first")
    return tmp_path, git


def start(folder, kind="work"):
    config = {"folders": {"play": str(folder)}, "branch": "pet"}
    return asyncio.run(jobs.start(kind, "play", "do a thing", config, None))


def test_a_work_job_is_refused_while_another_works_in_the_same_folder(project):
    folder, git = project
    jobs.JOBS["first"] = {"kind": "work", "folder": str(folder), "status": "running"}
    job = start(folder)
    assert job["status"] == "refused"
    assert "another job" in job["summary"]
    branches = subprocess.run(["git", "-C", str(folder), "branch", "--list", "pet/*"], capture_output=True, text=True)
    assert branches.stdout.strip() == ""


def test_a_work_job_is_refused_when_the_folder_is_on_no_branch(project):
    folder, git = project
    git("checkout", "-q", "--detach")
    job = start(folder)
    assert job["status"] == "refused"
    assert "not on a branch" in job["summary"]


def test_stopping_a_job_refuses_only_its_own_approvals():
    async def scenario():
        mine = asyncio.create_task(approval.ask({"id": "mine"}, "run: git push", "push"))
        other = asyncio.create_task(approval.ask({"id": "other"}, "run: git push", "push"))
        await asyncio.sleep(0)
        approval.refuse_job("mine")
        assert await mine is False
        assert not other.done()
        approval.refuse_all()
        assert await other is False

    asyncio.run(scenario())


@pytest.fixture
def nested(project, monkeypatch):
    folder, git = project
    monkeypatch.setattr(jobs.store, "approved", lambda folder: [])
    (folder / ".gitignore").write_text("private/\n", encoding="utf-8")
    (folder / "private").mkdir()
    (folder / "inner").mkdir()
    subprocess.run(["git", "-C", str(folder / "inner"), "init", "-q"], check=True, capture_output=True)
    job = {"kind": "work", "folder": str(folder)}
    config = {"blocked": [], "own": []}
    return folder, lambda tool, path: jobs._tier(job, config, tool, {"file_path": str(path)})[0]


def test_a_change_the_branch_can_hold_is_free(nested):
    folder, tier = nested
    assert tier("Write", folder / "src" / "new.txt") == "free"
    assert tier("Edit", folder / "a.txt") == "free"


def test_a_change_to_a_file_git_ignores_needs_approval(nested):
    folder, tier = nested
    assert tier("Write", folder / "private" / "notes.txt") == "ask"


def test_a_change_inside_a_project_inside_the_folder_needs_approval(nested):
    folder, tier = nested
    assert tier("Write", folder / "inner" / "deep" / "new.txt") == "ask"


def test_a_change_needs_approval_when_git_cannot_answer(tmp_path_factory, monkeypatch):
    monkeypatch.setattr(jobs.store, "approved", lambda folder: [])
    folder = tmp_path_factory.mktemp("not-a-project")
    job = {"kind": "work", "folder": str(folder)}
    tier = jobs._tier(job, {"blocked": [], "own": []}, "Write", {"file_path": str(folder / "sub" / "x.txt")})
    assert tier[0] == "ask"


def test_reading_those_files_stays_free(nested):
    folder, tier = nested
    assert tier("Read", folder / "private" / "notes.txt") == "free"
    assert tier("Read", folder / "inner" / "new.txt") == "free"


@pytest.fixture
def home(tmp_path, monkeypatch):
    saved = {}
    monkeypatch.setattr(jobs.store, "log", lambda *args, **fields: None)
    monkeypatch.setattr(jobs.store, "add_project", lambda name, folder: saved.update({name: folder}))
    return {"folders": {}, "new_projects": str(tmp_path).replace("\\", "/")}, tmp_path, saved


def test_a_new_project_is_a_clean_git_project_on_the_folder_list(home):
    config, place, saved = home
    name, problem = jobs.new_project("Recipe Box!", config)
    assert (name, problem) == ("recipe box", None)
    folder = place / "recipe-box"
    assert config["folders"]["recipe box"] == str(folder).replace("\\", "/")
    assert saved == config["folders"]
    commits = subprocess.run(["git", "-C", str(folder), "rev-list", "--count", "HEAD"], capture_output=True, text=True)
    assert commits.stdout.strip() == "1"
    status = subprocess.run(["git", "-C", str(folder), "status", "--porcelain"], capture_output=True, text=True)
    assert status.stdout.strip() == ""


def test_a_new_project_never_takes_a_folder_that_exists(home):
    config, place, saved = home
    (place / "recipe-box").mkdir()
    (place / "recipe-box" / "mine.txt").write_text("mine", encoding="utf-8")
    name, problem = jobs.new_project("recipe box", config)
    assert name is None
    assert "already" in problem
    assert saved == {}
    assert not (place / "recipe-box" / ".git").exists()


def test_a_new_project_never_takes_the_context_folder(home):
    config, place, saved = home
    config["context_folder"] = str(place / "pet-context")
    name, problem = jobs.new_project("pet context", config)
    assert name is None
    assert not (place / "pet-context").exists()


def test_a_new_project_needs_a_name_and_a_place(home):
    config, place, saved = home
    assert jobs.new_project("!!!", config)[0] is None
    assert jobs.new_project("recipe box", {"folders": {}})[0] is None
    assert list(place.iterdir()) == []


def test_a_new_project_never_takes_a_name_the_gatekeeper_would_block(home):
    config, place, saved = home
    config["blocked"] = [str(place / "pet")]
    name, problem = jobs.new_project("pet test project", config)
    assert name is None
    assert "protected" in problem
    assert list(place.iterdir()) == []
    assert jobs.new_project("recipe box", config)[0] == "recipe box"


def test_a_new_project_never_takes_a_name_windows_keeps_for_devices(home):
    config, place, saved = home
    for name in ("con", "COM1", "lpt9", "aux"):
        assert jobs.new_project(name, config)[0] is None
    assert list(place.iterdir()) == []


def test_a_new_project_that_git_cannot_start_leaves_nothing_behind(home, monkeypatch):
    config, place, saved = home
    real = jobs._git

    def no_commit(folder, *args):
        return subprocess.run(["git", "nonsense"], capture_output=True, text=True) if args[0] == "commit" else real(folder, *args)

    monkeypatch.setattr(jobs, "_git", no_commit)
    name, problem = jobs.new_project("recipe box", config)
    assert name is None
    assert "git" in problem
    assert list(place.iterdir()) == []
    assert config["folders"] == {} and saved == {}
    monkeypatch.setattr(jobs, "_git", real)
    assert jobs.new_project("recipe box", config)[0] == "recipe box"


def test_a_very_long_word_in_a_project_name_is_cut(home):
    config, place, saved = home
    name, problem = jobs.new_project("a" * 300, config)
    assert name == "a" * 30
    assert (place / ("a" * 30)).is_dir()
