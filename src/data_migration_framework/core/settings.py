"""Local configuration. Loading settings never opens a database."""

from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from data_migration_framework import __version__

Port = Annotated[int, Field(ge=1, le=65535)]
Identifier = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,62}$")]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DMF_", env_file=".env", extra="ignore")

    app_name: str = "Data Migration & Validation Framework"
    app_version: str = __version__
    admin_password: SecretStr | None = Field(default=None, repr=False)
    test_admin_password: SecretStr | None = Field(default=None, repr=False)
    migrator_password: SecretStr | None = Field(default=None, repr=False)
    test_migrator_password: SecretStr | None = Field(default=None, repr=False)
    environment: Literal["development", "test", "demo"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    legacy_path: Path = Path("data/legacy.sqlite3")
    postgres_host: str = "127.0.0.1"
    postgres_port: Port = 5433
    postgres_db: Identifier = "dmf_dev"
    postgres_user: Identifier = "dmf_dev"
    postgres_password: SecretStr | None = Field(default=None, repr=False)

    test_legacy_path: Path = Path(".tmp/tests/legacy.sqlite3")
    test_postgres_host: str = "127.0.0.1"
    test_postgres_port: Port = 5434
    test_postgres_db: Identifier = "dmf_test"
    test_postgres_user: Identifier = "dmf_test"
    test_postgres_password: SecretStr | None = Field(default=None, repr=False)

    api_host: str = "127.0.0.1"
    api_port: Port = 8001
    dashboard_host: str = "127.0.0.1"
    dashboard_port: Port = 8501
    reports_dir: Path = Path("reports")
    logs_dir: Path = Path("logs")

    @model_validator(mode="after")
    def check_isolation(self) -> Self:
        if self.test_legacy_path.resolve() == self.legacy_path.resolve():
            raise ValueError("Use separate SQLite files for development and tests")
        if (
            self.test_postgres_db == self.postgres_db
            or self.test_postgres_user == self.postgres_user
            or self.test_postgres_port == self.postgres_port
        ):
            raise ValueError("Use distinct local PostgreSQL ports, databases and roles")
        return self
