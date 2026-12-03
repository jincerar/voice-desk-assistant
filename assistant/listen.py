import threading

RATE = 16000
# Shorter recordings are accidental key taps.
SHORTEST = 0.3
# The laptop microphone gives about 0.3 s of dead signal after it opens.
# It counts as ready once a block is louder than ASLEEP, or after WAKE seconds.
ASLEEP = 5e-05
WAKE = 0.5


def tidy(text):
    return " ".join(word for word in text.split() if any(char.isalnum() for char in word))


class Listener:
    def __init__(self, model_name):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(model_name, device="cpu", compute_type="int8")
        self.lock = threading.Lock()
        self.stream = None
        self.pieces = []
        self.heard = 0
        self.on_ready = None

    def start(self, on_ready=None):
        import sounddevice as sd

        with self.lock:
            if self.stream:
                return False
            self.pieces = []
            self.heard = 0
            self.on_ready = on_ready
            self.stream = sd.InputStream(samplerate=RATE, channels=1, dtype="float32", callback=self._collect)
            self.stream.start()
            return True

    def _collect(self, data, frames, time, status):
        self.pieces.append(data.copy())
        self.heard += frames
        ready = self.on_ready
        if ready and (abs(data).max() > ASLEEP or self.heard > RATE * WAKE):
            self.on_ready = None
            ready()

    def stop(self):
        import numpy as np

        with self.lock:
            if not self.stream:
                return None
            self.on_ready = None
            stream, self.stream = self.stream, None
            pieces, self.pieces = self.pieces, []
            try:
                stream.stop()
            finally:
                stream.close()
        if not pieces:
            return ""
        return self.hear(np.concatenate(pieces)[:, 0])

    def hear(self, sound):
        if len(sound) < RATE * SHORTEST:
            return ""
        # The penalty and the token limit stop the model from repeating itself for seconds on a short sentence.
        segments, _ = self.model.transcribe(
            sound,
            language="en",
            beam_size=1,
            vad_filter=True,
            condition_on_previous_text=False,
            repetition_penalty=1.2,
            max_new_tokens=int(len(sound) / RATE * 8) + 16,
        )
        return tidy(" ".join(segment.text for segment in segments))
