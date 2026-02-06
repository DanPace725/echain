"""
Seed script to populate the database with realistic mock data.
Run with: python seed_data.py
"""

from datetime import datetime, timedelta
from database import SessionLocal, engine, Base
from models import User, Incident, Event, Evidence, Claim, Action, Template
import hashlib
import os

# Create all tables
Base.metadata.create_all(bind=engine)

db = SessionLocal()

print("🌱 Seeding echain database with example data...")

# --- Create Demo User ---
existing_user = db.query(User).filter(User.email == "maria.garcia@example.com").first()
if not existing_user:
    user = User(
        email="maria.garcia@example.com",
        hashed_password="demo_hash_not_for_production",
        role="user"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"✅ Created user: {user.email} (ID: {user.id})")
else:
    user = existing_user
    print(f"ℹ️ User already exists: {user.email}")

# --- Create Demo Incident ---
incident_title = "Downtown Traffic Stop - February 2026"
existing_incident = db.query(Incident).filter(Incident.title == incident_title).first()

if not existing_incident:
    incident = Incident(
        user_id=user.id,
        title=incident_title,
        description="""On February 3rd, 2026 at approximately 11:15 AM, I was stopped by what appeared to be federal agents near the intersection of Main St and 5th Ave. The agents did not identify themselves or their agency clearly. They questioned me about my immigration status and searched my vehicle without my consent. The incident lasted approximately 45 minutes. Several witnesses were present.""",
        status="active"
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    print(f"✅ Created incident: {incident.title} (ID: {incident.id})")

    # --- Add Timeline Events ---
    events = [
        {
            "timestamp": datetime(2026, 2, 3, 11, 15),
            "description": "Two unmarked black SUVs pulled up and blocked my vehicle at the intersection of Main St and 5th Ave.",
            "location": "Main St & 5th Ave, Downtown",
            "source_type": "firsthand_witness"
        },
        {
            "timestamp": datetime(2026, 2, 3, 11, 18),
            "description": "Four individuals in plain clothes approached my vehicle. They wore tactical vests but I could not see agency identification.",
            "location": "Main St & 5th Ave, Downtown",
            "source_type": "firsthand_witness"
        },
        {
            "timestamp": datetime(2026, 2, 3, 11, 20),
            "description": "Agent asked for my 'papers' and demanded I exit the vehicle. I asked if I was being detained and they said 'yes'.",
            "location": "Main St & 5th Ave, Downtown",
            "source_type": "firsthand_witness"
        },
        {
            "timestamp": datetime(2026, 2, 3, 11, 25),
            "description": "Witness at nearby coffee shop began recording on their phone. Agent told them to stop recording.",
            "location": "Corner Coffee Shop, 501 Main St",
            "source_type": "third_party_witness"
        },
        {
            "timestamp": datetime(2026, 2, 3, 11, 42),
            "description": "Agents searched my vehicle trunk and back seat without asking permission.",
            "location": "Main St & 5th Ave, Downtown",
            "source_type": "firsthand_witness"
        },
        {
            "timestamp": datetime(2026, 2, 3, 12, 0),
            "description": "Agents returned my ID, said 'you're free to go' and left without providing any documentation or badge numbers.",
            "location": "Main St & 5th Ave, Downtown",
            "source_type": "firsthand_witness"
        }
    ]

    for evt in events:
        event = Event(incident_id=incident.id, **evt)
        db.add(event)
    db.commit()
    print(f"✅ Added {len(events)} timeline events")

    # --- Add Claims ---
    claims = [
        {
            "statement": "Federal agents conducted the traffic stop",
            "confidence_score": 3,
            "verification_status": "unverified"
        },
        {
            "statement": "Vehicle search was conducted without consent",
            "confidence_score": 9,
            "verification_status": "supported"
        },
        {
            "statement": "Agents failed to identify themselves or their agency",
            "confidence_score": 8,
            "verification_status": "supported"
        },
        {
            "statement": "Detention lasted approximately 45 minutes",
            "confidence_score": 7,
            "verification_status": "supported"
        },
        {
            "statement": "Witness video recording exists",
            "confidence_score": 5,
            "verification_status": "unverified"
        }
    ]

    for clm in claims:
        claim = Claim(incident_id=incident.id, **clm)
        db.add(claim)
    db.commit()
    print(f"✅ Added {len(claims)} claims")

    # --- Create Templates ---
    templates_data = [
        {
            "name": "Local Police FOIA",
            "description": "Request records from local police department",
            "agency_name": "City Police Department",
            "content_template": """Dear Records Custodian,

Pursuant to [State] Public Records Act, I request the following records:

RE: Incident on {incident_date} at {location}

1. All CAD/dispatch records for the date and location specified
2. Any body-worn camera footage from officers in the area
3. Vehicle GPS/AVL data for units responding
4. Radio communications/dispatch audio
5. Use of force reports, if any
6. Any inter-agency communications

Time window: {start_time} to {end_time}

Please provide records within the statutory timeframe. If any fees apply, please notify me before processing.

Sincerely,
{requester_name}""",
            "required_fields": {"incident_date": "date", "location": "string", "start_time": "time", "end_time": "time"}
        },
        {
            "name": "DHS FOIA Request",
            "description": "Freedom of Information Act request to Department of Homeland Security",
            "agency_name": "Department of Homeland Security",
            "content_template": """U.S. Department of Homeland Security
FOIA/Privacy Act Office

RE: FOIA Request - {incident_title}

Dear FOIA Officer,

Pursuant to the Freedom of Information Act, 5 U.S.C. § 552, I request access to and copies of:

1. All records relating to operations, enforcement actions, or surveillance activities conducted on {incident_date} in the vicinity of {location}

2. Any body-worn camera, dashboard camera, or surveillance footage from DHS personnel or contractors

3. Communications (including emails, text messages, radio logs) between agents regarding this incident

4. Any reports, memoranda, or after-action documents

5. Records identifying the agency/agencies involved in this enforcement action

I am willing to pay fees up to $100. Please contact me if costs exceed this amount.

I request expedited processing as this involves matters of public interest regarding law enforcement transparency.

{requester_name}
{requester_address}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_title": "string"}
        },
        {
            "name": "DHS OIG Complaint",
            "description": "Complaint to DHS Office of Inspector General for misconduct",
            "agency_name": "DHS Office of Inspector General",
            "content_template": """DHS Office of Inspector General
Hotline

RE: Complaint Regarding DHS Personnel Misconduct - {incident_date}

Dear OIG Hotline,

I am filing this complaint regarding potential misconduct by DHS personnel that occurred on {incident_date} at {location}.

INCIDENT SUMMARY:
{incident_description}

SPECIFIC ALLEGATIONS:
- Failure to identify agency affiliation on request
- Possible unlawful detention without reasonable suspicion
- Possible violation of Fourth Amendment protections
- Failure to provide documentation of encounter

WITNESSES:
{witness_info}

EVIDENCE AVAILABLE:
{evidence_list}

I request that the OIG investigate this matter and take appropriate action.

{requester_name}
{requester_contact}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_description": "text"}
        },
        {
            "name": "CRCL Complaint",
            "description": "Complaint to DHS Office for Civil Rights and Civil Liberties",
            "agency_name": "DHS Office for Civil Rights and Civil Liberties",
            "content_template": """DHS Office for Civil Rights and Civil Liberties
245 Murray Lane, SW
Mail Stop 0800
Washington, DC 20528

RE: Civil Rights Complaint - Incident on {incident_date}

Dear CRCL Officer,

I am filing a complaint alleging civil rights violations by DHS personnel during an encounter on {incident_date} at {location}.

NATURE OF COMPLAINT:
{incident_description}

CIVIL RIGHTS CONCERNS:
1. Potential profiling based on race, ethnicity, or national origin
2. Unlawful questioning regarding immigration status
3. Failure to respect constitutional protections
4. Intimidation tactics and coercive behavior

RELIEF REQUESTED:
- Investigation of the incident
- Policy review regarding agent conduct
- Training recommendations for involved personnel
- Written response regarding findings

{requester_name}
{requester_contact}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_description": "text"}
        },
        {
            "name": "DOJ Civil Rights Complaint",
            "description": "Complaint to DOJ Civil Rights Division",
            "agency_name": "DOJ Civil Rights Division",
            "content_template": """U.S. Department of Justice
Civil Rights Division
950 Pennsylvania Avenue, NW
Washington, DC 20530

RE: Civil Rights Violation Report - {incident_date}

To Whom It May Concern:

I am reporting a potential civil rights violation that occurred on {incident_date} at {location}.

INCIDENT DESCRIPTION:
{incident_description}

FEDERAL LAW ENFORCEMENT INVOLVED:
- Agencies believed to be involved: {agencies}
- Agents did not properly identify themselves or their authority

CONSTITUTIONAL CONCERNS:
This incident raises concerns under:
- Fourth Amendment (unreasonable search/seizure)
- Fifth Amendment (due process)
- Fourteenth Amendment (equal protection)

EVIDENCE PRESERVED:
{evidence_list}

I request that the Civil Rights Division review this matter for potential pattern or practice violations.

{requester_name}
{requester_contact}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_description": "text", "agencies": "string"}
        },
        {
            "name": "State Attorney General Complaint",
            "description": "Complaint to State Attorney General's Office",
            "agency_name": "State Attorney General",
            "content_template": """Office of the Attorney General
[State]

RE: Complaint Regarding Law Enforcement Conduct - {incident_date}

Dear Attorney General:

I am filing a formal complaint regarding an incident involving law enforcement that occurred on {incident_date} at {location} within your jurisdiction.

INCIDENT SUMMARY:
{incident_description}

STATE LAW CONCERNS:
- Potential violations of state civil rights statutes
- Possible impersonation of law enforcement (if applicable)
- Property damage or unlawful search
- Failure to comply with state law enforcement standards

ACTIONS REQUESTED:
1. Investigation of the incident
2. Coordination with federal authorities if federal agents were involved
3. Review of any inter-agency agreements that may apply
4. Notification of findings

ATTACHED DOCUMENTATION:
{evidence_list}

{requester_name}
{requester_address}
{requester_contact}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_description": "text"}
        },
        {
            "name": "Civil Attorney Referral Packet",
            "description": "Information packet for civil rights attorney consultation",
            "agency_name": "Civil Rights Attorney",
            "content_template": """CIVIL RIGHTS CASE INTAKE SUMMARY

Prepared: {current_date}
Case Reference: {incident_title}

INCIDENT OVERVIEW:
Date: {incident_date}
Location: {location}
Duration: Approximately {duration}

NARRATIVE:
{incident_description}

KEY CLAIMS:
{claims_summary}

EVIDENCE INVENTORY:
{evidence_list}

TIMELINE OF EVENTS:
{events_timeline}

WITNESSES:
{witness_info}

RECORDS REQUESTS FILED:
{foia_status}

POTENTIAL CAUSES OF ACTION:
- 42 U.S.C. § 1983 (Civil Rights Violation)
- Fourth Amendment violation
- State tort claims (assault, false imprisonment, property damage)
- Bivens action (if federal agents)

STATUTE OF LIMITATIONS NOTES:
Federal civil rights claims: generally 2-3 years (varies by state)
State tort claims: check applicable state law

Prepared by: {requester_name}
Contact: {requester_contact}""",
            "required_fields": {"incident_date": "date", "location": "string", "incident_title": "string", "incident_description": "text"}
        }
    ]

    for tpl in templates_data:
        existing_template = db.query(Template).filter(Template.name == tpl["name"]).first()
        if not existing_template:
            template = Template(**tpl)
            db.add(template)
    db.commit()
    print(f"✅ Added {len(templates_data)} action templates")

    # --- Generate Actions ---
    actions = [
        {
            "incident_id": incident.id,
            "template_id": None,
            "title": "File FOIA with Local Police Department",
            "status": "pending",
            "due_date": datetime.now() + timedelta(days=3),
            "generated_content": None
        },
        {
            "incident_id": incident.id,
            "template_id": None,
            "title": "File FOIA with DHS",
            "status": "pending",
            "due_date": datetime.now() + timedelta(days=5),
            "generated_content": None
        },
        {
            "incident_id": incident.id,
            "template_id": None,
            "title": "Contact witness at coffee shop for video",
            "status": "pending",
            "due_date": datetime.now() + timedelta(days=1),
            "generated_content": "Priority: HIGH - Video evidence may be deleted. Visit Corner Coffee Shop at 501 Main St to identify and contact witness."
        },
        {
            "incident_id": incident.id,
            "template_id": None,
            "title": "Document vehicle damage/search evidence",
            "status": "completed",
            "due_date": datetime.now() - timedelta(days=1),
            "generated_content": "Take photographs of vehicle interior showing any disturbance from search. Photograph any damage."
        }
    ]

    for act in actions:
        action = Action(**act)
        db.add(action)
    db.commit()
    print(f"✅ Added {len(actions)} action items")

else:
    incident = existing_incident
    print(f"ℹ️ Incident already exists: {incident.title}")

# Save the ID before closing the session
final_incident_id = incident.id

db.close()

print("\n🎉 Seed data complete!")
print(f"""
You can now:
  1. View the API: http://localhost:8000/incidents/{final_incident_id}
  2. View the frontend: http://localhost:5173
  3. Explore the API docs: http://localhost:8000/docs
""")
