from __future__ import annotations

import base64
import json
from io import BytesIO
from typing import Any, ClassVar

import javaobj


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

    ACCOUNT_MANAGER_RESPONSE: ClassVar[OperationResponse]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar[OperationResponse]
    UNDEFINED_ERROR_RESPONSE: ClassVar[OperationResponse]
    NOT_LOGGED_RESPONSE: ClassVar[OperationResponse]
    INCORRECT_SESSION_RESPONSE: ClassVar[OperationResponse]
    SUCCEED_RESPONSE: ClassVar[OperationResponse]
    NO_MONEY_RESPONSE: ClassVar[OperationResponse]
    ENCODING_ERROR_RESPONSE: ClassVar[OperationResponse]
    ALREADY_INITIATED_RESPONSE: ClassVar[OperationResponse]
    NULL_ARGUMENT_EXCEPTION: ClassVar[OperationResponse]
    CONNECTION_ERROR_RESPONSE: ClassVar[OperationResponse]

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        encoded = base64.b64encode(json.dumps(self.body).encode()).decode("ascii")
        return f"{self.code}|2|json:{encoded}"

    @classmethod
    def from_string(cls, text: str) -> OperationResponse:
        try:
            code_text, separator, payload = text.partition("|")
            code = int(code_text)
            if not separator and code >= 0:
                return cls(code)
            mode, separator, body = payload.partition("|")
            if separator:
                return cls(code, cls._decode_body(int(mode), body))
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, text)
        return cls(cls.UNDEFINED_ERROR, text)

    @classmethod
    def _decode_body(cls, mode: int, body: str) -> Any:
        if mode == 1:
            return body
        if mode == 2:
            return cls._response_from_string(body)
        if mode == 3:
            return cls.from_string(body)
        raise ValueError(f"Unknown response mode: {mode}")

    @staticmethod
    def _response_from_string(text: str) -> Any:
        if text.startswith("json:"):
            return json.loads(base64.b64decode(text[5:], validate=True))
        try:
            data = base64.b64decode(text, validate=True)
            return javaobj.load(BytesIO(data)).value
        except Exception as error:
            raise ValueError("Invalid Java response") from error

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message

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


OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED, None
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD, None
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR, None
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION, None
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED, None)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(
    OperationResponse.NO_MONEY, None
)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR, None
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED, None
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
