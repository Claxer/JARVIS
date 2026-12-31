from __future__ import annotations


class TextToSpeech:
    def __init__(self, rate: int = 185, volume: float = 0.9) -> None:
        self.rate = rate
        self.volume = max(0.0, min(volume, 1.0))

    def speak(self, text: str) -> None:
        try:
            import pyttsx3
        except ImportError as error:
            raise RuntimeError("Voice output is optional. Install pyttsx3 to enable spoken responses.") from error
        engine = pyttsx3.init()
        engine.setProperty("rate", self.rate)
        engine.setProperty("volume", self.volume)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
