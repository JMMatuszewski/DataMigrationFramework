import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from .core.settings import Settings
from .database.safety import ROOT, local_path

HOST = "127.0.0.1"


def check_port(port: int) -> None:
    with socket.socket() as sock:
        # Match Linux server binds after shutdown while TCP is in TIME_WAIT.
        # Windows reuse can allow binding over a live listener.
        if sys.platform == "linux":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, port))


def ready(
    child: subprocess.Popen, url: str, environment: str | None = None, read_only: bool = False
) -> None:
    deadline = time.monotonic() + 40
    with httpx.Client(timeout=3, trust_env=False) as client:
        while time.monotonic() < deadline and child.poll() is None:
            try:
                response = client.get(url)
                if response.is_success:
                    if environment and (
                        response.json()["environment"] != environment
                        or response.json()["read_only"] != read_only
                    ):
                        raise RuntimeError("Unexpected environment")
                    return
            except httpx.TransportError:
                pass
            time.sleep(0.15)
    raise RuntimeError("Service unavailable")


@contextmanager
def services(
    settings: Settings | None = None, schema: str | None = None, read_only: bool = False
) -> Iterator[tuple[str, str, list[subprocess.Popen]]]:
    s = settings or Settings()
    if s.api_host != HOST or s.dashboard_host != HOST or s.api_port == s.dashboard_port:
        raise ValueError("Distinct loopback listeners required")
    if s.environment == "test":
        if not schema or {s.api_port, s.dashboard_port} & {
            8001,
            8501,
            Settings().api_port,
            Settings().dashboard_port,
        }:
            raise ValueError("Dedicated test ports and schema required")
    for port in (s.api_port, s.dashboard_port):
        check_port(port)
    api = f"http://{HOST}:{s.api_port}"
    ui = f"http://{HOST}:{s.dashboard_port}"
    env = os.environ.copy()
    env.update(
        DMF_ENVIRONMENT=s.environment,
        DMF_API_PORT=str(s.api_port),
        DMF_DASHBOARD_PORT=str(s.dashboard_port),
        DMF_READ_ONLY=str(int(read_only)),
        DMF_FIXTURE=schema or "",
        STREAMLIT_BROWSER_GATHER_USAGE_STATS="false",
    )
    if s.environment == "test":
        env["DMF_TEST_LEGACY_PATH"] = str(local_path(s))
    children = []
    (ROOT / ".tmp").mkdir(exist_ok=True)
    control = TemporaryDirectory(dir=ROOT / ".tmp")
    env["DMF_CONTROL_DIR"] = control.name
    try:
        for args, path in [
            (["-m", "data_migration_framework.api.server"], api + "/api/v1/health"),
            (
                [
                    "-m",
                    "data_migration_framework.dashboard.server",
                    "run",
                    str(Path(__file__).parent / "dashboard/app.py"),
                    "--server.address",
                    HOST,
                    "--server.port",
                    str(s.dashboard_port),
                    "--server.headless=true",
                    "--server.fileWatcherType=none",
                ],
                ui + "/_stcore/health",
            ),
        ]:
            child = subprocess.Popen(
                [sys.executable, *args], env=env, cwd=ROOT, stdin=subprocess.PIPE
            )
            children.append(child)
            ready(child, path, s.environment if len(children) == 1 else None, read_only)
        yield api, ui, children
    finally:
        control.cleanup()
        for child in children:
            child.stdin.close()
        for child in reversed(children):
            if child.poll() is None:
                # The UI watches the control directory. The API drains on EOF.
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
