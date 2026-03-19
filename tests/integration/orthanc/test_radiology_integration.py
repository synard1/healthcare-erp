import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import database

client = TestClient(app)

class TestRadiologyIntegration:
    """Integration tests for Radiology module"""

    def setup_method(self):
        """Setup test data"""
        # In a real implementation, this would set up test data in the database
        self.test_headers = {
            "Authorization": "Bearer test-token",
            "X-Hospital-ID": "test-hospital-123"
        }

    def test_create_radiology_order(self):
        """Test creating a radiology order"""
        order_data = {
            "accession_number": "ACC-TEST-001",
            "patient_id": "PATIENT-TEST-001",
            "patient_name": "Test Patient",
            "patient_dob": "1980-01-01",
            "patient_sex": "M",
            "modality": "CT",
            "priority": "ROUTINE"
        }

        response = client.post(
            "/api/radiology/orders",
            json=order_data,
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["accession_number"] == "ACC-TEST-001"
        assert data["patient_name"] == "Test Patient"
        assert data["order_status"] == "CREATED"

    def test_get_radiology_orders(self):
        """Test retrieving radiology orders"""
        response = client.get(
            "/api/radiology/orders",
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_worklist_for_modality(self):
        """Test retrieving DICOM worklist"""
        response = client.get(
            "/api/radiology/worklist/CT",
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_create_radiology_report(self):
        """Test creating a radiology report"""
        report_data = {
            "patient_id": "PATIENT-TEST-001",
            "patient_name": "Test Patient",
            "report_type": "CT Abdomen",
            "report_body": "Normal findings",
            "findings": "No significant abnormalities",
            "impression": "Within normal limits",
            "recommendations": "No follow-up required"
        }

        response = client.post(
            "/api/radiology/reports",
            json=report_data,
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["report_status"] == "DRAFT"
        assert data["patient_name"] == "Test Patient"

    def test_sign_radiology_report(self):
        """Test signing a radiology report"""
        # First create a report
        report_data = {
            "patient_id": "PATIENT-TEST-002",
            "patient_name": "Test Patient 2",
            "report_type": "MRI Brain"
        }

        create_response = client.post(
            "/api/radiology/reports",
            json=report_data,
            headers=self.test_headers
        )
        
        report_id = create_response.json()["id"]

        # Then sign it
        sign_response = client.put(
            f"/api/radiology/reports/{report_id}/sign",
            headers=self.test_headers
        )

        assert sign_response.status_code == 200
        data = sign_response.json()
        assert data["message"] == "Report signed successfully"

    def test_hospital_context_required(self):
        """Test that hospital context is required"""
        response = client.get("/api/radiology/orders")
        
        # Should fail without hospital context
        assert response.status_code == 400
        assert "Hospital context" in response.json()["detail"]

    def test_permission_checks(self):
        """Test RBAC permission enforcement"""
        # This would test that users without proper permissions cannot access endpoints
        # In a real implementation, this would use different user tokens
        
        response = client.get(
            "/api/radiology/orders",
            headers={"Authorization": "Bearer no-permission-token"}
        )
        
        # Should fail with permission error
        assert response.status_code in [401, 403]

    def test_pacs_studies_integration(self):
        """Test PACS studies integration"""
        response = client.get(
            "/api/radiology/pacs/studies",
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_daily_statistics(self):
        """Test daily statistics endpoint"""
        response = client.get(
            "/api/radiology/stats/daily",
            headers=self.test_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_files" in data
        assert "total_size_gb" in data

class TestRadiologyErrorHandling:
    """Test error handling in Radiology module"""

    def test_invalid_order_creation(self):
        """Test creating order with invalid data"""
        invalid_data = {
            "patient_name": "Test Patient"
            # Missing required fields
        }

        response = client.post(
            "/api/radiology/orders",
            json=invalid_data,
            headers=self.test_headers
        )

        assert response.status_code == 422  # Validation error

    def test_nonexistent_order(self):
        """Test accessing non-existent order"""
        response = client.get(
            "/api/radiology/orders/non-existent-id",
            headers=self.test_headers
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_invalid_modality_worklist(self):
        """Test worklist with invalid modality"""
        response = client.get(
            "/api/radiology/worklist/INVALID",
            headers=self.test_headers
        )

        assert response.status_code == 200  # Should return empty list, not error
        data = response.json()
        assert len(data) == 0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])