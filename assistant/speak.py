import queue
import re
import threading

from assistant.keys import mask
from assistant.store import DATA

VOICES = DATA / "voices"


def clean(text):
    text = re.sub(r"[`*_#]", "", text)
    text = mask(text).replace("[key hidden]", "")
    return " ".join(text.split())


class Speaker:
    def __init__(self, voice_name):
        import numpy as np
        import sounddevice as sd
        from piper import PiperVoice

        self.voice = PiperVoice.load(VOICES / f"{voice_name}.onnx")
        # Opened once and kept open: opening the speaker costs about half a second per reply.
        self.stream = sd.OutputStream(samplerate=self.voice.config.sample_rate, channels=1, dtype="int16")
        self.stream.start()
        rate = self.voice.config.sample_rate
        moments = np.arange(int(rate * 0.09)) / rate
        fade = np.minimum(1, np.minimum(moments, 0.09 - moments) / 0.01)
        self.beep = (np.sin(2 * np.pi * 880 * moments) * fade * 6000).astype("int16")
        self.waiting = queue.Queue()
        self.turn = 0
        threading.Thread(target=self._work, daemon=True).start()

    def say(self, text, on_first=None):
        text = clean(text)
        if text:
            self.waiting.put((text, self.turn, on_first))

    # Raising the turn drops everything queued or playing from before.
    def hush(self):
        self.turn += 1

    def tone(self):
        self.waiting.put((None, self.turn, None))

    def _work(self):
        while True:
            text, turn, on_first = self.waiting.get()
            if turn != self.turn:
                continue
            try:
                if text is None:
                    self.stream.write(self.beep)
                else:
                    self._play(text, turn, on_first)
            except Exception as error:
                print(f"  (could not speak: {type(error).__name__}: {error})", flush=True)

    def _play(self, text, turn, on_first):
        step = self.voice.config.sample_rate // 10
        for chunk in self.voice.synthesize(text):
            samples = chunk.audio_int16_array
            for start in range(0, len(samples), step):
                if turn != self.turn:
                    self.stream.abort()
                    self.stream.start()
                    return
                if on_first:
                    on_first()
                    on_first = None
                self.stream.write(samples[start : start + step])
