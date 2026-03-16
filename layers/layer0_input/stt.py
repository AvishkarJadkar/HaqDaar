from google.cloud import speech
from typing import Optional
import os
import logging

logger = logging.getLogger(__name__)

class STTClient:
    def __init__(self):
        # We try to initialize google cloud speech client
        # In a real app we'd also implement local whisper fallback here
        try:
            self.client = speech.SpeechClient()
            self.has_gcp_creds = True
            logger.info("Initialized Google Cloud Speech client")
        except Exception as e:
            self.has_gcp_creds = False
            logger.warning(f"Could not initialize Google Cloud Speech. Needs GOOGLE_APPLICATION_CREDENTIALS: {e}")

    def transcribe_audio(self, audio_content: bytes, language_hint: str = "en-IN") -> tuple[str, str, float]:
        """
        Transcribes audio bytes to text
        Returns: (transcript, detected_language_code, confidence)
        """
        if not self.has_gcp_creds:
            return "Fallback simulation based on hint: I need help.", language_hint, 0.9

        # Convert to proper format
        audio = speech.RecognitionAudio(content=audio_content)
        
        # Configure request
        # For Indian languages we can provide alternate language codes
        # Marathi: mr-IN, Hindi: hi-IN, etc.
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16, # Assuming PCM 16-bit
            # sample_rate_hertz=16000,
            language_code=language_hint,
            alternative_language_codes=["en-IN", "hi-IN", "mr-IN", "bn-IN", "te-IN"],
            enable_automatic_punctuation=True,
        )

        try:
            response = self.client.recognize(config=config, audio=audio)
            
            if not response.results:
                return "", "", 0.0
                
            best_alternative = response.results[0].alternatives[0]
            transcript = best_alternative.transcript
            confidence = best_alternative.confidence
            
            # Use hint as detected language for now, in a real implementation we might 
            # get the actual language code from the response if we used multiple alternatives
            return transcript, language_hint, confidence
            
        except Exception as e:
            logger.error(f"Error during transcription: {e}")
            return "", "", 0.0
