from __future__ import annotations

from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech


class VoiceManager:
    def __init__(self) -> None:
        self.recognizer = SpeechToText()
        self.synthesizer = TextToSpeech()

    def listen(self) -> str:
        return self.recognizer.listen_once()

    def speak(self, text: str) -> None:
        self.synthesizer.speak(text)
