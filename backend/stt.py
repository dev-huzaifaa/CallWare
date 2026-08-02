import os
import assemblyai as aai
from dotenv import load_dotenv

load_dotenv()
aai.settings.api_key = os.environ.get("ASSEMBLYAI_API_KEY")

def transcribe_audio(audio_url: str):
    config = aai.TranscriptionConfig(
        sentiment_analysis=True,
        speaker_labels=True
    )
    transcript = aai.Transcriber().transcribe(audio_url, config)
    return transcript