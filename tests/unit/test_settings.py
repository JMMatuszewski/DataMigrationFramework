import logging
import os
from importlib.metadata import version
from pathlib import Path

import pytest
from pydantic import ValidationError

import data_migration_framework as framework
from data_migration_framework.core.logging import configure_logging
from data_migration_framework.core.settings import Settings

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in list(os.environ):
        if name.upper().startswith("DMF_"):
            monkeypatch.delenv(name)


def test_installed_package_and_settings_share_version():
    assert Settings().app_version == framework.__version__ == version("data-migration-framework")


def test_local_defaults_do_not_create_files(tmp_path):
    settings = Settings()
    assert settings.environment == "development"
    assert settings.api_host == settings.dashboard_host == "127.0.0.1"
    assert (settings.api_port, settings.dashboard_port) == (8001, 8501)
    assert settings.postgres_host == settings.test_postgres_host == "127.0.0.1"
    assert (settings.postgres_port, settings.test_postgres_port) == (5433, 5434)
    assert settings.postgres_password is settings.test_postgres_password is None
    assert settings.test_legacy_path != settings.legacy_path
    assert settings.test_postgres_db != settings.postgres_db
    assert settings.test_postgres_user != settings.postgres_user
    assert not list(tmp_path.iterdir())


def test_environment_overrides_dotenv(monkeypatch):
    Path(".env").write_text("DMF_LOG_LEVEL=DEBUG\nDMF_API_PORT=8100\n", encoding="utf-8")
    monkeypatch.setenv("DMF_API_PORT", "8200")
    monkeypatch.setenv("DMF_ENVIRONMENT", "test")
    settings = Settings()
    assert settings.api_port == 8200
    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("test_legacy_path", "data/../data/legacy.sqlite3"),
        ("test_postgres_db", "dmf_dev"),
        ("test_postgres_user", "dmf_dev"),
        ("test_postgres_port", 5433),
        ("api_port", 65536),
        ("log_level", "VERBOSE"),
    ],
)
def test_invalid_or_overlapping_configuration_fails(field, value):
    with pytest.raises(ValidationError):
        Settings(**{field: value})


def test_logging_reconfiguration_and_secret_handling(capsys, monkeypatch):
    logger = logging.getLogger("data_migration_framework")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "propagate", False)
    monkeypatch.setattr(logger, "level", logger.level)
    settings = Settings(postgres_password="hidden-value")
    configure_logging(settings)
    settings.log_level = "WARNING"
    configured = configure_logging(settings)
    configured.info("filtered")
    configured.warning("ready")
    output = capsys.readouterr().err
    assert output.count("ready") == 1
    assert "filtered" not in output
    assert "hidden-value" not in output + repr(settings)
