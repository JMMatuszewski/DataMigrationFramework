# Quick start

Run PowerShell from the checkout root. Use Docker Desktop in Linux container mode. Keep the two workflows separate. For a fresh local Python installation follow [Windows setup](../README.md#windows-setup) and [role provisioning](../README.md#postgresql-17) first.

## Existing local installation

```powershell
docker compose up -d --wait postgres
uv run python run.py --read-only
```

In another terminal open both interfaces.

```powershell
Start-Process http://127.0.0.1:8501
Start-Process http://127.0.0.1:8001/docs
```

Press Ctrl+C in the launcher terminal to stop both children. To intentionally enable changes to development data, start again with the following commands.

```powershell
docker compose up -d --wait postgres
uv run python run.py
```

Press Ctrl+C before stopping the database.

```powershell
docker compose stop postgres
```

## Fresh container demonstration

No local Python or development .env is required. With free ports 28001 and 28501, build and start the dedicated project. The explicit seed step creates synthetic rows, a migration and a report only on an empty demo. Stop on any error and inspect [diagnostics](DOCKER_GUIDE.md). Switch back to read-only even if seeding fails.

```powershell
$demo = @('--env-file', '.env.demo.example', '-f', 'compose.demo.yml')
docker compose @demo config --quiet
docker compose @demo build
$env:DEMO_READ_ONLY = '0'
docker compose @demo up -d --wait --wait-timeout 150
docker compose @demo exec -T api python scripts/smoke.py seed
$env:DEMO_READ_ONLY = '1'
docker compose @demo up -d --wait --wait-timeout 150
docker compose @demo exec -T api python scripts/smoke.py verify
```

Omit seed and verify to explore an empty database. In writable mode use Data Generator, Migration and Validation in sequence. Confirm replacement only if you intend to change the source.

## Read-only startup

For an existing built demo use these commands. On first startup without seeding the source will be missing by design.

```powershell
$demo = @('--env-file', '.env.demo.example', '-f', 'compose.demo.yml')
$env:DEMO_READ_ONLY = '1'
docker compose @demo up -d --wait --wait-timeout 150
Start-Process http://127.0.0.1:28501
Start-Process http://127.0.0.1:28001/docs
```

Stop after requests finish. This keeps all named volumes.

```powershell
docker compose @demo stop
```
