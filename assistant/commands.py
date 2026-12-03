import re

STOP = {"stop", "stop everything", "stop all"}
YES = {"yes", "y", "yeah", "yep", "ok", "okay", "sure", "approve"}
NO = {"no", "n", "nope", "refuse", "cancel"}


# Only a typed line can quit or kill, and a yes never approves: approval is a click on the face.
def route(line, pending, spoken):
    words = re.sub(r"[^\w\s]", "", line).lower().split()
    if not words:
        return "nothing"
    text = " ".join(words)
    if not spoken and text in ("quit", "exit"):
        return "quit"
    if not spoken and text == "kill":
        return "kill"
    if text in STOP:
        return "stop"
    if pending and words[0] in NO:
        return "refuse"
    if pending and words[0] in YES:
        return "click only"
    return "talk"
