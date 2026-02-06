from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from io import BytesIO
import zipfile
import json
from pathlib import Path
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

from database import get_db
from models import Incident
from audit import create_audit_log

from config import settings

router = APIRouter(prefix="/export", tags=["export"])

def get_current_user_id():
    return 1 # MVP

@router.get("/case/{incident_id}")
def export_case_pdf(incident_id: int, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    story.append(Paragraph(f"Case File: {incident.title}", styles["Heading1"]))
    story.append(Spacer(1, 12))
    
    # Metadata
    meta_style = styles["Normal"]
    story.append(Paragraph(f"<b>Generated:</b> {incident.updated_at.strftime('%Y-%m-%d %H:%M')}", meta_style))
    story.append(Paragraph(f"<b>Status:</b> {incident.status.upper()}", meta_style))
    story.append(Spacer(1, 24))

    # Description
    story.append(Paragraph("Description", styles["Heading2"]))
    story.append(Spacer(1, 6))
    
    desc_text = incident.description or "No description provided."
    story.append(Paragraph(desc_text, styles["Normal"]))
    story.append(Spacer(1, 24))

    # Timeline
    story.append(Paragraph("Timeline", styles["Heading2"]))
    story.append(Spacer(1, 12))
    
    if incident.events:
        table_data = []
        # Header
        table_data.append([
            Paragraph("<b>Timestamp</b>", styles["Normal"]), 
            Paragraph("<b>Description</b>", styles["Normal"])
        ])
        
        for event in incident.events:
            timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M")
            # Use Paragraph for description to ensure wrapping
            desc_para = Paragraph(event.description, styles["Normal"])
            table_data.append([timestamp, desc_para])
            
        # Table Style
        timeline_table = Table(table_data, colWidths=[1.5*inch, 4.5*inch])
        timeline_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
            ('BACKGROUND', (0,0), (-1,0), colors.whitesmoke),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(timeline_table)
    else:
        story.append(Paragraph("No events recorded.", styles["Normal"]))
        
    story.append(Spacer(1, 24))

    # Evidence Log
    story.append(Paragraph("Evidence Log", styles["Heading2"]))
    story.append(Spacer(1, 12))
    
    if incident.evidence:
        ev_data = []
        ev_data.append([
            Paragraph("<b>File</b>", styles["Normal"]), 
            Paragraph("<b>Hash (SHA-256)</b>", styles["Normal"])
        ])
        
        for evidence in incident.evidence:
             # Wrap hash if it's too long (it is)
            hash_para = Paragraph(evidence.file_hash, ParagraphStyle('Small', parent=styles['Normal'], fontSize=8))
            file_para = Paragraph(evidence.original_filename, styles["Normal"])
            ev_data.append([file_para, hash_para])
            
        ev_table = Table(ev_data, colWidths=[2.5*inch, 3.5*inch])
        ev_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
            ('BACKGROUND', (0,0), (-1,0), colors.whitesmoke),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(ev_table)
    else:
        story.append(Paragraph("No evidence uploaded.", styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    
    create_audit_log(db, user_id, "EXPORT_CASE", "Incident", str(incident_id), {"format": "pdf"})

    return StreamingResponse(
        buffer, 
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=case_{incident_id}.pdf"}
    )


@router.get("/packet/{incident_id}")
def export_complaint_packet(incident_id: int, db: Session = Depends(get_db)):
    """
    Export a complete complaint packet as ZIP containing:
    - PDF case summary
    - All evidence files
    - Manifest with file hashes
    """
    user_id = get_current_user_id()
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    zip_buffer = BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        # 1. Generate PDF and add to ZIP
        pdf_buffer = BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        story.append(Paragraph(f"Complaint Packet: {incident.title}", styles["Heading1"]))
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Normal"]))
        story.append(Paragraph(f"<b>Case ID:</b> {incident.id}", styles["Normal"]))
        story.append(Spacer(1, 24))
        
        # Description
        story.append(Paragraph("Incident Summary", styles["Heading2"]))
        story.append(Paragraph(incident.description or "No description provided.", styles["Normal"]))
        story.append(Spacer(1, 18))
        
        # Claims
        story.append(Paragraph("Claims", styles["Heading2"]))
        if incident.claims:
            for claim in incident.claims:
                status_label = claim.verification_status.upper()
                story.append(Paragraph(
                    f"• [{status_label}] {claim.statement} (Confidence: {claim.confidence_score}/10)",
                    styles["Normal"]
                ))
        else:
            story.append(Paragraph("No claims documented.", styles["Normal"]))
        story.append(Spacer(1, 18))
        
        # Timeline
        story.append(Paragraph("Timeline of Events", styles["Heading2"]))
        if incident.events:
            for event in sorted(incident.events, key=lambda e: e.timestamp):
                ts = event.timestamp.strftime("%Y-%m-%d %H:%M")
                story.append(Paragraph(f"• [{ts}] {event.description}", styles["Normal"]))
        else:
            story.append(Paragraph("No events recorded.", styles["Normal"]))
        story.append(Spacer(1, 18))
        
        # Evidence inventory
        story.append(Paragraph("Evidence Inventory", styles["Heading2"]))
        if incident.evidence:
            for ev in incident.evidence:
                story.append(Paragraph(
                    f"• {ev.original_filename} (SHA-256: {ev.file_hash[:16]}...)",
                    styles["Normal"]
                ))
        else:
            story.append(Paragraph("No evidence files.", styles["Normal"]))
        
        doc.build(story)
        pdf_buffer.seek(0)
        zf.writestr("case_summary.pdf", pdf_buffer.read())
        
        # 2. Add evidence files
        manifest = {
            "case_id": incident.id,
            "case_title": incident.title,
            "generated_at": datetime.now().isoformat(),
            "files": []
        }
        
        for evidence in incident.evidence:
            # Try to resolve path
            file_path = Path(evidence.file_path)
            if not file_path.exists():
                # Fallback: maybe it moved or path is relative/absolute mismatch
                # Try finding it in UPLOAD_DIR by hash/name? 
                # vault.py saves as hash+ext. original path might have dirname.
                file_path = settings.UPLOAD_DIR / Path(evidence.file_path).name
            
            if file_path.exists():
                # Add to ZIP with original filename
                safe_name = f"evidence/{evidence.original_filename}"
                zf.write(file_path, safe_name)
                
                manifest["files"].append({
                    "filename": evidence.original_filename,
                    "sha256": evidence.file_hash,
                    "size_bytes": evidence.size_bytes,
                    "mime_type": evidence.mime_type,
                    "uploaded_at": evidence.uploaded_at.isoformat() if evidence.uploaded_at else None,
                    "metadata": json.loads(evidence.metadata_json) if isinstance(evidence.metadata_json, str) else evidence.metadata_json
                })
        
        # 3. Add manifest
        zf.writestr("manifest.json", json.dumps(manifest, indent=2))
    
    zip_buffer.seek(0)
    
    create_audit_log(db, user_id, "EXPORT_PACKET", "Incident", str(incident_id), {"format": "zip"})
    
    safe_title = "".join(c if c.isalnum() or c in "-_ " else "" for c in incident.title)[:30]
    filename = f"complaint_packet_{safe_title}_{incident.id}.zip"
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

