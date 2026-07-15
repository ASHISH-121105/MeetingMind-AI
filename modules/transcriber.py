# =============== Commented code is for offline model =============

# from pathlib import Path
# from faster_whisper import WhisperModel
# from modules.translator import translate_to_english

import os
from pathlib import Path
from groq import Groq
from modules.translator import translate_to_english

#  CACHE_DIR = Path(
#      "models/whisper/models--Systran--faster-whisper-base/snapshots"
#  )

# snapshot_dirs = list(CACHE_DIR.iterdir())

# if not snapshot_dirs:
#     raise FileNotFoundError(
#         "No Faster-Whisper snapshot found."
#     )

# MODEL_PATH = snapshot_dirs[0]

# model = WhisperModel(
#     str(MODEL_PATH),
#     device="cpu",
#     compute_type="int8",
#     local_files_only=True
# )


def is_hinglish(text: str) -> bool:
    """
    Detects presence of Devanagari characters (Hindi/Hinglish mix)
    """
    return any('\u0900' <= c <= '\u097F' for c in text)


# def audio_to_text(audio_path):

#     segments, info = model.transcribe(
#         audio_path,
#         beam_size=5,
#         task="transcribe",
#         vad_filter=True,
#         word_timestamps=False
#     )

#     original_transcript = " ".join(
#         segment.text.strip()
#         for segment in segments
#     )

#     language = info.language

#     # Default: no translation
#     english_transcript = original_transcript

#     # Translate if Hindi OR Hinglish detected
#     if language == "hi" or is_hinglish(original_transcript):
#         english_transcript = translate_to_english(original_transcript)

#     return {
#         "original_transcript": original_transcript,
#         "english_transcript": english_transcript,
#         "language": language,
#         "duration": round(info.duration / 60, 2)
#     }

def audio_to_text(audio_path):
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    client = Groq(api_key=GROQ_API_KEY)

    
    with open(audio_path, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=(audio_path, file.read()),
            model="whisper-large-v3-turbo",
            response_format="verbose_json" # Requests duration and language metadata
        )
    
    
    original_transcript = transcription.text
    language = getattr(transcription, 'language', 'unknown')
    duration = getattr(transcription, 'duration', 0.0)

    
    english_transcript = original_transcript

    
    if language == "hi" or is_hinglish(original_transcript):
        english_transcript = translate_to_english(original_transcript)

    return {
        "original_transcript": original_transcript,
        "english_transcript": english_transcript,
        "language": language,
        "duration": round(duration / 60, 2) if duration else 0.0
    }