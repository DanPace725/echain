from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from enum import Enum
import json
from pydantic import field_validator


# --- Enums ---

class SourceTypeEnum(str, Enum):
    """Types of sources for events"""
    FIRSTHAND_WITNESS = "firsthand_witness"
    THIRD_PARTY_WITNESS = "third_party_witness"
    OFFICIAL_RECORD = "official_record"
    NEWS_REPORT = "news_report"
    SOCIAL_MEDIA = "social_media"
    PHOTO_VIDEO = "photo_video"
    AUDIO_RECORDING = "audio_recording"
    DOCUMENT = "document"
    AI_ANALYSIS = "ai_analysis"


class SourceEntityTypeEnum(str, Enum):
    """Types of source entities (people, orgs)"""
    PERSON = "person"
    ORGANIZATION = "organization"
    PUBLICATION = "publication"
    OFFICIAL_BODY = "official_body"
    SOCIAL_MEDIA_ACCOUNT = "social_media_account"


class CitationTypeEnum(str, Enum):
    """How evidence relates to an event or claim"""
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CONTEXT = "context"
    REFERENCE = "reference"


# --- Shared ---

class AuditLogSchema(BaseModel):
    id: int
    action: str
    entity_type: str
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

# --- User ---

class UserBase(BaseModel):
    email: str

class UserCreate(UserBase):
    password: str

class UserRead(UserBase):
    id: int
    role: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# --- Source (People, Orgs, Publications) ---

class SourceBase(BaseModel):
    name: str
    source_type: SourceEntityTypeEnum
    credibility_notes: Optional[str] = None
    credibility_score: Optional[int] = None
    contact_info: Optional[str] = None
    relationship_to_incident: Optional[str] = None

class SourceCreate(SourceBase):
    pass

class SourceRead(SourceBase):
    id: int
    incident_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# --- Event ---

class EventBase(BaseModel):
    timestamp: datetime
    description: str
    location: Optional[str] = None
    source_type: SourceTypeEnum

class EventCreate(EventBase):
    source_id: Optional[int] = None  # Optional link to named Source

class EventRead(EventBase):
    id: int
    incident_id: int
    source_id: Optional[int] = None
    citations: List["CitationRead"] = []
    model_config = ConfigDict(from_attributes=True)


# --- Evidence ---

class EvidenceRead(BaseModel):
    id: int
    file_hash: str
    original_filename: str
    mime_type: str
    file_path: str # Exposed for dev/mvp, typically presigned url
    uploaded_at: datetime
    metadata_json: Optional[Union[Dict, str]] = None
    model_config = ConfigDict(from_attributes=True)

    @field_validator('metadata_json', mode='before')
    @classmethod
    def parse_metadata(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return {}
        return v


# --- Claim ---

class ClaimBase(BaseModel):
    statement: str
    confidence_score: int = 0
    verification_status: str

class ClaimCreate(ClaimBase):
    pass

class ClaimRead(ClaimBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ClaimUpdate(BaseModel):
    statement: Optional[str] = None
    confidence_score: Optional[int] = None
    verification_status: Optional[str] = None


# --- Citation (Link Evidence <-> Events <-> Claims) ---

class CitationBase(BaseModel):
    citation_type: CitationTypeEnum
    excerpt: Optional[str] = None
    page_reference: Optional[str] = None
    timestamp_start: Optional[str] = None  # For video/audio: "00:01:23"
    timestamp_end: Optional[str] = None
    notes: Optional[str] = None

class CitationCreate(CitationBase):
    evidence_id: int
    event_id: Optional[int] = None
    claim_id: Optional[int] = None
    source_id: Optional[int] = None

class CitationRead(CitationBase):
    id: int
    evidence_id: int
    event_id: Optional[int] = None
    claim_id: Optional[int] = None
    source_id: Optional[int] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# --- Actions ---

class ActionBase(BaseModel):
    title: str
    status: str = "pending"
    due_date: Optional[datetime] = None

class ActionCreate(ActionBase):
    template_id: Optional[int] = None

class ActionRead(ActionBase):
    id: int
    incident_id: int
    generated_content: Optional[str]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TemplateBase(BaseModel):
    name: str
    description: str
    agency_name: str
    required_fields: Optional[Dict] = None

class TemplateRead(TemplateBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

    @field_validator('required_fields', mode='before')
    @classmethod
    def parse_required_fields(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return {}
        return v


# --- Incident ---

class IncidentBase(BaseModel):
    title: str
    description: Optional[str] = None

class IncidentCreate(IncidentBase):
    pass

class IncidentRead(IncidentBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    events: List[EventRead] = []
    evidence: List[EvidenceRead] = []
    claims: List[ClaimRead] = []
    actions: List[ActionRead] = []
    model_config = ConfigDict(from_attributes=True)

