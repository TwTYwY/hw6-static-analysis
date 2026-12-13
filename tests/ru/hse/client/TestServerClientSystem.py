import os
import socket
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _available_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def _wait_server(process, port, log_path):
    deadline = time.monotonic() + 12
    ready = f"Server is running on http://localhost:{port}"
    while time.monotonic() < deadline and process.poll() is None:
        output = log_path.read_text(encoding="utf-8", errors="replace")
        if ready in output.splitlines():
            return
        time.sleep(0.1)
    output = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Java server did not start on port {port}\n{output}")


def _stop_server(process):
    if process.poll() is not None:
        return
    try:
        process.communicate("stop\n", timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        if server_url := os.getenv("SERVER_URL"):
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        port = _available_port()
        work_dir = tmp_path_factory.mktemp("java-server")
        log_path = work_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                ["java", "-jar", str(jar_path), str(port)],
                cwd=work_dir,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            try:
                _wait_server(process, port, log_path)
                yield f"http://127.0.0.1:{port}"
            finally:
                _stop_server(process)

    def test_client_register_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"loginRegisterCorrect_{uuid4().hex}"

        account = client.register(login, "somePassword")

        assert account is not None
        assert account.active_session
        client.logout(account)

    def test_client_login_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"loginCorrectForRelogin_{uuid4().hex}"
        account = client.register(login, "somePassword")
        client.logout(account)

        account = client.login(login, "somePassword")

        assert account is not None
        assert account.active_session
        client.logout(account)
