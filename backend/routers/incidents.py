from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import Incident, Event, User, Claim
import schemas
from audit import create_audit_log

router = APIRouter(prefix="/incidents", tags=["incidents"])

# Placeholder for real auth
def get_current_user_id():
    return 1 # MVP: hardcoded user 1

@router.post("/", response_model=schemas.IncidentRead)
def create_incident(incident: schemas.IncidentCreate, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    
    db_incident = Incident(**incident.model_dump(), user_id=user_id)
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    
    create_audit_log(db, user_id, "CREATE", "Incident", str(db_incident.id), incident.model_dump())
    
    return db_incident

@router.get("/", response_model=List[schemas.IncidentRead])
def read_incidents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    # Filter by user in real app
    incidents = db.query(Incident).filter(Incident.user_id == user_id).offset(skip).limit(limit).all()
    return incidents

@router.get("/{incident_id}", response_model=schemas.IncidentRead)
def read_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident

@router.post("/{incident_id}/events", response_model=schemas.EventRead)
def add_event(incident_id: int, event: schemas.EventCreate, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
        
    db_event = Event(**event.model_dump(), incident_id=incident_id)
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    
    create_audit_log(db, user_id, "ADD_EVENT", "Incident", str(incident_id), event.model_dump())
    
    return db_event


# --- Claims ---

@router.post("/{incident_id}/claims", response_model=schemas.ClaimRead)
def add_claim(incident_id: int, claim: schemas.ClaimCreate, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
        
    db_claim = Claim(**claim.model_dump(), incident_id=incident_id)
    db.add(db_claim)
    db.commit()
    db.refresh(db_claim)
    
    create_audit_log(db, user_id, "ADD_CLAIM", "Incident", str(incident_id), claim.model_dump())
    
    return db_claim


@router.patch("/claims/{claim_id}", response_model=schemas.ClaimRead)
def update_claim(claim_id: int, claim_update: schemas.ClaimUpdate, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    db_claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    update_data = claim_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_claim, key, value)
    
    db.commit()
    db.refresh(db_claim)
    
    create_audit_log(db, user_id, "UPDATE_CLAIM", "Claim", str(claim_id), update_data)
    
    return db_claim

