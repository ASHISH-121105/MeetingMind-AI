import os
from groq import Groq


# =========================================================
            #   Commented code is for offline model 
# =========================================================

# ============= CODE FOR OFFLINE MODEL ==================== 
# from transformers import MarianMTModel, MarianTokenizer
# from pathlib import Path

# MODEL_PATH = Path("models/opus-mt-hi-en")

# tokenizer = None
# model = None

# ============= CODE FOR OFFLINE MODEL ==================== 


def load_model():
    # global tokenizer, model

    # if tokenizer is None or model is None:
    #     tokenizer = MarianTokenizer.from_pretrained(
    #         MODEL_PATH,
    #         local_files_only=True
    #     )

    #     model = MarianMTModel.from_pretrained(
    #         MODEL_PATH,
    #         local_files_only=True
    #     )

    # return tokenizer, model
    return None, None


# def translate_to_english(text: str) -> str:
#     """
#     Translates Hindi/Hinglish text to English
#     """

#     if not text or text.strip() == "":
#         return ""

#     inputs = tokenizer(
#         text,
#         return_tensors="pt",
#         truncation=True,
#         max_length=512
#     )

#     output = model.generate(**inputs)

#     translated = tokenizer.decode(
#         output[0],
#         skip_special_tokens=True
#     )

#     return translated

def translate_to_english(text: str) -> str:
    """
    Translates Hindi/Hinglish text to English using Groq API
    """
    if not text or text.strip() == "":
        return ""

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    client = Groq(api_key=GROQ_API_KEY)

    # --- GROQ API TRANSLATION ---
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": "You are a professional translator. Translate the following Hindi or Hinglish text to English. Return ONLY the translated English text."
            },
            {
                "role": "user",
                "content": text,
            }
        ],
        model="llama3-8b-8192", 
    )
    
    return chat_completion.choices[0].message.content