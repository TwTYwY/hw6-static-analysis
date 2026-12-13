import re
import shutil
import subprocess  # nosec B404
from ipaddress import ip_address

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        self.connection_uri = url.rstrip("/")

    def _post(self, path: str, data: dict[str, str | int | float]) -> OperationResponse:
        try:
            url = f"{self.connection_uri}{path}"
            response = requests.post(url, json=data, timeout=5)
            response.raise_for_status()
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except requests.RequestException as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))
        return OperationResponse.from_string(response.text)

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )

    @staticmethod
    def _is_ping_host(host: str) -> bool:
        try:
            ip_address(host)
        except ValueError:
            return re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}", host) is not None
        return True

    def ping(self, host: str, retry_count: int) -> bool:
        executable = shutil.which("ping")
        if executable is None or not self._is_ping_host(host):
            return False
        for _ in range(max(1, retry_count)):
            if self._ping_once(executable, host):
                return True
        return False

    @staticmethod
    def _ping_once(executable: str, host: str) -> bool:
        try:
            result = subprocess.run(  # nosec B603
                [executable, "-c", "1", host],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        return result.returncode == 0
