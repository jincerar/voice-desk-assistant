import queue
import re
import statistics
import time

import numpy as np

from assistant import listen, settings, speak
from assistant.__main__ import hold_to_talk

OTHER = "small.en"
SENTENCES = [
    "Start a work job in playground that runs git push.",
    "Work in the Claude folder.",
    "Which folder has unsaved changes?",
    "The line is in the notes file.",
    "Add a function that reverses a text, with a test for it.",
    "List the folders inside downloads.",
    "What changed in playground since yesterday?",
    "Run the tests in playground and fix what fails.",
    "Start a new project called recipe box.",
    "Show me that job.",
]


def words(text):
    return re.sub(r"[^\w\s]", "", text.lower()).split()


def compare(listeners, wanted, sound):
    results = {}
    for name, listener in listeners.items():
        start = time.time()
        heard = listener.hear(sound)
        took = time.time() - start
        right = words(heard) == words(wanted)
        results[name] = (right, took)
        print(f"   {name:9} {took:.2f} s  {'right' if right else 'WRONG'}  {heard or '(nothing)'}", flush=True)
    return results


def main():
    config = settings.load()
    listeners = {name: listen.Listener(name) for name in (config["listen_model"], OTHER)}
    speaker = speak.Speaker(config["voice"])
    microphone = listeners[config["listen_model"]]
    takes = queue.Queue()

    def up():
        with microphone.lock:
            stream, microphone.stream = microphone.stream, None
            pieces, microphone.pieces = microphone.pieces, []
            if stream:
                stream.stop()
                stream.close()
        takes.put(np.concatenate(pieces)[:, 0] if pieces else np.zeros(0, dtype="float32"))

    hold_to_talk(config["talk_key"], lambda: microphone.start(speaker.tone), up)
    print(f"Hold {config['talk_key']}, wait for the tone, read the sentence aloud, let go.")
    print("Each recording is heard by both listening models. Nothing is saved; only these lines are printed.")
    scores = {name: [] for name in listeners}
    for number, wanted in enumerate(SENTENCES, 1):
        print(f"\n{number}. Say: {wanted}", flush=True)
        sound = takes.get()
        while len(sound) < listen.RATE * listen.SHORTEST:
            sound = takes.get()
        for name, result in compare(listeners, wanted, sound).items():
            scores[name].append(result)
    print("\n| Model | Sentences right, word for word | Middle seconds to hear |")
    print("|---|---|---|")
    for name, results in scores.items():
        right = sum(1 for ok, _ in results if ok)
        middle = statistics.median(took for _, took in results)
        print(f"| {name} | {right} of {len(results)} | {middle:.2f} |")


if __name__ == "__main__":
    main()
