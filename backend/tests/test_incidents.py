"""
Tests for the Incidents API endpoints.
"""
import pytest
from datetime import datetime


class TestIncidentsAPI:
    """Test suite for /incidents endpoints."""

    @pytest.mark.asyncio
    async def test_create_incident(self, client):
        """Test creating a new incident."""
        response = await client.post(
            "/incidents/",
            json={"title": "Test Incident", "description": "A test description"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Incident"
        assert data["description"] == "A test description"
        assert data["status"] == "draft"
        assert data["id"] is not None
        assert data["user_id"] == 1

    @pytest.mark.asyncio
    async def test_create_incident_minimal(self, client):
        """Test creating an incident with only required fields."""
        response = await client.post(
            "/incidents/",
            json={"title": "Minimal Incident"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Minimal Incident"
        assert data["description"] is None

    @pytest.mark.asyncio
    async def test_list_incidents_empty(self, client):
        """Test listing incidents when none exist."""
        response = await client.get("/incidents/")
        
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_list_incidents(self, client):
        """Test listing incidents after creating some."""
        # Create two incidents
        await client.post("/incidents/", json={"title": "Incident 1"})
        await client.post("/incidents/", json={"title": "Incident 2"})
        
        response = await client.get("/incidents/")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        titles = [i["title"] for i in data]
        assert "Incident 1" in titles
        assert "Incident 2" in titles

    @pytest.mark.asyncio
    async def test_get_incident_by_id(self, client):
        """Test retrieving a specific incident."""
        # Create an incident
        create_response = await client.post(
            "/incidents/",
            json={"title": "Specific Incident", "description": "Details here"}
        )
        incident_id = create_response.json()["id"]
        
        # Retrieve it
        response = await client.get(f"/incidents/{incident_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == incident_id
        assert data["title"] == "Specific Incident"

    @pytest.mark.asyncio
    async def test_get_incident_not_found(self, client):
        """Test 404 for non-existent incident."""
        response = await client.get("/incidents/999")
        
        assert response.status_code == 404
        assert response.json()["detail"] == "Incident not found"

    @pytest.mark.asyncio
    async def test_add_event_to_incident(self, client):
        """Test adding a timeline event to an incident."""
        # Create an incident first
        create_response = await client.post(
            "/incidents/",
            json={"title": "Incident With Events"}
        )
        incident_id = create_response.json()["id"]
        
        # Add an event
        event_data = {
            "timestamp": "2024-01-15T10:30:00",
            "description": "First event in timeline",
            "location": "123 Main St",
            "source_type": "firsthand_witness"
        }
        response = await client.post(
            f"/incidents/{incident_id}/events",
            json=event_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "First event in timeline"
        assert data["location"] == "123 Main St"
        assert data["incident_id"] == incident_id

    @pytest.mark.asyncio
    async def test_add_event_incident_not_found(self, client):
        """Test 404 when adding event to non-existent incident."""
        event_data = {
            "timestamp": "2024-01-15T10:30:00",
            "description": "Orphan event",
            "source_type": "third_party_witness"
        }
        response = await client.post("/incidents/999/events", json=event_data)
        
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_incident_includes_events(self, client):
        """Test that getting an incident includes its events."""
        # Create incident and add event
        create_response = await client.post(
            "/incidents/",
            json={"title": "Full Incident"}
        )
        incident_id = create_response.json()["id"]
        
        await client.post(
            f"/incidents/{incident_id}/events",
            json={
                "timestamp": "2024-01-15T10:30:00",
                "description": "Event 1",
                "source_type": "firsthand_witness"
            }
        )
        
        # Get the incident
        response = await client.get(f"/incidents/{incident_id}")
        data = response.json()
        
        assert len(data["events"]) == 1
        assert data["events"][0]["description"] == "Event 1"
