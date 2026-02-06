"""
Tests for the Actions API endpoints.
"""
import pytest


class TestActionsAPI:
    """Test suite for /actions endpoints."""

    @pytest.mark.asyncio
    async def test_generate_actions_for_incident(self, client):
        """Test generating action items for an incident."""
        # Create an incident first
        create_response = await client.post(
            "/incidents/",
            json={"title": "Case needing FOIA", "description": "Traffic stop incident"}
        )
        incident_id = create_response.json()["id"]
        
        # Generate actions
        response = await client.post(f"/actions/generate/{incident_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        
        # Should have generated a FOIA action
        action = data[0]
        assert "FOIA" in action["title"]
        assert action["status"] == "generated"
        assert action["incident_id"] == incident_id
        assert action["generated_content"] is not None

    @pytest.mark.asyncio
    async def test_generate_actions_incident_not_found(self, client):
        """Test 404 when generating actions for non-existent incident."""
        response = await client.post("/actions/generate/999")
        
        assert response.status_code == 404
        assert response.json()["detail"] == "Incident not found"

    @pytest.mark.asyncio
    async def test_generate_actions_idempotent(self, client):
        """Test that calling generate_actions twice returns the same action."""
        # Create an incident
        create_response = await client.post(
            "/incidents/",
            json={"title": "Idempotent Test"}
        )
        incident_id = create_response.json()["id"]
        
        # Generate actions twice
        response1 = await client.post(f"/actions/generate/{incident_id}")
        response2 = await client.post(f"/actions/generate/{incident_id}")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # Should return the same action, not create a duplicate
        data1 = response1.json()
        data2 = response2.json()
        assert len(data1) == len(data2)
        assert data1[0]["id"] == data2[0]["id"]

    @pytest.mark.asyncio
    async def test_get_actions_for_incident(self, client):
        """Test listing actions for an incident."""
        # Create incident and generate actions
        create_response = await client.post(
            "/incidents/",
            json={"title": "List Actions Test"}
        )
        incident_id = create_response.json()["id"]
        await client.post(f"/actions/generate/{incident_id}")
        
        # Get actions
        response = await client.get(f"/actions/?incident_id={incident_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_get_actions_empty(self, client):
        """Test listing actions when none exist."""
        # Create incident without generating actions
        create_response = await client.post(
            "/incidents/",
            json={"title": "No Actions Yet"}
        )
        incident_id = create_response.json()["id"]
        
        response = await client.get(f"/actions/?incident_id={incident_id}")
        
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_generated_content_includes_incident_title(self, client):
        """Test that generated FOIA content includes the incident title."""
        # Create incident with specific title
        create_response = await client.post(
            "/incidents/",
            json={"title": "Downtown Traffic Stop - March 2024"}
        )
        incident_id = create_response.json()["id"]
        
        # Generate actions
        response = await client.post(f"/actions/generate/{incident_id}")
        data = response.json()
        
        # The generated content should reference the incident
        action = data[0]
        assert "Downtown Traffic Stop" in action["generated_content"]
