# DataMigrationFramework 1.0.0 - draft

Trace synthetic banking records from a permissive SQLite source to a constrained PostgreSQL target. Inspect rejected records, retry without overwriting conflicting values and compare the result against independently derived expectations. Review exact financial differences by currency and download six report files.

Start with the [Docker demonstration](QUICK_START.md#fresh-container-demonstration) or [native Windows setup](../README.md#windows-setup). Explore the dashboard and REST API on loopback. Use synthetic data only. Synchronous execution, current-state comparisons and the absence of authentication limit this project to a trusted local operator.

The preceding hosted build passed all 125 cases and both CI jobs. See [candidate evidence](PHASE_VIII.md) for local results. At commit time hosted verification awaits the private push. The public release date remains undecided.

This [MIT-licensed](../LICENSE) learning project used [AI-assisted development](AI_WORKFLOW.md) with owner-directed requirements and review. Dependencies retain their own licenses.
