import pytest
import httpx
from sonar.gateway.transport import PerplexityGateway
from sonar.schema.request import CompletionPayload, Dialogue
from sonar.faults.diagnostics import ServiceRejection, TransportFailure

def test_query_success(respx_mock):
    respx_mock.post("https://api.perplexity.ai/chat/completions").mock(return_value=httpx.Response(200, json={
        'id': 'req_123',
        'model': 'sonar',
        'created': 1234567890,
        'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30},
        'object': 'chat.completion',
        'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': 'Response'}}]
    }))

    payload = CompletionPayload(conversation=[Dialogue(participant='user', text='Hi')])
    with PerplexityGateway(credential='test') as gateway:
        result = gateway.query(payload)
        assert result.identifier == 'req_123'
        assert result.candidates[0].reply.text == 'Response'

def test_query_401_error(respx_mock):
    respx_mock.post("https://api.perplexity.ai/chat/completions").mock(return_value=httpx.Response(401, text="Unauthorized"))

    payload = CompletionPayload(conversation=[Dialogue(participant='user', text='Hi')])
    with PerplexityGateway(credential='bad') as gateway:
        with pytest.raises(ServiceRejection) as exc:
            gateway.query(payload)
        assert exc.value.status_code == 401
        assert "Authentication failed" in str(exc.value)

def test_query_timeout(respx_mock):
    respx_mock.post("https://api.perplexity.ai/chat/completions").mock(side_effect=httpx.TimeoutException("Timeout"))

    payload = CompletionPayload(conversation=[Dialogue(participant='user', text='Hi')])
    with PerplexityGateway(credential='test') as gateway:
        with pytest.raises(TransportFailure) as exc:
            gateway.query(payload)
        assert "Timeout" in str(exc.value)
