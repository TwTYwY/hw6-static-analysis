from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            "rO0ABXNyAA5qYXZhLmxhbmcuTG9uZzuL5JDMjyPfAgABSgAFdmFsdWV4cgAQamF2"
            "YS5sYW5nLk51bWJlcoaslR0LlOCLAgAAeHAAAAAAB1vNFQ==",
            123456789,
        ),
        (
            "rO0ABXNyABBqYXZhLmxhbmcuRG91YmxlgLPCSilr+wQCAAFEAAV2YWx1ZXhyABBq"
            "YXZhLmxhbmcuTnVtYmVyhqyVHQuU4IsCAAB4cEApAAAAAAAA",
            12.5,
        ),
    ],
)
def test_read_numeric_response_from_java(payload, expected):
    response = OperationResponse.from_string(f"0|2|{payload}")

    assert response.code == OperationResponse.SUCCEED
    assert type(response.body) is type(expected)
    assert response.body == expected


def test_response_round_trip_with_nested_body():
    original = OperationResponse(
        OperationResponse.INCORRECT_RESPONSE,
        OperationResponse(OperationResponse.NO_MONEY, 12.5),
    )

    restored = OperationResponse.from_string(original.to_result_string())

    assert restored.code == original.code
    assert isinstance(restored.body, OperationResponse)
    assert restored.body.code == OperationResponse.NO_MONEY
    assert restored.body.body == 12.5
    assert str(restored).endswith("[12.5]]")


def test_deposit_keeps_tls_defaults_and_sets_timeout():
    response = Mock(text="0")
    client = ApiClient("https://bank.example")

    with patch.object(requests, "post", return_value=response) as post:
        result = client.deposit("demo", 42, 17.5)

    assert result.code == OperationResponse.SUCCEED
    response.raise_for_status.assert_called_once_with()
    post.assert_called_once_with(
        "https://bank.example/account/deposit",
        json={"login": "demo", "session": 42, "amount": 17.5},
        timeout=5,
    )


def test_timeout_is_reported_as_connection_error():
    client = ApiClient("https://bank.example")

    with patch.object(requests, "post", side_effect=requests.Timeout):
        response = client.get_balance("demo", 42)

    assert response.code == OperationResponse.CONNECTION_ERROR
