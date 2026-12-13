import os
import socket
import time
from pathlib import Path
from subprocess import PIPE, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_ready(process, log_path: Path, port: int, timeout_s: float = 20) -> None:
    ready_message = f"Server is running on http://localhost:{port}"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        output = log_path.read_text(encoding="utf-8", errors="replace")
        if process.poll() is not None:
            raise RuntimeError(
                f"Java server exited with code {process.returncode}\n{output}"
            )
        if ready_message in output:
            return
        time.sleep(0.1)
    raise RuntimeError(
        f"Java server did not finish startup within {timeout_s}s\n{output}"
    )


def _stop_server(process) -> None:
    if process.poll() is not None:
        return
    try:
        process.communicate("stop\n", timeout=5)
    except TimeoutExpired:
        process.terminate()
        try:
            process.wait(timeout=3)
        except TimeoutExpired:
            process.kill()
            process.wait()


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        server_dir = tmp_path_factory.mktemp("task6-java-server")
        # Detect a different process already listening before starting the fixture.
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 7000))

        log_path = server_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as server_log:
            with Popen(
                ["java", "-jar", str(jar_path)],
                cwd=server_dir,
                stdin=PIPE,
                stdout=server_log,
                stderr=server_log,
                text=True,
            ) as process:
                try:
                    _wait_ready(process, log_path, 7000)
                    yield
                finally:
                    _stop_server(process)

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://127.0.0.1:7000"), None)

    def test_client_register_success(self):
        account = self.client.register(f"register_{uuid4().hex}", "somePassword")
        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account)

        account = self.client.login(login, "somePassword")
        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)
