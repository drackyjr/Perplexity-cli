import pytest
from click.testing import CliRunner
from sonar.console.root import sonar_cli
import os

@pytest.fixture
def runner():
    return CliRunner()

def test_cli_help(runner):
    result = runner.invoke(sonar_cli, ['--help'])
    assert result.exit_code == 0
    assert 'Sonar' in result.output
    assert 'ask' in result.output
    assert 'background' in result.output
    assert 'shell-setup' in result.output

def test_cli_ask_help(runner):
    result = runner.invoke(sonar_cli, ['ask', '--help'])
    assert result.exit_code == 0
    assert '--engine' in result.output
    assert '--persona' in result.output
    assert '--creativity' in result.output

def test_cli_missing_api_key(runner, mock_env):
    # Ensure no config files are found by setting dummy path
    result = runner.invoke(sonar_cli, ['--config', '/does/not/exist.toml', 'ask', 'Hello'])
    assert result.exit_code != 0
    assert 'API key' in result.output

def test_cli_ask_empty_message(runner, mock_env):
    # Pass api key to pass config loading, but no message
    result = runner.invoke(sonar_cli, ['--api-key', 'test-key', 'ask'])
    assert result.exit_code != 0
    assert 'No query provided' in result.output

def test_cli_shell_setup(runner):
    result = runner.invoke(sonar_cli, ['shell-setup', 'bash'])
    assert result.exit_code == 0
    assert 'complete -o default -F _sonar_completion sonar' in result.output
