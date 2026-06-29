import pytest
from pydantic import ValidationError
from sonar.schema.request import CompletionPayload, Dialogue, SearchPreferences
from sonar.schema.response import CompletionResult, TokenUsage, Candidate, BackgroundJobResult, BackgroundJobPhase

def test_dialogue_serialization():
    msg = Dialogue(participant='user', text='Hello')
    data = msg.model_dump(by_alias=True)
    assert data == {'role': 'user', 'content': 'Hello'}

def test_completion_payload_serialization():
    payload = CompletionPayload(
        conversation=[Dialogue(participant='user', text='Hi')],
        creativity=0.5,
        token_limit=100
    )
    data = payload.model_dump(by_alias=True, exclude_none=True)
    assert data['model'] == 'sonar'
    assert len(data['messages']) == 1
    assert data['temperature'] == 0.5
    assert data['max_tokens'] == 100
    assert 'search_mode' not in data

def test_completion_payload_validation():
    with pytest.raises(ValidationError):
        # Invalid temperature
        CompletionPayload(
            conversation=[Dialogue(participant='user', text='Hi')],
            creativity=2.5
        )

def test_completion_result_deserialization():
    data = {
        'id': 'req_123',
        'model': 'sonar',
        'created': 1234567890,
        'usage': {
            'prompt_tokens': 10,
            'completion_tokens': 20,
            'total_tokens': 30
        },
        'object': 'chat.completion',
        'choices': [
            {
                'index': 0,
                'message': {'role': 'assistant', 'content': 'Response'},
                'finish_reason': 'stop'
            }
        ]
    }
    result = CompletionResult.model_validate(data)
    assert result.identifier == 'req_123'
    assert result.token_stats.combined_tokens == 30
    assert result.candidates[0].reply.text == 'Response'

def test_background_job_result_deserialization():
    data = {
        'id': 'job_123',
        'model': 'sonar',
        'created_at': 1234567890,
        'status': 'IN_PROGRESS'
    }
    result = BackgroundJobResult.model_validate(data)
    assert result.job_id == 'job_123'
    assert result.phase == BackgroundJobPhase.RUNNING
