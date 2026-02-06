"""
Tests for the Evidence API endpoints.
"""
import pytest
import io


class TestEvidenceAPI:
    """Test suite for /evidence endpoints."""

    @pytest.mark.asyncio
    async def test_upload_evidence(self, client):
        """Test uploading a file as evidence."""
        # Create an incident first
        create_response = await client.post(
            "/incidents/",
            json={"title": "Evidence Upload Test"}
        )
        incident_id = create_response.json()["id"]
        
        # Create a fake file
        file_content = b"This is test file content for evidence."
        files = {"file": ("test_document.txt", io.BytesIO(file_content), "text/plain")}
        
        response = await client.post(
            f"/evidence/upload/{incident_id}",
            files=files
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["original_filename"] == "test_document.txt"
        assert data["mime_type"] == "text/plain"
        assert data["file_hash"] is not None
        assert len(data["file_hash"]) == 64  # SHA-256 produces 64 hex chars

    @pytest.mark.asyncio
    async def test_upload_evidence_incident_not_found(self, client):
        """Test 404 when uploading evidence to non-existent incident."""
        file_content = b"Orphan file content"
        files = {"file": ("orphan.txt", io.BytesIO(file_content), "text/plain")}
        
        response = await client.post("/evidence/upload/999", files=files)
        
        assert response.status_code == 404
        assert response.json()["detail"] == "Incident not found"

    @pytest.mark.asyncio
    async def test_evidence_appears_in_incident(self, client):
        """Test that uploaded evidence appears in incident details."""
        # Create incident
        create_response = await client.post(
            "/incidents/",
            json={"title": "Incident With Evidence"}
        )
        incident_id = create_response.json()["id"]
        
        # Upload evidence
        file_content = b"Evidence file content"
        files = {"file": ("proof.pdf", io.BytesIO(file_content), "application/pdf")}
        await client.post(f"/evidence/upload/{incident_id}", files=files)
        
        # Get the incident
        response = await client.get(f"/incidents/{incident_id}")
        data = response.json()
        
        assert len(data["evidence"]) == 1
        assert data["evidence"][0]["original_filename"] == "proof.pdf"

    @pytest.mark.asyncio
    async def test_upload_multiple_evidence(self, client):
        """Test uploading multiple evidence files to one incident."""
        # Create incident
        create_response = await client.post(
            "/incidents/",
            json={"title": "Multi-Evidence Incident"}
        )
        incident_id = create_response.json()["id"]
        
        # Upload multiple files
        for i, name in enumerate(["photo1.jpg", "document.pdf", "audio.mp3"]):
            files = {"file": (name, io.BytesIO(f"Content {i}".encode()), "application/octet-stream")}
            await client.post(f"/evidence/upload/{incident_id}", files=files)
        
        # Verify all evidence is attached
        response = await client.get(f"/incidents/{incident_id}")
        data = response.json()
        
        assert len(data["evidence"]) == 3
        filenames = [e["original_filename"] for e in data["evidence"]]
        assert "photo1.jpg" in filenames
        assert "document.pdf" in filenames
        assert "audio.mp3" in filenames

    @pytest.mark.asyncio
    async def test_evidence_hash_is_consistent(self, client):
        """Test that same content produces same hash (integrity check)."""
        # Create incident
        create_response = await client.post(
            "/incidents/",
            json={"title": "Hash Consistency Test"}
        )
        incident_id = create_response.json()["id"]
        
        # Upload the same content twice with different filenames
        file_content = b"Identical content for hash test"
        
        files1 = {"file": ("file1.txt", io.BytesIO(file_content), "text/plain")}
        response1 = await client.post(f"/evidence/upload/{incident_id}", files=files1)
        
        files2 = {"file": ("file2.txt", io.BytesIO(file_content), "text/plain")}
        response2 = await client.post(f"/evidence/upload/{incident_id}", files=files2)
        
        # Hashes should be identical
        assert response1.json()["file_hash"] == response2.json()["file_hash"]
