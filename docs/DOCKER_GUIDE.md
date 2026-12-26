# Running the Docker demo

Follow [Quick start](QUICK_START.md) for the commands. An image is the packaged filesystem and startup configuration. Containers are individual processes launched from that image with their own writable layers. Compose describes how those processes, volumes and networks fit together.

## Image construction

[Dockerfile](../Dockerfile) starts from python:3.13-slim-bookworm. The builder copies uv 0.13.15 from the official Astral image. The first dependency layer uses uv sync --locked --no-dev --no-install-project. Editing Python files leaves that layer reusable. A second locked sync installs the package editable to keep its source-relative paths under /app. BuildKit caches downloads outside the final image. The runtime receives the Linux environment, source, mapping, migrations, scripts and nine features. The parser is a direct runtime dependency. pytest and Chromium stay outside.

[.dockerignore](../.dockerignore) denies the context by default. Only named build inputs and selected code extensions are allowed. Never put secrets in those inputs. The runtime logs unbuffered as desk (UID 10001). The measured local image was 789,508,176 bytes with Python 3.13.18. Base tags and upstream layers can change. Locked application packages alone do not ensure byte-identical images.

## Service order and boundaries

The default local Compose file keeps development on 5433 and disposable tests on 5434. [Demo Compose](../compose.demo.yml) creates project dmf-demo on its own bridge desk. Use the explicit template to avoid loading local .env. Leave COMPOSE_PROJECT_NAME unset for the standard names.

1. keys writes three random secrets once to keys and runtime volumes. No password is supplied at build time. Keep these volumes with pg. Losing a key prevents login and requires recovery from a matching backup.
2. demo-db uses postgres:17 and POSTGRES_PASSWORD_FILE=/keys/admin. POSTGRES_USER is dmf_demo_admin. TCP pg_isready gates provisioning. PostgreSQL has no published host port.
3. provision verifies the administrator and ownership, provisions dmf_demo_migrator and dmf_demo and applies Alembic. The frozen revisions select grants using the database name. Only inside this new cluster, POSTGRES_DB starts as dmf_dev and a NOLOGIN group of that name receives grants inherited by dmf_demo. The provisioner renames the database to dmf_demo after upgrade. On repeat startup it checks metadata and revision without recreating the database. A future revision needs explicit upgrade planning.
4. api mounts runtime read-only plus source and reports. The restricted login checks identity, revision and table access before listening. The API health check reads source and target populations. DEMO_READ_ONLY defaults to 1 and maps to DMF_READ_ONLY. Only 0 enables POST. The database role retains its normal restricted grants in both modes.
5. dashboard sets DMF_ENVIRONMENT=demo and calls http://api:8001 through service DNS. It mounts no credentials. Its health check probes both services. The browser uses 127.0.0.1:28501 mapped to container port 8501 and 127.0.0.1:28001 mapped to 8001. Only containers listen on wildcard addresses. The bridge allows outbound traffic.

## Inspect and recover

```powershell
$demo = @('--env-file', '.env.demo.example', '-f', 'compose.demo.yml')
docker compose @demo config --quiet
docker compose @demo ps -a
docker compose @demo logs --tail 30 provision api dashboard
docker compose @demo exec -T api id
Invoke-RestMethod http://127.0.0.1:28001/api/v1/health
docker compose @demo stop
```

Completed keys and provision containers should exit zero. Check port owners and image availability if startup stalls. Inspect role or schema failures before retrying. Avoid printing environment dumps. A partial seed is preserved. Inspect history before using the UI to complete missing steps. The seed command expects a single clean sample and refuses to replace other data. Reports provides six real downloads. Missing BDD results are normal because local XML is excluded. Swagger needs external assets.

Stop keeps containers. Compose down without volume removal discards containers and the network while retaining named data. Avoid volume removal on retained projects. Only disposable CI projects perform destructive cleanup. Never use global prune.
