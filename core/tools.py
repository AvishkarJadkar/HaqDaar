"""
Custom Qwen-Agent tools for the HaqDaar government schemes assistant.
Each tool is a BaseTool subclass that the agent can autonomously call.
"""
import json
import logging
from qwen_agent.tools.base import BaseTool, register_tool

from layers.layer0_input.language import detect_language
from layers.layer1_eligibility.scheme_db import SchemeDB
from layers.layer1_eligibility.matcher import RuleMatcher
from layers.layer2_application.form_filler import AsyncFormFiller
from layers.layer2_application.doc_collector import DocumentCollector

from config import settings

logger = logging.getLogger(__name__)

# Shared instances
_scheme_db = SchemeDB()
_matcher = RuleMatcher(_scheme_db)
_form_filler = AsyncFormFiller(headless=False) 
_doc_collector = DocumentCollector(api_key=settings.GROQ_API_KEY)

@register_tool('extract_user_profile')
class ExtractUserProfile(BaseTool):
    """Extracts demographic and life-event information from a user message."""
    
    description = (
        'Extract structured demographic info from a user message in any Indian language. '
        'Call this tool whenever the user shares personal details like age, gender, state, '
        'marital status, income, or life events (e.g. husband died, crop damage, job loss). '
        'Input: the user message text. '
        'Output: a JSON object with extracted fields.'
    )
    parameters = [{
        'name': 'user_message',
        'type': 'string',
        'description': 'The raw user message to extract profile info from',
        'required': True,
    }]

    def call(self, params: str, **kwargs) -> str:
        params = json.loads(params)
        message = params.get('user_message', '')
        
        # Use langdetect for language
        lang = detect_language(message)
        
        # Return a structured extraction prompt result
        # The agent itself will parse the user message using its own LLM capabilities
        # We just provide the language detection result
        result = {
            'detected_language': lang,
            'instruction': (
                'Based on the user message, extract these fields as JSON: '
                'name, age (int), gender (male/female/other), '
                'marital_status (single/married/widow/widower/divorced), '
                'income_annual (int), state (2-letter code like MH, UP, RJ), '
                'recent_life_event (short desc like husband_died, crop_damage), '
                'has_aadhaar (bool). Set null for unknown fields.'
            ),
            'user_message': message,
        }
        return json.dumps(result, ensure_ascii=False)


@register_tool('find_matching_schemes')
class FindMatchingSchemes(BaseTool):
    """Finds government schemes the user is eligible for based on their profile."""
    
    description = (
        'Find government welfare schemes that match a user profile. '
        'Call this tool AFTER you have extracted the user profile (age, gender, state, marital_status, etc). '
        'Input: user profile fields as JSON. '
        'Output: list of matching schemes with benefits and eligibility details.'
    )
    parameters = [
        {'name': 'age', 'type': 'integer', 'description': 'User age', 'required': False},
        {'name': 'gender', 'type': 'string', 'description': 'male/female/other', 'required': False},
        {'name': 'state', 'type': 'string', 'description': '2-letter state code (MH, UP, etc)', 'required': False},
        {'name': 'marital_status', 'type': 'string', 'description': 'single/married/widow/widower/divorced', 'required': False},
        {'name': 'income_annual', 'type': 'integer', 'description': 'Annual income in INR', 'required': False},
        {'name': 'recent_life_event', 'type': 'string', 'description': 'Recent life event like husband_died', 'required': False},
    ]

    def call(self, params: str, **kwargs) -> str:
        params = json.loads(params)
        
        # Build a minimal UserProfile-like object for the matcher
        from core.state import UserProfile
        profile = UserProfile(
            user_id='agent_user',
            age=params.get('age'),
            gender=params.get('gender'),
            state=params.get('state'),
            marital_status=params.get('marital_status'),
            income_annual=params.get('income_annual'),
            recent_life_event=params.get('recent_life_event'),
        )
        
        eligible = _matcher.find_eligible_schemes(profile)
        
        if not eligible:
            return json.dumps({
                'status': 'no_match',
                'message': 'No matching schemes found for this profile. Ask for more details.',
                'schemes': []
            }, ensure_ascii=False)
        
        # Return scheme details for the agent to present
        schemes_out = []
        for s in eligible:
            schemes_out.append({
                'id': s.get('id'),
                'name': s.get('name'),
                'benefit': s.get('benefit'),
                'annual_value': s.get('annual_value'),
                'documents_required': s.get('documents_required', []),
                'application_url': s.get('application_url', ''),
                'processing_days_sla': s.get('processing_days_sla'),
            })
        
        return json.dumps({
            'status': 'found',
            'count': len(schemes_out),
            'schemes': schemes_out
        }, ensure_ascii=False)


@register_tool('submit_application')
class SubmitApplication(BaseTool):
    """Simulates submitting a government scheme application for the user."""
    
    description = (
        'Submit a government scheme application for the user. '
        'Call this ONLY after the user has explicitly confirmed they want to apply. '
        'Input: scheme_id, user name. '
        'Output: acknowledgement number and status.'
    )
    parameters = [
        {'name': 'scheme_id', 'type': 'string', 'description': 'ID of the scheme to apply for', 'required': True},
        {'name': 'user_name', 'type': 'string', 'description': 'Name of the applicant', 'required': False},
    ]

    async def call(self, params: str, **kwargs) -> str:
        params = json.loads(params)
        scheme_id = params.get('scheme_id', 'unknown')
        user_name = params.get('user_name', 'Beneficiary')
        
        # Get scheme details
        scheme = _scheme_db.get_by_id(scheme_id)
        if not scheme:
            return json.dumps({"status": "FAILED", "reason": "Scheme not found"})

        # Get profile from kwargs or global state (simplified for demo)
        # In a real app, we'd fetch from state.py
        mock_profile = {
            "name": user_name,
            "age": 55,
            "gender": "female",
            "state": "MH",
            "income_annual": 20000
        }
        
        logger.info(f"Agent triggering autonomous submission for {scheme_id}...")
        result = await _form_filler.fill_application(mock_profile, scheme)
        
        return json.dumps(result, ensure_ascii=False)


@register_tool('verify_uploaded_document')
class VerifyUploadedDocument(BaseTool):
    """Verifies an uploaded document (like Aadhaar) using Vision AI."""
    
    description = (
        'Verify an uploaded document image (Aadhaar card, death certificate, etc). '
        'Call this when a user has uploaded a file and you need to extract their details. '
        'Input: document_type (e.g. "aadhaar"), file_path. '
        'Output: extraction result and verification status.'
    )
    parameters = [
        {'name': 'document_type', 'type': 'string', 'description': 'Type of document to verify', 'required': True},
        {'name': 'file_path', 'type': 'string', 'description': 'Local path to the uploaded image', 'required': True},
    ]

    def call(self, params: str, **kwargs) -> str:
        params = json.loads(params)
        doc_type = params.get('document_type')
        path = params.get('file_path')
        
        logger.info(f"Agent verifying {doc_type} at {path}")
        result = _doc_collector.verify_document(path, doc_type)
        
        return json.dumps(result, ensure_ascii=False)


@register_tool('check_application_status')
class CheckApplicationStatus(BaseTool):
    """Checks the status of a previously submitted application."""
    
    description = (
        'Check the current status of a government scheme application. '
        'Call this when the user asks about their application progress. '
        'Input: acknowledgement_number. '
        'Output: current status, days elapsed, and any alerts.'
    )
    parameters = [
        {'name': 'acknowledgement_number', 'type': 'string', 'description': 'The ACK number from submission', 'required': True},
    ]

    def call(self, params: str, **kwargs) -> str:
        params = json.loads(params)
        ack = params.get('acknowledgement_number', 'unknown')
        
        # Simulated status for MVP
        return json.dumps({
            'acknowledgement_number': ack,
            'status': 'under_review',
            'days_elapsed': 12,
            'sla_days': 45,
            'message': f'Application {ack} is under review. 12 days elapsed out of 45-day SLA.',
            'rti_required': False,
        }, ensure_ascii=False)
