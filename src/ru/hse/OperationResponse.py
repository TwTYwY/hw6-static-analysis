import base64
import binascii
import json
from io import BytesIO
from typing import ClassVar

from javaobj import load


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: object = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        data = json.dumps(self.body, allow_nan=False).encode("utf-8")
        return f"{self.code}|2|{base64.b64encode(data).decode('ascii')}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        try:
            code_text, separator, remainder = string.partition("|")
            code = int(code_text)
            if code < 0:
                raise ValueError("Negative response code")
            body = cls._parse_body(remainder) if separator else None
            return cls(code, body)
        except (ValueError, RecursionError):
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_body(cls, remainder: str) -> object:
        mode, separator, payload = remainder.partition("|")
        if not separator:
            raise ValueError("Missing response payload")
        if mode == "1":
            return payload
        if mode == "2":
            return cls._decode_data(payload)
        if mode == "3":
            return cls.from_string(payload)
        raise ValueError("Unknown response mode")

    @staticmethod
    def _decode_data(payload: str) -> object:
        try:
            data = base64.b64decode(payload, validate=True)
        except binascii.Error as error:
            raise ValueError("Invalid Base64 response") from error
        if not data.startswith(b"\xac\xed"):
            return json.loads(data.decode("utf-8"))
        try:
            value = load(BytesIO(data)).value
        except Exception as error:
            raise ValueError("Invalid Java numeric response") from error
        if not isinstance(value, (int, float)):
            raise ValueError("Expected a numeric Java response")
        return value

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
