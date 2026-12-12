# Background worker

The local Compose stack starts an RQ worker for the `scans` queue.
It uses JSON job serialization and an authenticated, private Redis connection.
The [bootstrap smoke test](../../infra/README.md#phase-1-bootstrap) exercises
the worker with a small arithmetic job. Scan processing and the bounded
investigator are assigned to later work packages.
