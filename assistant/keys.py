import getpass
import re

import keyring

SERVICE = "voice-desk-assistant"
NAME = "anthropic-api-key"
KEY_SHAPE = re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{20,}")


# Anything shaped like an API key is hidden before it is logged, shown or spoken.
def mask(text):
    return KEY_SHAPE.sub("[key hidden]", text)


def get_key():
    return keyring.get_password(SERVICE, NAME)


def set_key():
    key = getpass.getpass("Paste the API key (it will not show): ").strip()
    if not KEY_SHAPE.fullmatch(key):
        return False
    keyring.set_password(SERVICE, NAME, key)
    return True
