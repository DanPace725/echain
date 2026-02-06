from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from io import BytesIO

# ReportLab imports for proper text wrapping
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT

from database import get_db
from models import Incident, Action, Template
import schemas
from audit import create_audit_log

router = APIRouter(prefix="/actions", tags=["actions"])

def get_current_user_id():
    return 1 # MVP

@router.post("/generate/{incident_id}", response_model=List[schemas.ActionRead])
def generate_actions(incident_id: int, db: Session = Depends(get_db)):
    user_id = get_current_user_id()
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    # MVP Logic: For every incident, verify if a "FOIA Request" action exists. 
    # If not, create one based on a default template.
    
    # Check if template exists, elso create default
    template = db.query(Template).filter(Template.name == "Generic FOIA").first()
    if not template:
        # Default template with placeholders
        template = Template(
            name="Generic FOIA",
            description="Standard request for public records",
            agency_name="Police Department",
            content_template="""Date: {date}

To: FOIA Officer
{agency_name}

Re: Freedom of Information Act Request

Dear FOIA Officer,

This is a request under the Freedom of Information Act.

I hereby request the following records regarding an incident that occurred on {incident_date}:

Incident Title: {incident_title}

Requested Records:
{evidence_list}

I also request any body-worn camera footage, dispatch logs, and incident reports related to this event.

I am willing to pay fees for this request up to a maximum of $25. If you estimate that the fees will exceed this limit, please inform me first.

Thank you for your consideration of this request.

Sincerely,

[Your Signature]
{user_email}""",
            required_fields={}
        )
        db.add(template)
        db.commit()
        db.refresh(template)

    # Check if action already exists
    existing_action = db.query(Action).filter(
        Action.incident_id == incident_id, 
        Action.template_id == template.id
    ).first()

    actions = []
    
    if not existing_action:
        # Generate content
        evidence_list = "\n".join([f"- {e.original_filename}" for e in incident.evidence])
        content = template.content_template.format(
            date=datetime.now().strftime("%B %d, %Y"),
            agency_name=template.agency_name,
            incident_title=incident.title,
            incident_date=incident.created_at.strftime("%Y-%m-%d"),
            evidence_list=evidence_list or "No specific files uploaded yet.",
            user_email=incident.owner.email
        )
        
        new_action = Action(
            incident_id=incident_id,
            template_id=template.id,
            title=f"File FOIA Request: {incident.title}",
            status="generated",
            due_date=datetime.now() + timedelta(days=5), # 5 days to file
            generated_content=content
        )
        db.add(new_action)
        db.commit()
        db.refresh(new_action)
        actions.append(new_action)
        
        create_audit_log(db, user_id, "GENERATE_ACTION", "Action", str(new_action.id), {"template": template.name})
    else:
        actions.append(existing_action)

    return actions

@router.get("/", response_model=List[schemas.ActionRead])
def get_actions(incident_id: int, db: Session = Depends(get_db)):
    actions = db.query(Action).filter(Action.incident_id == incident_id).all()
    return actions

@router.get("/{action_id}/pdf")
def generate_action_pdf(action_id: int, db: Session = Depends(get_db)):
    """
    Generate a PDF for a specific action item.
    Uses ReportLab Platypus for automatic text wrapping.
    """
    user_id = get_current_user_id()
    action = db.query(Action).filter(Action.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = styles["Heading1"]
    title_style.alignment = TA_LEFT
    story.append(Paragraph(action.title, title_style))
    story.append(Spacer(1, 12))

    # Meta info
    normal_style = styles["Normal"]
    story.append(Paragraph(f"<b>Status:</b> {action.status.upper()}", normal_style))
    story.append(Paragraph(f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d')}", normal_style))
    story.append(Spacer(1, 24))

    # Content
    # We split by newlines to preserve basic paragraph structure from the text block
    content = action.generated_content or "No content generated."
    
    # Create a style for the body text
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=11,
        leading=14,
        spaceAfter=10
    )

    for line in content.split('\n'):
        if line.strip():
            # Paragraph handles wrapping automatically
            # We replace newlines with <br/> if we wanted to force them, but splitting by \n helps cleaner mapping
            p = Paragraph(line, body_style)
            story.append(p)
        else:
            story.append(Spacer(1, 10))

    doc.build(story)
    buffer.seek(0)
    
    create_audit_log(db, user_id, "EXPORT_ACTION_PDF", "Action", str(action_id), {})

    return StreamingResponse(
        buffer, 
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=action_{action_id}.pdf"}
    )
