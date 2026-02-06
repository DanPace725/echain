
import sys
import os
import logging

# Add backend directory to sys.path
sys.path.append(os.getcwd())

# Disable logging
logging.getLogger('sqlalchemy.engine').setLevel(logging.ERROR)

from database import SessionLocal, engine
from models import Incident
from schemas import IncidentRead
from pydantic import ValidationError

def debug_incidents():
    # Force disable echo on engine if possible, though it might be too late
    engine.echo = False
    
    db = SessionLocal()
    results = []
    try:
        incidents = db.query(Incident).all()
        results.append(f"Found {len(incidents)} incidents.")
        
        valid_count = 0
        for incident in incidents:
            try:
                data = IncidentRead.model_validate(incident)
                valid_count += 1
            except ValidationError as e:
                results.append(f"Incident {incident.id}: INVALID - {e}")
            except Exception as e:
                results.append(f"Incident {incident.id}: ERROR - {e}")
        
        results.append(f"Total Valid: {valid_count}/{len(incidents)}")
                
    except Exception as e:
        results.append(f"Fatal Error: {e}")
    finally:
        db.close()
    
    with open("debug_result.txt", "w") as f:
        f.write("\n".join(results))

if __name__ == "__main__":
    debug_incidents()
