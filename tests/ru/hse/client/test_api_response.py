from unittest.mock import Mock

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize("body", [42, 3.5, {"value": [1, True]}, "a|b", None])
def test_response_round_trip(body):
    response = OperationResponse(OperationResponse.SUCCEED, body)
    decoded = OperationResponse.from_string(response.to_result_string())
    assert decoded.code == response.code
    assert decoded.body == body


def test_response_rejects_invalid_encoding():
    result = OperationResponse.from_string("0|2|json:???")
    assert result.code == OperationResponse.UNDEFINED_ERROR


def test_deposit_uses_verified_tls_and_timeout(monkeypatch):
    mock_response = Mock(text="0|1|ok")
    send = Mock(return_value=mock_response)
    monkeypatch.setattr(requests, "post", send)

    result = ApiClient("https://example.invalid").deposit("user", 0, 5.0)

    send.assert_called_once_with(
        "https://example.invalid/account/deposit",
        json={"login": "user", "session": 0, "amount": 5.0},
        timeout=(3.05, 10),
    )
    mock_response.raise_for_status.assert_called_once_with()
    assert result.body == "ok"


def test_timeout_is_reported_as_connection_error(monkeypatch):
    monkeypatch.setattr(requests, "post", Mock(side_effect=requests.Timeout))
    result = ApiClient("https://example.invalid").withdraw("user", 0, 5.0)
    assert result.code == OperationResponse.CONNECTION_ERROR
