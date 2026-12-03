import json

import pytest

from assistant import face


def test_the_eight_states():
    assert face.STATES == [
        "sleeping",
        "idle",
        "listening",
        "thinking",
        "working",
        "needs approval",
        "done",
        "error",
    ]


@pytest.mark.parametrize(
    "message, expected",
    [
        (face.state("working"), {"type": "state", "state": "working"}),
        (face.text("Running the tests"), {"type": "text", "text": "Running the tests"}),
        (face.sound("done"), {"type": "sound", "name": "done"}),
        (face.ask("7", "fix-tests wants to run: git push"), {"type": "ask", "id": "7", "text": "fix-tests wants to run: git push"}),
    ],
)
def test_messages_to_the_face(message, expected):
    assert json.loads(face.encode(message)) == expected


def test_an_unknown_state_is_refused():
    with pytest.raises(ValueError):
        face.state("dancing")


@pytest.mark.parametrize(
    "raw, expected",
    [
        ('{"type": "answer", "id": "7", "approve": true}', {"type": "answer", "id": "7", "approve": True}),
        ('{"type": "answer", "id": "7", "approve": false}', {"type": "answer", "id": "7", "approve": False}),
        ('{"type": "button", "name": "stop", "action": "press"}', {"type": "button", "name": "stop", "action": "press"}),
    ],
)
def test_messages_from_the_face(raw, expected):
    assert face.decode(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        '{"type": "state", "state": "idle"}',
        '{"type": "answer", "id": "7"}',
        '{"type": "answer", "id": "7", "approve": "yes"}',
        '{"type": "button", "name": "launch", "action": "press"}',
        '{"type": "button", "name": "talk", "action": "down"}',
        '{"type": "button", "name": "stop", "action": "explode"}',
        '{"type": "answer", "id": "' + "9" * 500 + '", "approve": true}',
    ],
)
def test_anything_else_from_the_face_is_ignored(raw):
    assert face.decode(raw) is None
