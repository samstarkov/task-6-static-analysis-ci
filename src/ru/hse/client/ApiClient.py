import math
import platform
import re
import shutil
import subprocess  # nosec B404
from ipaddress import ip_address

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url.rstrip("/")

    def _post(self, path: str, data: dict[str, str | int | float]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}/{path}", json=data, timeout=(3.05, 10)
            )
            response.raise_for_status()
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except requests.RequestException as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))
        return OperationResponse.from_string(response.text)

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._change_balance("withdraw", login, session, balance)

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._change_balance("deposit", login, session, balance)

    def _change_balance(
        self, operation: str, login: str, session: int, balance: float
    ) -> OperationResponse:
        if not math.isfinite(balance):
            return OperationResponse(
                OperationResponse.UNDEFINED_ERROR, "Invalid amount"
            )
        return self._post(
            f"account/{operation}",
            {"login": login, "session": session, "amount": balance},
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post("account/logout", {"login": login, "session": active_session})

    @staticmethod
    def _valid_ping_host(host: str) -> bool:
        try:
            ip_address(host)
        except ValueError:
            label = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
            return re.fullmatch(rf"{label}(?:\.{label})*\.?", host) is not None
        return True

    def ping(self, host: str, retry_count: int) -> bool:
        executable = shutil.which("ping")
        if executable is None or not self._valid_ping_host(host):
            return False

        count_flag = "-n" if platform.system() == "Windows" else "-c"
        try:
            result = subprocess.run(  # nosec B603
                [executable, count_flag, str(max(1, retry_count)), host],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        return result.returncode == 0
