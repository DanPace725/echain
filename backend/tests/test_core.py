"""
Tests for core API endpoints (health, root).
"""
import pytest


class TestCoreAPI:
    """Test suite for core API endpoints."""

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test the root endpoint returns welcome message."""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Civic Incident OS" in data["message"]

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test the health check endpoint."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
