import pytest
import os
from unittest.mock import MagicMock

@pytest.fixture
def mock_env(monkeypatch):
    """Clear environment of SONAR_ prefixed variables."""
    for k in list(os.environ.keys()):
        if k.startswith('SONAR_'):
            monkeypatch.delenv(k, raising=False)
    yield monkeypatch

@pytest.fixture
def mock_console():
    """Mock rich console."""
    return MagicMock()
