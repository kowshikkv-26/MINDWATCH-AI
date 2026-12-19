import speech_recognition as sr
import os
from pydub import AudioSegment
import logging
import static_ffmpeg
import imageio_ffmpeg as im_ffm

# Explicitly set the path to ffmpeg so pydub doesn't rely on system PATH
static_ffmpeg.add_paths()
AudioSegment.converter = im_ffm.get_ffmpeg_exe()

logger = logging.getLogger(__name__)

class AudioProcessor:
    """
    Handles audio processing and transcription using SpeechRecognition.
    """
    def __init__(self):
        self.recognizer = sr.Recognizer()

    def transcribe_audio(self, file_path: str) -> str:
        """Transcribe an audio file and always remove converted temporary data."""
        converted_path = None
        try:
            if not file_path.lower().endswith(".wav"):
                logger.info("Converting audio to WAV format")
                audio = AudioSegment.from_file(file_path)
                converted_path = file_path.rsplit(".", 1)[0] + ".wav"
                audio.export(converted_path, format="wav")
                target_file = converted_path
            else:
                target_file = file_path

            with sr.AudioFile(target_file) as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio_data = self.recognizer.record(source)

            logger.info("Transcribing audio")
            return self.recognizer.recognize_google(audio_data)

        except sr.UnknownValueError:
            logger.error("Speech Recognition could not understand the audio (No speech detected)")
            return ""
        except sr.RequestError as error:
            logger.error("Speech Recognition service failed: %s", error)
            return f"[Error: Speech Recognition service failed ({error})]"
        except Exception as error:
            logger.error("Error processing audio file: %s", error)
            return f"[Error: {error}]"
        finally:
            if converted_path:
                try:
                    os.remove(converted_path)
                except FileNotFoundError:
                    pass
                except OSError:
                    logger.warning("Could not remove converted audio file %s", converted_path)
