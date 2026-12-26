# Inspect a transfer

After [demo setup](QUICK_START.md), run this PowerShell query. It reads the newest audit record without executing another migration.

```powershell
$base = 'http://127.0.0.1:28001/api/v1'
$latest = (Invoke-RestMethod "$base/overview").migration
$latest.counts | ConvertTo-Json
Invoke-RestMethod "$base/migrations/$($latest.run_id)/issues"
```

Follow [migrate](../src/data_migration_framework/migration/manager.py) and the [ETL guide](ETL_GUIDE.md). The clean example inserts 100 customers, 150 accounts and 400 transactions. The CLI [run command](../README.md#run-the-migration) appends a history entry on each explicit execution.
