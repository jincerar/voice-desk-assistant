import pytest

from assistant.commands import route


@pytest.mark.parametrize(
    "line, pending, spoken, expected",
    [
        ("quit", False, False, "quit"),
        ("exit", False, False, "quit"),
        ("Quit.", False, True, "talk"),
        ("kill", False, False, "kill"),
        ("Kill.", False, True, "talk"),
        ("stop", False, False, "stop"),
        ("Stop.", False, True, "stop"),
        ("Stop everything!", False, True, "stop"),
        ("Stop the sleep job.", False, True, "talk"),
        ("no", True, False, "refuse"),
        ("No.", True, True, "refuse"),
        ("No, don't do that.", True, True, "refuse"),
        ("Cancel it.", True, True, "refuse"),
        ("Refuse.", True, True, "refuse"),
        ("no", False, False, "talk"),
        ("yes", True, False, "click only"),
        ("Yes, approve it.", True, True, "click only"),
        ("Okay.", True, True, "click only"),
        ("Approve.", True, True, "click only"),
        ("Yeah, go ahead.", True, True, "click only"),
        ("yes", False, False, "talk"),
        ("", False, True, "nothing"),
        ("  ", False, False, "nothing"),
        ("...", False, True, "nothing"),
        ("What changed in playground?", True, True, "talk"),
        ("Notice the yes in this sentence.", True, True, "talk"),
    ],
)
def test_route(line, pending, spoken, expected):
    assert route(line, pending, spoken) == expected
