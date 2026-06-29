import pytest
from sonar.helpers.intake import gather_message
from sonar.faults.diagnostics import InvalidInput
import io

def test_gather_message_from_args():
    msg = gather_message(('Hello', 'world'))
    assert msg == 'Hello world'

def test_gather_message_from_args_empty_strings():
    with pytest.raises(InvalidInput):
        gather_message(('', '  '))

def test_gather_message_from_stdin(monkeypatch):
    mock_stdin = io.StringIO("Hello from stdin\n")
    # Mock isatty to return False (simulating pipe)
    mock_stdin.isatty = lambda: False
    monkeypatch.setattr('sys.stdin', mock_stdin)
    
    msg = gather_message(())
    assert msg == 'Hello from stdin'

def test_gather_message_empty(monkeypatch):
    mock_stdin = io.StringIO("   \n")
    mock_stdin.isatty = lambda: False
    monkeypatch.setattr('sys.stdin', mock_stdin)
    
    with pytest.raises(InvalidInput):
        gather_message(())
