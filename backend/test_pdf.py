
import requests
import time

BASE_URL = "http://localhost:8000"

# Text block > 1 page length to test wrapping/paging
LONG_TEXT = """
Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.

""" * 20

def test_pdf_wrapping():
    print("Testing PDF Generation with Long Text...")
    
    # 1. Create a Fake Action directly in DB (cheating for speed, usually we'd use API if it exposed create)
    # Actually, let's use the 'generate' endpoint which creates an action, then we update it via SQL for the test?
    # Or cleaner: Just use SQL to insert a test action.
    from database import SessionLocal
    from models import Action
    from datetime import datetime
    
    db = SessionLocal()
    try:
        # Create test action
        action = Action(
            incident_id=1,
            title="TEST ACTION - PDF WRAPPING",
            status="pending",
            generated_content=LONG_TEXT,
            due_date=datetime.now()
        )
        db.add(action)
        db.commit()
        db.refresh(action)
        print(f"✅ Created Test Action ID: {action.id}")
        
        # 2. Request PDF
        r = requests.get(f"{BASE_URL}/actions/{action.id}/pdf")
        if r.status_code == 200:
            filename = f"test_action_{action.id}.pdf"
            with open(filename, 'wb') as f:
                f.write(r.content)
            print(f"✅ PDF downloaded successfully: {filename}")
            print(f"   Size: {len(r.content)} bytes")
        else:
            print(f"❌ PDF generation failed: {r.status_code} - {r.text}")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    test_pdf_wrapping()
