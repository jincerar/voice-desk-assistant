import pytest

from assistant.speak import Speaker, clean

FAKE_KEY = "sk-ant-" + "a1B2c3D4e5" * 4


class Line:
    def __init__(self, items):
        self.items = items

    def get(self):
        if not self.items:
            raise KeyboardInterrupt
        return self.items.pop(0)


class Sound:
    def __init__(self):
        self.written = []

    def write(self, samples):
        self.written.append(samples)


def test_a_tone_from_before_the_last_hush_is_not_played():
    speaker = Speaker.__new__(Speaker)
    speaker.beep = "beep"
    speaker.stream = Sound()
    speaker.turn = 2
    speaker.waiting = Line([(None, 1, None), (None, 2, None)])
    with pytest.raises(KeyboardInterrupt):
        speaker._work()
    assert speaker.stream.written == ["beep"]


def test_a_key_is_left_out_of_what_is_spoken():
    spoken = clean(f"Your key is {FAKE_KEY} and it works.")
    assert FAKE_KEY not in spoken
    assert "key hidden" not in spoken
    assert spoken == "Your key is and it works."


def test_a_key_broken_up_by_writing_marks_is_left_out_too():
    broken = FAKE_KEY[:17] + "`" + FAKE_KEY[17:30] + "*" + FAKE_KEY[30:]
    spoken = clean(f"Your key is {broken} and it works.")
    assert FAKE_KEY not in spoken
    assert spoken == "Your key is and it works."


def test_writing_marks_are_not_spoken():
    assert clean("Commit `152ba5a` is on **main**.") == "Commit 152ba5a is on main."


def test_nothing_to_say():
    assert clean("  ") == ""
