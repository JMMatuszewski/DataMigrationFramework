# Retrieve reconciliation evidence

With the [seeded demo](QUICK_START.md) running, use PowerShell to inspect the persisted report and download its financial table.

```powershell
$base = 'http://127.0.0.1:28001/api/v1'
$id = (Invoke-RestMethod "$base/overview").reconciliation.reconciliation_id
(Invoke-RestMethod "$base/reconciliations/$id").checks
Invoke-RestMethod "$base/reports/$id/files"
Invoke-RestMethod "$base/reports/$id/files/financial.csv"
```

[reconcile](../src/data_migration_framework/reconciliation/service.py) recomputes expectations independently. Compare within each currency and metric. Follow [the worked explanation](RECONCILIATION_GUIDE.md) to interpret current evidence and historical limitations.
