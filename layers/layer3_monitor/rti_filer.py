import logging
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

def auto_file_rti(application, scheme, api_key: str = None):
    """
    Generates an RTI application text and simulates submission.
    """
    if not api_key:
        logger.warning(f"Simulating RTI filing for {application.id}. No API key.")
        return {"status": "FAILED_NO_KEY"}
        
    try:
         client = genai.Client(api_key=api_key)
         
         system_instruction = (
             "You are a legal AI that generates Right to Information (RTI) requests for Indian citizens. "
             "Write a formal RTI application addressed to the Public Information Officer (PIO) inquiring about "
             "the status of a delayed government scheme application. Keep it strictly legal, referencing the RTI Act 2005. "
             "Return ONLY the drafted letter text. Do not use placeholders like [Your Name], use the provided details."
         )
         
         prompt = (
             f"Draft an RTI for the scheme '{scheme.get('name')}'. "
             f"The application number is {application.acknowledgement_number or application.id}. "
             f"It was submitted on {application.submitted_at.strftime('%Y-%m-%d')} and has exceeded "
             f"the SLA of {scheme.get('processing_days_sla')} days."
         )
         
         response = client.models.generate_content(
             model='gemini-2.0-flash',
             contents=prompt,
             config=types.GenerateContentConfig(
                 system_instruction=system_instruction,
                 temperature=0.1
             )
         )
         
         rti_text = response.text
         logger.info(f"Generated RTI for {application.id}:\n{rti_text[:100]}...")
         
         # Placeholder for playright submitting to rtigov.in
         return {"status": "SUCCESS", "draft": rti_text}
         
    except Exception as e:
         logger.error(f"RTI Auto-filer failed: {e}")
         return {"status": "FAILED", "error": str(e)}
