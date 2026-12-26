"""Launcher preflight checks use loopback and ephemeral ports only."""

import errno
import socket
import sys
from unittest.mock import patch

import pytest

from data_migration_framework.core.settings import Settings
from data_migration_framework.launcher import HOST, check_port, services

pytestmark = pytest.mark.unit


def test_free_port_is_released() -> None:
    with socket.socket() as reservation:
        reservation.bind((HOST, 0))
        port = reservation.getsockname()[1]
    check_port(port)
    with socket.socket() as next_owner:
        next_owner.bind((HOST, port))


def test_active_listener_blocks_probe() -> None:
    with socket.create_server((HOST, 0)) as server:
        with pytest.raises(OSError) as exc:
            check_port(server.getsockname()[1])
        assert exc.value.errno == errno.EADDRINUSE


def test_platform_reuse_policy() -> None:
    with patch("data_migration_framework.launcher.socket.socket") as factory:
        check_port(0)
    probe = factory.return_value.__enter__.return_value
    probe.bind.assert_called_once_with((HOST, 0))
    if sys.platform == "linux":
        probe.setsockopt.assert_called_once_with(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    else:
        probe.setsockopt.assert_not_called()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux server-side TIME_WAIT")
def test_recently_closed_linux_listener_can_restart() -> None:
    with socket.create_server((HOST, 0)) as listener:
        address = listener.getsockname()
        with socket.create_connection(address, timeout=5) as client:
            connection, _ = listener.accept()
            # The server closes first and the peer observes EOF before closing.
            connection.close()
            assert client.recv(1) == b""
    check_port(address[1])


@pytest.mark.parametrize(
    ("overrides", "schema", "message"),
    [
        ({"api_host": "0.0.0.0"}, None, "Distinct loopback"),
        ({"dashboard_host": "0.0.0.0"}, None, "Distinct loopback"),
        ({"dashboard_port": 18001}, None, "Distinct loopback"),
        ({"environment": "test"}, None, "Dedicated test ports"),
        ({"environment": "test", "api_port": 8001}, "fixture_example", "Dedicated test ports"),
    ],
)
def test_invalid_launch_rejected_before_probe(
    overrides: dict[str, str | int], schema: str | None, message: str
) -> None:
    settings = Settings(_env_file=None, api_port=18001, dashboard_port=18501)
    with patch("data_migration_framework.launcher.check_port") as probe:
        with (
            pytest.raises(ValueError, match=message),
            services(settings.model_copy(update=overrides), schema),
        ):
            pytest.fail("Unsafe settings reached startup")
        probe.assert_not_called()
