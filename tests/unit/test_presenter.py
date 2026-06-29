import pytest
from unittest.mock import MagicMock
from sonar.rendering.presenter import render_completion_text, render_job_text
from sonar.schema.response import CompletionResult, Candidate, Dialogue, TokenUsage, Citation, BackgroundJobResult, BackgroundJobPhase

def test_render_completion_text(mock_console):
    result = CompletionResult(
        identifier='req_1',
        engine='sonar',
        generated_at=123,
        token_stats=TokenUsage(input_tokens=1, output_tokens=2, combined_tokens=3),
        kind='chat.completion',
        candidates=[Candidate(position=0, reply=Dialogue(participant='assistant', text='Answer'))],
        citations=[Citation(heading='Source', link='http://test.com')]
    )
    
    render_completion_text(mock_console, result, show_sources=True)
    
    assert mock_console.print.called
    calls = mock_console.print.call_args_list
    # The actual text is printed
    assert any('Answer' in str(call) for call in calls)
    # The source is printed
    assert any('Source' in str(call) for call in calls)

def test_render_completion_text_no_sources(mock_console):
    result = CompletionResult(
        identifier='req_1',
        engine='sonar',
        generated_at=123,
        token_stats=TokenUsage(input_tokens=1, output_tokens=2, combined_tokens=3),
        kind='chat.completion',
        candidates=[Candidate(position=0, reply=Dialogue(participant='assistant', text='Answer'))]
    )
    
    render_completion_text(mock_console, result, show_sources=True) # No citations exist
    calls = mock_console.print.call_args_list
    assert not any('Sources' in str(call) for call in calls)

def test_render_job_text(mock_console):
    job = BackgroundJobResult(
        job_id='job_1',
        engine='sonar',
        submitted_at=1234567890,
        phase=BackgroundJobPhase.RUNNING
    )
    
    render_job_text(mock_console, job)
    calls = mock_console.print.call_args_list
    assert any('job_1' in str(call) for call in calls)
    assert any('RUNNING' in str(call) for call in calls)
