# =============== Commented code is for offline model =================
from pathlib import Path
import os

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if GROQ_API_KEY:
    print("Running in Cloud Mode: Skipping local model validation.")
else:
    print("Running in Local Mode: Validating offline models...")

    REQUIRED_MODELS = [
        "models/opus-mt-hi-en",
        "models/whisper"
    ]

    for path in REQUIRED_MODELS:
        if not Path(path).exists():
            raise FileNotFoundError(
                f"Missing model: {path}"
            )