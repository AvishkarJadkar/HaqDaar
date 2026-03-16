import base64
import json
import logging
from groq import Groq

logger = logging.getLogger(__name__)

class DocumentCollector:
    def __init__(self, api_key: str):
        self.api_key = api_key
        
    def verify_document(self, image_path: str, doc_type: str, user_profile: dict = None) -> dict:
        """
        Uses Groq Vision (llama-3.2-90b-vision-preview) to OCR and verify the document.
        """
        if not self.api_key:
            return {"verified": False, "error": "No Groq API Key provided"}
            
        client = Groq(api_key=self.api_key)
        
        try:
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')
            
            system_prompt = (
                f"You are a document verification AI for HaqDaar. Analyze the image and verify it is a valid {doc_type}. "
                "Extract the following fields accurately: 'name', 'id_number', 'dob', 'address'. "
                "Return valid JSON strictly: {'is_valid': bool, 'extracted': { ... }, 'confidence': float}"
            )
            
            completion = client.chat.completions.create(
                model="llama-3.2-90b-vision-preview",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": system_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                },
                            },
                        ],
                    }
                ],
                response_format={"type": "json_object"},
            )
            
            result = json.loads(completion.choices[0].message.content)
            
            # Basic verification check if profile name is provided
            if user_profile and user_profile.get("name") and result.get("is_valid"):
                extracted_name = result.get("extracted", {}).get("name", "").lower()
                profile_name = user_profile.get("name", "").lower()
                if profile_name not in extracted_name:
                    logger.warning(f"Name mismatch: Extracted '{extracted_name}' vs Profile '{profile_name}'")
                    # result["is_valid"] = False # Be lenient for POC
            
            return {
                "verified": result.get("is_valid", False),
                "extracted_data": result.get("extracted", {}),
                "confidence": result.get("confidence", 0.0)
            }
            
        except Exception as e:
            logger.error(f"Groq Vision verification failed: {e}")
            return {"verified": False, "error": str(e)}
