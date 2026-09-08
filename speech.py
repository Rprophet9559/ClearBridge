"""Microphone transcription service using sounddevice (no PyAudio build needed)."""


class SpeechService:
    SAMPLE_RATE = 16_000
    RECORDING_SECONDS = 6

    def listen(self) -> str:
        try:
            import sounddevice as sd
            import speech_recognition as sr
        except ImportError as error:
            raise RuntimeError("Speech recognition is not installed. Run pip install -r requirements.txt.") from error

        try:
            recording = sd.rec(
                int(self.SAMPLE_RATE * self.RECORDING_SECONDS),
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="int16",
            )
            sd.wait()
            audio = sr.AudioData(recording.tobytes(), self.SAMPLE_RATE, 2)
            return sr.Recognizer().recognize_google(audio)
        except sr.UnknownValueError as error:
            raise RuntimeError("I could not understand that. Try one of the suggested phrases.") from error
        except sr.RequestError as error:
            raise RuntimeError("Speech recognition is unavailable. Check your internet connection.") from error
        except Exception as error:
            raise RuntimeError("Your microphone is unavailable. Check Windows microphone permissions and input device.") from error
