"""Display the seeded data in a readable format."""
import urllib.request
import json

# Fetch incident
resp = urllib.request.urlopen('http://localhost:8000/incidents/3')
data = json.loads(resp.read())

print('='*60)
print('INCIDENT:', data['title'])
print('='*60)
print(f"Status: {data['status']}")
print(f"Created: {data['created_at']}")
print()
print('DESCRIPTION:')
print(data['description'])
print()

print('-'*60)
print(f"TIMELINE EVENTS ({len(data['events'])} total)")
print('-'*60)
for e in data['events']:
    print(f"[{e['timestamp'][:16]}] @ {e['location']}")
    print(f"  {e['description']}")
    print(f"  Source: {e['source_type']}")
    print()

print('-'*60)
print(f"CLAIMS ({len(data['claims'])} total)")
print('-'*60)
for c in data['claims']:
    status_icon = "✓" if c['verification_status'] == 'supported' else "?" if c['verification_status'] == 'unverified' else "✗"
    print(f"{status_icon} [{c['confidence_score']}/10] {c['statement']}")
print()

print('-'*60)
print(f"EVIDENCE ({len(data['evidence'])} files)")
print('-'*60)
if data['evidence']:
    for ev in data['evidence']:
        print(f"  - {ev['original_filename']} ({ev['mime_type']})")
else:
    print("  (No evidence uploaded yet)")
print()

print('-'*60)
print(f"ACTION QUEUE ({len(data['actions'])} items)")
print('-'*60)
for a in data['actions']:
    status_icon = "✓" if a['status'] == 'completed' else "⏳" if a['status'] == 'pending' else "📝"
    due = a.get('due_date', 'No due date')[:10] if a.get('due_date') else 'No due date'
    print(f"{status_icon} [{a['status'].upper():10}] {a['title']}")
    if a.get('due_date'):
        print(f"   Due: {due}")
print()
