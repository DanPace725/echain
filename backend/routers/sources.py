"""
API endpoints for managing Sources and Citations.
Sources = Named people, organizations, publications
Citations = Links between Evidence <-> Events <-> Claims
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Source, Citation, Evidence, Event, Claim, Incident
import schemas
from audit import create_audit_log

router = APIRouter()

# Hardcoded user for MVP (replace with auth later)
def get_current_user_id():
    return 1


# --- Sources ---

@router.post("/incidents/{incident_id}/sources", response_model=schemas.SourceRead)
def create_source(
    incident_id: int,
    source: schemas.SourceCreate,
    db: Session = Depends(get_db)
):
    """Create a new named source for an incident."""
    user_id = get_current_user_id()
    
    # Verify incident exists
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    db_source = Source(**source.model_dump(), incident_id=incident_id)
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    
    create_audit_log(db, user_id, "CREATE_SOURCE", "Source", str(db_source.id), source.model_dump())
    
    return db_source


@router.get("/incidents/{incident_id}/sources", response_model=list[schemas.SourceRead])
def list_sources(incident_id: int, db: Session = Depends(get_db)):
    """List all sources for an incident."""
    return db.query(Source).filter(Source.incident_id == incident_id).all()


@router.get("/sources/{source_id}", response_model=schemas.SourceRead)
def get_source(source_id: int, db: Session = Depends(get_db)):
    """Get a specific source by ID."""
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.delete("/sources/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db)):
    """Delete a source (with audit trail)."""
    user_id = get_current_user_id()
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    create_audit_log(db, user_id, "DELETE_SOURCE", "Source", str(source_id), {"name": source.name})
    db.delete(source)
    db.commit()
    
    return {"status": "deleted", "id": source_id}


# --- Citations ---

@router.post("/citations", response_model=schemas.CitationRead)
def create_citation(
    citation: schemas.CitationCreate,
    db: Session = Depends(get_db)
):
    """Create a citation linking evidence to an event, claim, or source."""
    user_id = get_current_user_id()
    
    # Verify evidence exists
    evidence = db.query(Evidence).filter(Evidence.id == citation.evidence_id).first()
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")
    
    # Verify optional linked entities exist
    if citation.event_id:
        event = db.query(Event).filter(Event.id == citation.event_id).first()
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
    
    if citation.claim_id:
        claim = db.query(Claim).filter(Claim.id == citation.claim_id).first()
        if not claim:
            raise HTTPException(status_code=404, detail="Claim not found")
    
    if citation.source_id:
        source = db.query(Source).filter(Source.id == citation.source_id).first()
        if not source:
            raise HTTPException(status_code=404, detail="Source not found")
    
    # Must link to at least one entity (besides evidence)
    if not any([citation.event_id, citation.claim_id, citation.source_id]):
        raise HTTPException(
            status_code=400, 
            detail="Citation must link to at least one of: event, claim, or source"
        )
    
    db_citation = Citation(**citation.model_dump())
    db.add(db_citation)
    db.commit()
    db.refresh(db_citation)
    
    create_audit_log(db, user_id, "CREATE_CITATION", "Citation", str(db_citation.id), citation.model_dump())
    
    return db_citation


@router.get("/evidence/{evidence_id}/citations", response_model=list[schemas.CitationRead])
def get_citations_for_evidence(evidence_id: int, db: Session = Depends(get_db)):
    """Get all citations for a piece of evidence."""
    return db.query(Citation).filter(Citation.evidence_id == evidence_id).all()


@router.get("/events/{event_id}/citations", response_model=list[schemas.CitationRead])
def get_citations_for_event(event_id: int, db: Session = Depends(get_db)):
    """Get all citations for an event."""
    return db.query(Citation).filter(Citation.event_id == event_id).all()


@router.get("/claims/{claim_id}/citations", response_model=list[schemas.CitationRead])
def get_citations_for_claim(claim_id: int, db: Session = Depends(get_db)):
    """Get all citations for a claim."""
    return db.query(Citation).filter(Citation.claim_id == claim_id).all()


@router.delete("/citations/{citation_id}")
def delete_citation(citation_id: int, db: Session = Depends(get_db)):
    """Delete a citation (with audit trail)."""
    user_id = get_current_user_id()
    citation = db.query(Citation).filter(Citation.id == citation_id).first()
    if not citation:
        raise HTTPException(status_code=404, detail="Citation not found")
    
    create_audit_log(db, user_id, "DELETE_CITATION", "Citation", str(citation_id), {})
    db.delete(citation)
    db.commit()
    
    return {"status": "deleted", "id": citation_id}
