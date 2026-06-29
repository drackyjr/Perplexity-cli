import pytest
from sonar.settings.provider import SonarProfile, load_profile
from sonar.faults.diagnostics import CredentialMissing
import os

def test_profile_defaults(mock_env):
    profile = SonarProfile(api_key='test-key')
    assert profile.engine == 'sonar'
    assert profile.timeout_seconds == 30
    assert profile.creativity == 0.2
    assert profile.format == 'text'

def test_profile_env_vars(mock_env):
    mock_env.setenv('SONAR_API_KEY', 'env-key')
    mock_env.setenv('SONAR_ENGINE', 'sonar-pro')
    mock_env.setenv('SONAR_TIMEOUT', '60')
    
    profile = SonarProfile()
    assert profile.api_key == 'env-key'
    assert profile.engine == 'sonar-pro'
    assert profile.timeout_seconds == 60

def test_load_profile_overrides(mock_env):
    mock_env.setenv('SONAR_API_KEY', 'env-key')
    mock_env.setenv('SONAR_ENGINE', 'sonar-pro')
    
    profile = load_profile(overrides={'engine': 'sonar-deep-research', 'verbose': True})
    assert profile.api_key == 'env-key'
    assert profile.engine == 'sonar-deep-research'
    assert profile.verbose is True

def test_load_profile_missing_credentials(mock_env):
    with pytest.raises(CredentialMissing):
        load_profile()
