from langdetect import detect
import logging

logger = logging.getLogger(__name__)

# Map common langdetect codes to BCP-47 codes used by APIs
LANGUAGE_MAP = {
    "mr": "mr-IN", # Marathi
    "hi": "hi-IN", # Hindi
    "en": "en-IN", # English
    "bn": "bn-IN", # Bengali
    "te": "te-IN", # Telugu
    "ta": "ta-IN", # Tamil
    "gu": "gu-IN", # Gujarati
    "kn": "kn-IN", # Kannada
    "ml": "ml-IN", # Malayalam
    "pa": "pa-IN", # Punjabi
    "or": "or-IN", # Odia
    "ur": "ur-IN", # Urdu
    "as": "as-IN", # Assamese
}

def detect_language(text: str) -> str:
    """
    Detects the language of the given text and returns the BCP-47 code.
    Defaults to 'en-IN' if detection fails.
    """
    if not text or len(text.strip()) < 3:
         return "en-IN"
         
    try:
        lang_code = detect(text)
        bcp47_code = LANGUAGE_MAP.get(lang_code, "en-IN")
        logger.debug(f"Detected language '{lang_code}', mapped to '{bcp47_code}'")
        return bcp47_code
    except Exception as e:
        logger.warning(f"Language detection failed for text: '{text}'. Error: {e}")
        return "en-IN"

def get_language_name(bcp47_code: str) -> str:
     """Returns human readable language name for prompts."""
     names = {
          "mr-IN": "Marathi",
          "hi-IN": "Hindi",
          "en-IN": "English",
          "bn-IN": "Bengali",
          "te-IN": "Telugu",
          "ta-IN": "Tamil",
          "gu-IN": "Gujarati"
     }
     return names.get(bcp47_code, "English")
