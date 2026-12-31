from __future__ import annotations


class SpeechToText:
    def __init__(self, language: str = "en-US") -> None:
        self.language = language

    def listen_once(self, timeout: int = 5, phrase_time_limit: int = 12) -> str:
        try:
            import speech_recognition as sr
        except ImportError as error:
            raise RuntimeError(
                "Voice input is optional. Install SpeechRecognition and PyAudio to enable microphone input."
            ) from error
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            return recognizer.recognize_google(audio, language=self.language)
        except sr.WaitTimeoutError as error:
            raise RuntimeError("No speech was detected before the listening timeout.") from error
        except sr.UnknownValueError as error:
            raise RuntimeError("I couldn't understand that audio. Please try again.") from error
        except sr.RequestError as error:
            raise RuntimeError(f"Speech recognition service error: {error}") from error
        except OSError as error:
            raise RuntimeError("The microphone could not be opened. Check microphone permissions and PyAudio.") from error
