from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._balance_response(
            response, allow_no_money=True, allow_incorrect_session=True
        )

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._balance_response(response)

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.get_balance(self.login, self.active_session)
        return self._balance_response(response, allow_incorrect_session=True)

    @staticmethod
    def _balance_response(
        response: OperationResponse,
        *,
        allow_no_money: bool = False,
        allow_incorrect_session: bool = False,
    ) -> OperationResponse:
        empty_responses = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
        }
        empty_response = empty_responses.get(response.code)
        if empty_response is not None:
            return empty_response
        if (
            allow_incorrect_session
            and response.code == OperationResponse.INCORRECT_SESSION
        ):
            return OperationResponse.INCORRECT_SESSION_RESPONSE
        numeric_codes = (OperationResponse.SUCCEED, OperationResponse.NO_MONEY)
        if not allow_no_money:
            numeric_codes = (OperationResponse.SUCCEED,)
        if response.code in numeric_codes and isinstance(response.body, float):
            return response
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
