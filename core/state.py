import uuid
from pydantic import BaseModel, Field

class ConversationSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    language: str | None = None
    current_state: str = "GREETING" # GREETING, PROFILING, MATCHING, CONFIRMING, APPLYING, MONITORING
    turns: list[dict] = []

class UserProfile(BaseModel):
    user_id: str
    name: str | None = None
    age: int | None = None
    gender: str | None = None
    marital_status: str | None = None
    income_annual: int | None = None
    state: str | None = None
    district: str | None = None
    caste_category: str | None = None # General, OBC, SC, ST
    has_aadhaar: bool = False
    has_ration_card: bool = False
    
    # Life Event
    recent_life_event: str | None = None # e.g., "husband_died", "pregnancy", "crop_loss"
