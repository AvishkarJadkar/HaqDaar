import logging
from core.state import UserProfile
from layers.layer1_eligibility.scheme_db import SchemeDB

logger = logging.getLogger(__name__)

class RuleMatcher:
    def __init__(self, scheme_db: SchemeDB):
        self.db = scheme_db

    def find_eligible_schemes(self, profile: UserProfile) -> list[dict]:
        """
        Stage 1 filter: Fast rule-based matching based on demographics.
        Filters out schemes the user is definitively NOT eligible for.
        """
        eligible = []
        all_schemes = self.db.get_all()
        
        for scheme in all_schemes:
            if self._is_eligible(profile, scheme.get("eligibility", {})):
                eligible.append(scheme)
                
        logger.info(f"Rule match found {len(eligible)} potential schemes for user {profile.user_id}")
        return eligible

    def _is_eligible(self, profile: UserProfile, rules: dict) -> bool:
        """Evaluates profile against a scheme's eligibility rules dict."""
        
        # State check
        req_state = rules.get("state")
        if req_state and req_state != "ALL":
             if profile.state and profile.state.upper() != req_state.upper():
                  return False
                  
        # Gender check
        req_gender = rules.get("gender")
        if req_gender and profile.gender:
            if req_gender.lower() != profile.gender.lower():
                return False
                
        # Marital status
        req_marital = rules.get("marital_status")
        if req_marital and profile.marital_status:
             if req_marital.lower() != profile.marital_status.lower():
                  return False
                  
        # Age constraints
        if profile.age is not None:
             if rules.get("age_min") and profile.age < rules.get("age_min"):
                  return False
             if rules.get("age_max") and profile.age > rules.get("age_max"):
                  return False
                  
        # Income constraints
        if profile.income_annual is not None:
             if rules.get("income_max") and profile.income_annual > rules.get("income_max"):
                  return False
                  
        return True

    def smart_rank_schemes(self, profile: UserProfile, eligible_schemes: list[dict], api_key: str) -> list[dict]:
        """
        Stage 2 filter: Ask Groq to rank and explain WHY they are eligible,
        translating the explanation into the user's preferred language.
        """
        if not api_key:
            logger.warning("No API key for Groq ranking. Returning unranked list.")
            return eligible_schemes
            
        if not eligible_schemes:
             return []
             
        from groq import Groq
        import json
        
        client = Groq(api_key=api_key)
        
        system_instruction = (
            "You are an expert on Indian Government Schemes. "
            "I will give you a User Profile and a list of Eligible Schemes they mathematically qualify for. "
            "Your task is to RANK them from most impactful/relevant to least, based on their life event and profile. "
            "For each scheme, provide a 1-sentence plain language explanation of WHY they should apply, "
            f"written in {profile.language or 'English'}. "
            "Return a JSON format strictly: { \"ranked_schemes\": [ {\"id\": \"scheme_id\", \"explanation\": \"text\", \"score\": 100} ] }"
        )
        
        schemes_json = json.dumps([{"id": s["id"], "name": s["name"], "benefit": s["benefit"]} for s in eligible_schemes])
        profile_json = profile.model_dump_json()
        
        prompt = f"User Profile:\n{profile_json}\n\nEligible Schemes:\n{schemes_json}\n\nRank them!"
        
        try:
             response = client.chat.completions.create(
                 model='llama-3.3-70b-versatile',
                 messages=[
                     {"role": "system", "content": system_instruction},
                     {"role": "user", "content": prompt}
                 ],
                 response_format={"type": "json_object"},
                 temperature=0.2,
             )
             
             ranking_data = json.loads(response.choices[0].message.content)
             ranked_list = ranking_data.get("ranked_schemes", [])
             
             # Merge explanations back into the original scheme dicts
             result = []
             for ranked_item in sorted(ranked_list, key=lambda x: x.get("score", 0), reverse=True):
                  matched = next((s for s in eligible_schemes if s["id"] == ranked_item["id"]), None)
                  if matched:
                       matched_copy = matched.copy()
                       matched_copy["ai_explanation"] = ranked_item.get("explanation", "")
                       matched_copy["relevance_score"] = ranked_item.get("score", 0)
                       result.append(matched_copy)
                       
             return result
             
        except Exception as e:
             logger.error(f"Groq ranking failed: {e}")
             return eligible_schemes
