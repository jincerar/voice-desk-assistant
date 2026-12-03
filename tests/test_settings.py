from assistant.settings import context


def test_context_is_the_text_files_of_the_folder_in_name_order(tmp_path):
    (tmp_path / "b-projects.md").write_text("The site is the main project.", encoding="utf-8")
    (tmp_path / "a-me.txt").write_text("Sam builds small tools.", encoding="utf-8")
    (tmp_path / "photo.png").write_bytes(b"\x89PNG")
    assert context(str(tmp_path)) == "## a-me.txt\nSam builds small tools.\n\n## b-projects.md\nThe site is the main project."


def test_capital_endings_count_and_a_folder_named_like_a_file_is_skipped(tmp_path):
    (tmp_path / "NOTES.TXT").write_text("Capital ending.", encoding="utf-8")
    (tmp_path / "old.md").mkdir()
    assert context(str(tmp_path)) == "## NOTES.TXT\nCapital ending."


def test_no_folder_means_no_context(tmp_path):
    assert context("") == ""
    assert context(None) == ""
    assert context(str(tmp_path / "missing")) == ""


def test_context_is_cut_at_a_limit_and_hides_keys(tmp_path):
    (tmp_path / "a.md").write_text("key sk-ant-api03-" + "a" * 60 + " end " + "x" * 30000, encoding="utf-8")
    text = context(str(tmp_path))
    assert len(text) <= 20000
    assert "sk-ant-api03" not in text


def test_projects_pet_made_join_the_folder_list(tmp_path, monkeypatch):
    from assistant import settings

    made = tmp_path / "recipe-box"
    made.mkdir()
    monkeypatch.setattr(settings.store, "projects", lambda: {"recipe box": str(made), "gone": str(tmp_path / "gone")})
    folders = settings.load()["folders"]
    assert folders["recipe box"] == str(made)
    assert "gone" not in folders
    assert "playground" in folders


def test_a_folder_from_the_settings_file_wins_over_a_project_with_the_same_name(tmp_path, monkeypatch):
    from assistant import settings

    monkeypatch.setattr(settings.store, "projects", lambda: {"playground": str(tmp_path)})
    assert settings.load()["folders"]["playground"] != str(tmp_path)


def test_the_names_come_from_the_settings_file():
    from assistant import settings

    config = settings.load()
    assert config["name"] and config["owner"]
    assert config["branch"] == config["name"].lower()
    assert settings.fill("{name} works for {owner}.", {"name": "Pip", "owner": "Sam"}) == "Pip works for Sam."


def test_the_programs_own_folder_is_closed_to_jobs():
    from assistant import settings

    assert str(settings.ROOT) in settings.load()["blocked"]


def test_a_settings_file_without_names_still_loads(tmp_path, monkeypatch):
    from assistant import settings

    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "settings.toml").write_text("face_port = 1\n", encoding="utf-8")
    monkeypatch.setattr(settings, "ROOT", tmp_path)
    monkeypatch.setattr(settings.store, "projects", lambda: {})
    config = settings.load()
    assert config["name"] == "Assistant" and config["owner"] == "the owner"
    assert config["branch"] == "assistant"


def test_on_a_mac_the_mac_values_replace_the_others(monkeypatch):
    from assistant import settings

    monkeypatch.setattr(settings.system, "MAC", False)
    windows = settings.load()
    monkeypatch.setattr(settings.system, "MAC", True)
    mac = settings.load()
    assert windows["talk_key"] == "ctrl_r" and mac["talk_key"] == "alt_r"
    assert mac["kill_shortcut"] != windows["kill_shortcut"]


def test_the_playground_is_the_one_the_script_makes():
    from assistant import settings
    from scripts import make_playground

    assert settings.load()["folders"]["playground"] == str(make_playground.FOLDER).replace("\\", "/")


def test_a_listed_folder_to_open_is_a_full_path():
    from assistant import settings

    assert not settings.load()["apps"]["playground folder"].startswith("~")
