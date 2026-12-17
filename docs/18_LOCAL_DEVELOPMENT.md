# 18 — Local Development and Bootstrap Contract

The Phase 1 backend bootstrap runs locally with Docker Compose. See
[infrastructure setup](../infra/README.md) for the isolated smoke test and
runtime configuration.

## Prerequisites (proposed)

- Git, Docker Engine/Desktop + Compose, Python 3.12, Node.js current LTS, pnpm or npm (choose one package manager and lock), Android Studio/emulator or Android device.
- Local/hosted Supabase project for dev authentication, using test-only users. Configure **asymmetric ES256/RS256 signing keys** so JWKS verification works; default legacy HS256 projects may not expose public keys. Supabase local CLI stack is optional; if hosted, clearly document setup and don't commit credentials.
- Optional CUDA-enabled GPU for training; first deterministic fixture run needs none.

## Bootstrap sequence

Run from the repository root in PowerShell.

~~~powershell
.\scripts\setup.ps1
.\scripts\setup-db.ps1
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py
~~~

This starts PostgreSQL, authenticated Redis, private Garage storage, the
FastAPI probes, and the RQ worker. Later packages add application endpoints,
migrations and seed data. The Android scan integration will issue signed
upload URLs using a host the emulator can reach, typically `10.0.2.2` for
loopback services running on its host.

## Local fixture identities / assets

- One tenant `Demo Retail`, one store `Demo Store A`, 2–4 shelves, 10–20 demo SKUs and 3 test roles.
- Fixtures are generated using deterministic seed UUIDs and documented test user IDs. **Do not use real brand-owned photos in repo without permissions.**
- `fixture_good_full_shelf.jpg`: full coverage with one intentional planogram mismatch.
- `fixture_cropped.jpg`: incomplete shelf, must yield inconclusive.
- [Canonical manifest](../contracts/fixtures/seed_manifest.json) with exact JPEG
  hashes, dimensions, and expected API responses.
- Synthetic inventory snapshots explicitly marked `synthetic` and time-frozen in test runs to avoid accidental staleness.

## Smoke test protocol for the integrated demo

1. Confirm `/healthz`, `/readyz`, database migrations, private object bucket, and worker status.
2. Log in as associate; choose demo store/shelf.
3. Capture/submit the known fixture; check presigned upload/complete, status transition and overlay.
4. Log in as manager; confirm anomaly; in Phase 2 run agent and approve one task.
5. Retry approval with same idempotency key; assert same task.
6. Try approval as associate; assert denial.
7. Upload cropped fixture; assert no actionable high-confidence missing anomaly.
8. Inspect logs to ensure no token, signed URL or raw photo leaked.

## Debugging contract

Any failure report includes tool versions, current branch, environment label, commands run, failing request_id/scan_id, sanitized logs, expected vs observed result, and linked screenshot if UI. No credentials or user PII pasted into handoff notes.
## Phase 1 fixture walkthrough

Run from the repository root with uv 0.12.5, Python 3.12, Node 24 and npm 11.
Use Docker Desktop's Linux context on Windows if it is the active engine.

~~~powershell
$env:DOCKER_CONTEXT = 'desktop-linux'
uv sync --frozen --all-packages --extra dev
npm.cmd ci
uv run --frozen --all-packages --extra dev python scripts/check-phase1.py -s
uv run --frozen --all-packages --extra dev python scripts/check-phase1.py --demo
~~~

The demo command provisions a disposable PostgreSQL database, Garage bucket,
Redis instance and RQ worker. It starts the API on port 8000 and the test
issuer on port 8001 on loopback. Use the generated accounts in
`.phase1-local/accounts.json` locally. The script prints the Garage port.
When finished, run `New-Item -ItemType File .phase1-local/stop` from another
terminal. The command owns only its randomly named Compose project and
removes its disposable volumes and accounts.

For web, set the following in the terminal before building or starting the
development server.

~~~powershell
$env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8000'
$env:NEXT_PUBLIC_SUPABASE_URL = 'http://127.0.0.1:8001'
$env:NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY = 'local-test-issuer'
npm.cmd run build --workspace @shelfpilot/web
npm.cmd run start --workspace @shelfpilot/web
~~~

For Android, configure the SDK and connect a running emulator. Reverse the
following loopback ports. Replace the Garage port with the demo output.

~~~powershell
adb reverse tcp:8000 tcp:8000
adb reverse tcp:8001 tcp:8001
adb reverse tcp:8081 tcp:8081
adb reverse tcp:$garagePort tcp:$garagePort
adb push contracts/fixtures/fixture_good_full_shelf.jpg /sdcard/Download/
adb push contracts/fixtures/fixture_cropped.jpg /sdcard/Download/
$env:EXPO_PUBLIC_API_URL = 'http://127.0.0.1:8000'
$env:EXPO_PUBLIC_SUPABASE_URL = 'http://127.0.0.1:8001'
$env:EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY = 'local-test-issuer'
$env:NODE_OPTIONS = '--dns-result-order=ipv4first'
npm.cmd exec --workspace @shelfpilot/mobile -- expo prebuild --platform android --no-install
Push-Location apps/mobile/android
.\gradlew.bat --init-script ..\gradle-init.gradle :app:assembleDebug -PreactNativeArchitectures=x86_64
adb install -r app/build/outputs/apk/debug/app-debug.apk
Pop-Location
npm.cmd run start --workspace @shelfpilot/mobile
~~~

Open ShelfPilot from the emulator or press `a` in Metro. On Android, choose
Market Street and shelf A1. Upload each JPEG using
**Choose fixture JPEG**. Use **Open camera** for the separate fresh-photo
case. On web, sign in as the manager and open **Scans**. Assign the open work
in **Tasks** to the seeded associate UUID
`30000000-0000-4000-8000-000000000001`. Start and complete it from **My tasks**
on Android, then refresh the web overview.

The walkthrough uses the loopback issuer and generates separate signed demo
accounts for both roles. It does not read the repository's private dotenv
files. No hosted credentials are needed.

### Expo Go on a phone over Wi-Fi

Use the Expo Go version for SDK 58. On a trusted private Wi-Fi network, use
`ipconfig` to find the PC's Wi-Fi IPv4 address and start the demo with that
address. Stop any existing disposable demo first if you can discard its data.
The manager dashboard still uses the loopback URLs above.

~~~powershell
$env:DOCKER_CONTEXT = 'desktop-linux'
$env:SHELFPILOT_DEMO_LAN_IP = Read-Host 'PC Wi-Fi IPv4 address'
uv run --frozen --all-packages --extra dev python scripts/check-phase1.py --demo
~~~

In the Metro terminal, use the same address. Restart Metro if it was already
running so Expo picks up these settings.

~~~powershell
$demoLanIp = Read-Host 'PC Wi-Fi IPv4 address'
$env:EXPO_PUBLIC_API_URL = "http://${demoLanIp}:8000"
$env:EXPO_PUBLIC_SUPABASE_URL = "http://${demoLanIp}:8001"
$env:EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY = 'local-test-issuer'
npm.cmd run start:go --workspace @shelfpilot/mobile
~~~

Scan the QR code from Expo Go on the same network. If the phone cannot open
`http://<PC-IP>:8000/healthz` in its browser, check Windows Firewall and
whether the Wi-Fi isolates devices. The demo uses TCP 8000 and 8001, Metro
uses 8081, and the backend prints the assigned Garage port for photo uploads.
Only enable access on a trusted private network. Clear
`SHELFPILOT_DEMO_LAN_IP` before starting a loopback-only demo again.

For device verification, copy both repository originals from
`contracts/fixtures` into the phone’s Downloads folder. In A1, choose the
full JPEG and confirm the preview before uploading. Repeat with the crop.
Check the five detections and one candidate on the full scan, and the four
detections and incomplete-coverage message on the crop. Record the Android and
Expo Go patch versions. Compare stored scan digests with
`contracts/fixtures/seed_manifest.json`. Exercise cancel, a new camera photo,
camera permission recovery, pause or a failed transfer, and restart from a
saved draft. Save screenshots from the device after sign-in. On web, use
**Scans** to review both images and **Tasks** to assign the seeded A2 task.

For an existing local volume, manually provision the roles in
[`provision-roles.sql`](../infra/postgres/provision-roles.sql) with the
PostgreSQL administrator using `psql -X -U postgres -d shelfpilot` and values
in `SHELFPILOT_MIGRATION_PASSWORD` and `SHELFPILOT_WORKER_PASSWORD`. Then set
`MIGRATION_DATABASE_URL` to the migration account and run these commands.

~~~powershell
uv run --frozen --package shelfpilot-api alembic -c services/api/alembic.ini upgrade head
uv run --frozen --package shelfpilot-api python -m shelfpilot_api.seed --subjects .phase1-local/subjects.json
~~~

Use the app's restricted `DATABASE_URL` for FastAPI and the worker account
for the Compose worker's `WORKER_COMPOSE_DATABASE_URL`. Configure the private
Garage credentials using the existing bootstrap. Configure
`S3_PUBLIC_ENDPOINT` with an origin both clients can reach.
