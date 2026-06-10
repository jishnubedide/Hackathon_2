import hashlib
import os
import shutil
from gtts import gTTS

class TTSService:
    def __init__(self, cache_dir: str = ".temp_audio"):
        self.cache_dir = os.path.abspath(cache_dir)
        os.makedirs(self.cache_dir, exist_ok=True)

    def synthesize_audio(self, text: str, language: str) -> str:
        """
        Synthesizes the given text into an MP3 file using gTTS.
        Languages supported: 'english' (maps to 'en') or 'telugu' (maps to 'te').
        Returns the absolute path of the generated/cached MP3 file.
        """
        if not text.strip():
            raise ValueError("Text content cannot be empty.")

        # Map display language names to gTTS language codes
        lang_code = "te" if language.lower() == "telugu" else "en"

        # Generate a unique MD5 hash based on text and language code
        payload = f"{text.strip()}_{lang_code}".encode("utf-8")
        file_hash = hashlib.md5(payload).hexdigest()
        output_filename = f"{file_hash}.mp3"
        output_path = os.path.join(self.cache_dir, output_filename)

        # Check if the file is already cached
        if os.path.exists(output_path):
            return output_path

        # Generate the audio file online
        tts = gTTS(text=text, lang=lang_code)
        tts.save(output_path)

        return output_path

    def clear_cache(self):
        """
        Clears all cached MP3 files in the temporary directory.
        """
        if os.path.exists(self.cache_dir):
            shutil.rmtree(self.cache_dir)
            os.makedirs(self.cache_dir, exist_ok=True)
