import pytest

from assistant import apps, store


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path / "data")


ENTRIES = {"Playground site": "http://127.0.0.1:8000", "notes": "C:/Users/sam/notes.txt"}


def test_a_listed_entry_opens():
    opened = []
    ok, message = apps.open_entry("notes", ENTRIES, opened.append)
    assert ok
    assert opened == ["C:/Users/sam/notes.txt"]
    assert "notes" in message


def test_the_name_is_matched_without_caring_about_case():
    opened = []
    ok, _ = apps.open_entry("playground SITE", ENTRIES, opened.append)
    assert ok
    assert opened == ["http://127.0.0.1:8000"]


def test_anything_else_is_refused_and_nothing_opens():
    opened = []
    for name in ("calculator", "C:/Windows/System32/cmd.exe", "http://example.com", ""):
        ok, message = apps.open_entry(name, ENTRIES, opened.append)
        assert not ok
        assert "not on the list" in message
    assert opened == []
