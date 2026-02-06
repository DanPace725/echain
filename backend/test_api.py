
import requests
import json

BASE_URL = "http://localhost:8000"

def test_citations():
    print("Testing Citation API...")

    # 1. Create Citation
    payload = {
        "evidence_id": 1,
        "event_id": 1,
        "citation_type": "supports",
        "timestamp_start": "00:01:23",
        "notes": "Video confirms arrival time"
    }
    
    try:
        r = requests.post(f"{BASE_URL}/citations", json=payload)
        r.raise_for_status()
        cit = r.json()
        print(f"✅ Created Citation ID: {cit['id']}")
    except Exception as e:
        print(f"❌ Failed to create citation: {e}")
        if 'r' in locals(): print(r.text)
        return

    # 2. Get Citations for Event
    try:
        r = requests.get(f"{BASE_URL}/events/1/citations")
        r.raise_for_status()
        cits = r.json()
        print(f"✅ Fetched {len(cits)} citations for Event 1")
        print(json.dumps(cits, indent=2))
    except Exception as e:
        print(f"❌ Failed to get citations: {e}")

if __name__ == "__main__":
    test_citations()
