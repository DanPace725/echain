from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, ForeignKey, DateTime, Text, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from database import Base

# --- Users & Auth ---

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="user") # user, journalist, admin
    created_at: Mapped[datetime] = mapped_column(default=func.now())

    incidents: Mapped[List["Incident"]] = relationship(back_populates="owner")
    actions: Mapped[List["AuditLog"]] = relationship(back_populates="actor")


# --- Incidents & Timeline ---

class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="draft") # draft, active, archived
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())

    owner: Mapped["User"] = relationship(back_populates="incidents")
    events: Mapped[List["Event"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    evidence: Mapped[List["Evidence"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    claims: Mapped[List["Claim"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    actions: Mapped[List["Action"]] = relationship(back_populates="incident", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    description: Mapped[str] = mapped_column(Text)
    location: Mapped[Optional[str]] = mapped_column(String)
    
    # Source information
    source_type: Mapped[str] = mapped_column(String)  # firsthand_witness, third_party_witness, official_record, news_report, social_media, photo_video, audio_recording, document, ai_analysis
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sources.id"))  # Optional link to named Source
    
    incident: Mapped["Incident"] = relationship(back_populates="events")
    source: Mapped[Optional["Source"]] = relationship()
    citations: Mapped[List["Citation"]] = relationship(back_populates="event", cascade="all, delete-orphan")


# --- Evidence & Verification ---

class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    
    file_path: Mapped[str] = mapped_column(String) # Path on disk
    file_hash: Mapped[str] = mapped_column(String, index=True) # SHA-256
    original_filename: Mapped[str] = mapped_column(String)
    mime_type: Mapped[str] = mapped_column(String)
    size_bytes: Mapped[int] = mapped_column(Integer)
    
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON) # EXIF, device info
    uploaded_at: Mapped[datetime] = mapped_column(default=func.now())

    incident: Mapped["Incident"] = relationship(back_populates="evidence")


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    statement: Mapped[str] = mapped_column(Text)
    confidence_score: Mapped[int] = mapped_column(Integer, default=0) # 0-10
    verification_status: Mapped[str] = mapped_column(String, default="unverified") # unverified, supported, contradicted

    incident: Mapped["Incident"] = relationship(back_populates="claims")


# --- Actions & Router ---

class Template(Base):
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True)
    description: Mapped[str] = mapped_column(String)
    agency_name: Mapped[str] = mapped_column(String)
    content_template: Mapped[str] = mapped_column(Text) # Jinja2 template string
    required_fields: Mapped[Optional[dict]] = mapped_column(JSON) # Schema of fields needed

class Action(Base):
    __tablename__ = "actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("templates.id"))
    
    title: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="pending") # pending, generated, mailed, completed
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    generated_content: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=func.now())

    incident: Mapped["Incident"] = relationship(back_populates="actions")
    template: Mapped["Template"] = relationship()


# --- Audit Log (Chain of Custody) ---

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String) # Evidence, Incident, etc.
    entity_id: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String) # CREATE, VIEW, EXPORT, MODIFY
    timestamp: Mapped[datetime] = mapped_column(default=func.now())
    
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    actor: Mapped["User"] = relationship(back_populates="actions")
    
    details_hash: Mapped[str] = mapped_column(String) # Hash of the state at this time? Or hash of the action details?
    details: Mapped[Optional[dict]] = mapped_column(JSON)


# --- Sources (People, Orgs, Publications) ---

class Source(Base):
    """
    Named sources that can be referenced by events.
    Enables tracking provenance: "John Smith (witness) reported..."
    """
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    
    name: Mapped[str] = mapped_column(String, index=True)
    source_type: Mapped[str] = mapped_column(String)  # person, organization, publication, official_body, social_media_account
    
    # Credibility tracking
    credibility_notes: Mapped[Optional[str]] = mapped_column(Text)
    credibility_score: Mapped[Optional[int]] = mapped_column(Integer)  # 0-10, optional manual override
    
    # Contact/reference info
    contact_info: Mapped[Optional[str]] = mapped_column(Text)  # For follow-up
    relationship_to_incident: Mapped[Optional[str]] = mapped_column(String)  # witness, victim, official, bystander
    
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    
    incident: Mapped["Incident"] = relationship()
    citations: Mapped[List["Citation"]] = relationship(back_populates="source", cascade="all, delete-orphan")


# --- Citations (Link Evidence <-> Events <-> Claims) ---

class Citation(Base):
    """
    Links evidence to events and/or claims.
    Tracks whether evidence supports or contradicts a claim.
    """
    __tablename__ = "citations"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # What this citation references (at least one required)
    evidence_id: Mapped[int] = mapped_column(ForeignKey("evidence.id"))
    event_id: Mapped[Optional[int]] = mapped_column(ForeignKey("events.id"))
    claim_id: Mapped[Optional[int]] = mapped_column(ForeignKey("claims.id"))
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sources.id"))
    
    # Citation metadata
    citation_type: Mapped[str] = mapped_column(String)  # supports, contradicts, context, reference
    
    # Location within evidence
    excerpt: Mapped[Optional[str]] = mapped_column(Text)  # Quoted text or description
    page_reference: Mapped[Optional[str]] = mapped_column(String)  # Page number, section
    timestamp_start: Mapped[Optional[str]] = mapped_column(String)  # For video/audio: "00:01:23"
    timestamp_end: Mapped[Optional[str]] = mapped_column(String)  # For video/audio: "00:02:45"
    
    notes: Mapped[Optional[str]] = mapped_column(Text)  # Explanation of relevance
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    
    # Relationships
    evidence: Mapped["Evidence"] = relationship()
    event: Mapped[Optional["Event"]] = relationship(back_populates="citations")
    claim: Mapped[Optional["Claim"]] = relationship()
    source: Mapped[Optional["Source"]] = relationship(back_populates="citations")

