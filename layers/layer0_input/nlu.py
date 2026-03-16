import json
import logging
from groq import Groq
from pydantic import BaseModel, ConfigDict
from core.state import UserProfile

logger = logging.getLogger(__name__)

def extract_profile_from_text(text: str, current_profile: UserProfile, api_key: str) -> tuple[UserProfile, str]:
    """
    Uses Groq to extract user demographic and life event info from unstructured text
    and updates the given UserProfile.
    Also returns the translated intent in English.
    """
    if not api_key:
        logger.warning("No Groq API Key provided. Returning empty extraction.")
        return current_profile, text
        
    client = Groq(api_key=api_key)
    
    # We ask Groq to output JSON that matches our UserProfile schema partially
    system_instruction = (
        "You are an AI assistant for HaqDaar, an Indian Govt Schemes portal. "
        "Extract demographic and life-event information from the user's message. "
        "The message may be in any Indian language. "
        "Also provide a clear English translation of their core intent. "
        "Return the data strictly as a valid JSON object with these exact keys: "
        "'english_intent' (string), "
        "'name' (string or null), "
        "'age' (integer or null), "
        "'gender' (string: 'male', 'female', 'other', or null), "
        "'marital_status' (string: 'single', 'married', 'widow', 'widower', 'divorced' or null), "
        "'income_annual' (integer or null), "
        "'state' (string 2-letter code e.g. 'MH' or null), "
        "'recent_life_event' (string short description e.g. 'husband_died', 'job_loss' or null), "
        "'has_aadhaar' (boolean or null)"
    )
    
    # Construct context from current profile to help resolution
    profile_context = current_profile.model_dump_json(exclude={'user_id'})
    
    prompt = f"Current Knowledge about user:\n{profile_context}\n\nUser Message: \"{text}\"\n\nUpdate the profile attributes if found in the message."
    
    try:
        response = client.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        
        # Parse the JSON response
        result = json.loads(response.choices[0].message.content)
        
        # Update the profile
        updated_profile = current_profile.model_copy()
        for key, value in result.items():
            if key in updated_profile.model_fields and value is not None:
                setattr(updated_profile, key, value)
                
        english_intent = result.get('english_intent', text)
        return updated_profile, english_intent
        
    except Exception as e:
        logger.error(f"NLU extraction failed: {e}")
        return current_profile, text
