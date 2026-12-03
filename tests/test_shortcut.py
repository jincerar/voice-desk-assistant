import sys

import pytest

from assistant.__main__ import shortcut

# The key codes below are Windows ones.
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows key codes")

PRESS = 0x0100
KEYS = {"left ctrl": 162, "right ctrl": 163, "left alt": 164, "right alt": 165, "k": 0x4B, "j": 0x4A}


def fires(*names):
    fired = []
    listener = shortcut("<ctrl>+<alt>+k", lambda: fired.append(True))
    for name in names:
        listener._on_press(listener._event_to_key(PRESS, KEYS[name]), False)
    return bool(fired)


@pytest.mark.parametrize("ctrl", ["left ctrl", "right ctrl"])
@pytest.mark.parametrize("alt", ["left alt", "right alt"])
def test_the_kill_shortcut_fires_with_either_ctrl_and_either_alt(ctrl, alt):
    assert fires(ctrl, alt, "k")


def test_other_keys_do_not_fire_it():
    assert not fires("left ctrl", "k")
    assert not fires("left alt", "k")
    assert not fires("right ctrl", "right alt", "j")
