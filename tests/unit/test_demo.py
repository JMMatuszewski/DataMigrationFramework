import pytest

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import endpoint, local_path

pytestmark = pytest.mark.unit


def test_runtime_cannot_bootstrap_or_use_local_paths():
    s = Settings(
        _env_file=None,
        admin_password=None,
        migrator_password=None,
        environment="demo",
        postgres_host="demo-db",
        postgres_port=5432,
        postgres_db="dmf_demo",
        postgres_user="dmf_demo",
        postgres_password="synthetic",
    )
    url = endpoint(s)
    assert (url.database, url.username, url.host, url.port) == (
        "dmf_demo",
        "dmf_demo",
        "demo-db",
        5432,
    )
    for role in ("admin", "migrator"):
        with pytest.raises(ValueError):
            endpoint(s, role)
    with pytest.raises(ValueError):
        local_path(s)
    with pytest.raises(ValueError):
        postgres_engine(s, bootstrap=True)


@pytest.mark.parametrize("environment", ["test", "development"])
def test_local_endpoints_refuse_demo(environment):
    s = Settings(environment=environment, postgres_host="demo-db")
    with pytest.raises(ValueError, match="allowlist"):
        endpoint(s)
    with pytest.raises(ValueError, match="demo endpoint"):
        endpoint(Settings(environment="demo"))
