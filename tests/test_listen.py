from assistant.listen import tidy


def test_stray_marks_the_model_adds_are_dropped():
    assert tidy(" How are you? // // ") == "How are you?"


def test_ordinary_sentences_are_kept():
    assert tidy("No, don't do that.  Stop!") == "No, don't do that. Stop!"


def test_only_marks_is_nothing():
    assert tidy("// ...") == ""


def microphone(fired):
    import numpy as np

    from assistant.listen import Listener

    listener = Listener.__new__(Listener)
    listener.pieces = []
    listener.heard = 0
    listener.on_ready = lambda: fired.append(True)

    def feed(level, seconds=0.05):
        block = np.full((int(16000 * seconds), 1), level, dtype="float32")
        listener._collect(block, len(block), None, None)

    return feed


def test_ready_fires_once_when_the_microphone_wakes_up():
    fired = []
    feed = microphone(fired)
    for _ in range(6):
        feed(3e-05)
    assert fired == []
    feed(4e-04)
    feed(2e-02)
    assert fired == [True]


def test_ready_fires_after_half_a_second_in_a_silent_room():
    fired = []
    feed = microphone(fired)
    for _ in range(10):
        feed(3e-05)
    assert fired == []
    feed(3e-05)
    assert fired == [True]
