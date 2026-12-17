# Phase 1 Android recovery and manager verification

## Findings and acceptance

| Priority | Acceptance | Result |
| --- | --- | --- |
| P0 | Reproduce the picker failure and compare the original picker, SDK 58 picker and camera on the same physical phone | **Passed on Moto G67 Power 5G, Android 16, Expo Go 58.0.7.** The original DocumentPicker returned a `file:` URI. `bytes()` rejected it with `Missing READ permission` and the scan count stayed at zero. The SDK 58 FileSystem picker staged the full original. Cancel returned to the shelf, an invalid JPEG showed inline recovery, and the camera capture uploaded with `UNSUPPORTED_FIXTURE`. A separate Android permission denial displayed retry guidance beside Open camera. |
| P1 | Enforce the JPEG limit before preview, preserve exact bytes and keep an existing draft on replacement failure | **Passed in mobile unit tests.** Both fixture files staged with the original byte sequences and SHA-256 digests. A file over 8 MiB was rejected after a bounded read. An injected metadata-save failure retained the previous draft and cleaned up the staged replacement. |
| P1 | Interrupt and restart with one logical scan ID | **Passed on-device.** Removing the USB tunnel for the object-store port left the full scan at CREATED. After reconnecting it and force-stopping and reopening Expo Go, the preview restored and Retry upload advanced the same scan ID to ANALYZED with the same digest. The explicit Pause control was verified in a simulated transport. |
| P1 | Show findings when private photo access fails | **Passed in Edge.** The test intercepted the image-access request, kept the five text detections and findings visible, and reopened the photo with keyboard retry. Space toggled five boxes while keeping the numbered list available. |
| P1 | Scope, validate and save assignments | **Passed in Edge.** Inactive membership could not open a manager store. Invalid assignee and a server version conflict kept focus and the draft on the task row. The pending save accepted one submission. |
| P1 | Complete seeded A2 Still Water work and see persisted status | **Passed on the phone and in Edge.** The manager assigned the seed task on web. The associate started and completed it in Expo Go. Edge checked Tasks and reloaded Overview to confirm completion. Inventory stayed at 12 snapshots, 192 on hand and 24 reserved. |
| P2 | Keep store context, filter, pagination and focus through evidence review | **Passed in Edge.** The active scan view remained selected. Back returned to the invoking row on page two with the ANALYZED filter selected. The 390 px viewport fit the photo and findings and disabled the reveal under reduced motion. |
| P2 | Android accessibility and motion | **Partially verified on the phone.** System Back returned from evidence to the shelves. At 1.3× font scale and animator duration set to 0, the photo, box toggle and completed task status remained usable. TalkBack opened its first-run onboarding. Spoken in-app announcements and full TalkBack traversal still need a device with onboarding completed. |

The compatibility report concerns Expo Go’s Android DocumentPicker cache path. The installed SDK also treats picker-opening failures as cancellation in the options overload. Once the picker returns a file, ShelfPilot can distinguish staging errors and show inline recovery. A provider that cannot supply a readable file handle can still fail to stage. [Expo issue #54988](https://github.com/expo/expo/issues/54988) · [SDK 58 FileSystem documentation](https://docs.expo.dev/versions/v58.0.0/sdk/filesystem/)

## Sanitized scan results

The fixture uploads below came from the physical phone through the SDK 58 picker and signed PUT. The service validated the original bytes before analysis. The SHA-256 digests for the two JPEGs matched the manifest on the PC, the phone and the server. The third input was the new camera capture. Its image stays out of the evidence folder.

| Photo | Stored bytes | Stored SHA-256 | Result |
| --- | ---: | --- | --- |
| Full fixture | 35724 | `6baf6e5734550609651e2d9c88441b1d68ee33041bc84e2c284db856001812a7` | ANALYZED, coverage complete, 5 detections, 1 candidate. Slot A showed 2 visible / 4 expected. |
| Cropped fixture | 27456 | `71fc0abd0ef96ad3036eed637679d4ee643521e0615d05d970e37b5ce6273153` | ANALYZED, INCOMPLETE_COVERAGE, 4 detections, 0 candidates. |
| Camera capture | 1412288 | — | ANALYZED, UNSUPPORTED_FIXTURE, 0 detections, 0 candidates. |

The full fixture kept scan ID `b6bd16d8-447b-410c-9654-49269c23e911` across the interrupted PUT, app restart and retry. Crop scan ID was `f70ea07f-a4ff-45da-b896-94ddb7caa7d7`. The phone test ended its scan run with three analyzed scans. Cancel and the invalid JPEG created no scans.

## Screenshots

- [Manager evidence at 1366 × 900](web-full-fixture.png), [390 px with reduced motion and keyboard focus](web-narrow-full-fixture.png), and [cropped evidence](web-incomplete-coverage.png)
- [Invalid assignee](web-assignment-error.png), [saved assignment](web-assignment.png), and [persisted task completion](web-task-completed.png)
- [Store overview after reload](web-overview-completed.png) and [narrow sign-in](web-narrow-sign-in.png)
- [Original Expo Go error](android-original-picker-read-error.png), [shelf capture choices](android-shelf-selection.png), [full JPEG preview](android-full-preview.png), and [interrupted transfer recovery](android-upload-recovery.png)
- [Invalid JPEG recovery](android-invalid-file.png), [full fixture result](android-full-fixture.png), and [crop at 1.3× font scale with animations disabled](android-cropped-large-type.png)
- [Camera permission recovery](android-camera-denied.png)
- [Task in progress on the phone](android-task-in-progress.png) and [confirmed completion](android-task-completed.png)

## Reproduction

Run from the repository root with Node 24, Expo SDK 58.1.4 and Python 3.12. Start the [disposable walkthrough](../../../18_LOCAL_DEVELOPMENT.md#phase-1-fixture-walkthrough) first for browser tests and set the documented `NEXT_PUBLIC_*` variables before the production build.

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run test:unit
npm.cmd run test:unit --workspace @shelfpilot/mobile
npm.cmd exec --workspace @shelfpilot/mobile -- expo install --check
npm.cmd exec --workspace @shelfpilot/mobile -- expo export --platform android --output-dir ../../.phase1-local/recovery-expo-export
npm.cmd run build --workspace @shelfpilot/web
$env:DOCKER_CONTEXT = 'desktop-linux'
$env:SHELFPILOT_SKIP_DOTENV = '1'
uv run --frozen --all-packages --extra dev python scripts/check-phase1.py -s
```

TypeScript, ESLint, the SDK dependency check, Android bundle export and production web build passed. The shared client and mobile suites passed 2 and 3 tests. Disposable Phase 1 integration passed 3 tests. To repeat the browser runs on a fresh demo with the production manager site serving localhost port 3000:

```powershell
uv run --frozen --all-packages --extra dev python scripts/phase1-smoke.py upload
$env:SHELFPILOT_EVIDENCE = Join-Path $PWD 'docs/handoffs/agent-b/phase1-recovery-evidence'
npm.cmd run test:e2e --workspace @shelfpilot/web
uv run --frozen --all-packages --extra dev python scripts/phase1-smoke.py finish-task
$env:SHELFPILOT_COMPLETED = '1'
npm.cmd run test:e2e --workspace @shelfpilot/web
```

Each Edge run passed 2 tests, including the reruns with physical phone scans and task completion. For a USB run, start the disposable demo on loopback and use the Garage port it prints. Forward these ports before opening the current Expo Go project.

```powershell
$garagePort = Read-Host 'Garage port from the walkthrough'
foreach ($port in @(8000, 8001, 8081, $garagePort)) { adb reverse "tcp:$port" "tcp:$port" }
$env:EXPO_PUBLIC_API_URL = 'http://127.0.0.1:8000'
$env:EXPO_PUBLIC_SUPABASE_URL = 'http://127.0.0.1:8001'
$env:EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY = 'local-test-issuer'
npm.cmd exec --workspace @shelfpilot/mobile -- expo start --go --localhost --port 8081
```

On the phone, use Storage → Download if the Downloads shortcut omits files copied by USB. Follow the same scan and task sequence from the [Expo Go walkthrough](../../../18_LOCAL_DEVELOPMENT.md#expo-go-on-a-phone-over-wi-fi). For the interruption test, remove only the Garage reverse rule before tapping Upload photo. Reapply it after the inline retry appears, then restart Expo Go and retry from the saved preview.

The implementation touched the Android screen, private upload and draft logic, mobile test runner, manager page and styles, Playwright tests and the client usage and design docs. The public OpenAPI and generated client hashes match the previous handoff. No migration or new product dependency was added. Existing planning and runtime edits were preserved. Independent Gate B acceptance remains open.
