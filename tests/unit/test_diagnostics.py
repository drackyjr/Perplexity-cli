import pytest
from sonar.faults.diagnostics import SonarError, CredentialMissing, ServiceRejection, TransportFailure, handle_fault

def test_credential_missing():
    err = CredentialMissing()
    assert "SONAR_API_KEY" in err.guidance

def test_service_rejection_from_status():
    err_401 = ServiceRejection.from_status(401, "unauth")
    assert "Authentication failed" in err_401.guidance
    
    err_429 = ServiceRejection.from_status(429, "too fast")
    assert "Rate limit" in err_429.guidance
    
    err_500 = ServiceRejection.from_status(500, "internal")
    assert "internal error" in err_500.guidance
    
    err_other = ServiceRejection.from_status(418, "teapot")
    assert "Unexpected service response" in err_other.guidance

def test_handle_fault(mock_console, monkeypatch):
    import sonar.faults.diagnostics
    monkeypatch.setattr(sonar.faults.diagnostics, "build_console", lambda: mock_console)
    
    err = CredentialMissing("Message")
    handle_fault(err)
    
    assert mock_console.print.called
