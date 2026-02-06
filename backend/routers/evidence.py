from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
import traceback

from database import get_db
from models import Evidence, Incident
import schemas
from audit import create_audit_log
from vault import save_evidence_file

router = APIRouter(prefix="/evidence", tags=["evidence"])

def get_current_user_id():
    return 1 # MVP

@router.post("/upload/{incident_id}", response_model=schemas.EvidenceRead)
async def upload_evidence(
    incident_id: int, 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    user_id = get_current_user_id()
    
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail="Incident not found")
        
        # Save to Vault (Disk + Hash)
        file_info = await save_evidence_file(file)
        
        # Save to DB
        db_evidence = Evidence(
            incident_id=incident_id,
            file_path=file_info["file_path"],
            file_hash=file_info["file_hash"],
            original_filename=file_info["original_filename"],
            mime_type=file_info["mime_type"],
            size_bytes=file_info["size_bytes"],
            metadata_json=file_info.get("metadata_json") or "{}"
        )
        db.add(db_evidence)
        db.commit()
        db.refresh(db_evidence)
        
        create_audit_log(db, user_id, "UPLOAD_EVIDENCE", "Evidence", str(db_evidence.id), 
                         {"filename": file_info["original_filename"], "hash": file_info["file_hash"]})
        
        return db_evidence
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error uploading evidence: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to upload evidence: {str(e)}")

