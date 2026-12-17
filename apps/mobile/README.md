# Mobile application

The Android Expo client signs into the local demo, captures or selects a shelf
JPEG, uploads it privately, and shows fixture evidence and assigned work.

To open the app on a phone, connect it to the same Wi-Fi as the PC, run this
from the repository root, and scan the QR code in Expo Go for SDK 58.

```powershell
npm.cmd run start:go --workspace @shelfpilot/mobile
```

The QR code serves the app bundle. For sign-in and uploads on a physical
phone, follow the [Wi-Fi demo setup](../../docs/18_LOCAL_DEVELOPMENT.md#expo-go-on-a-phone-over-wi-fi).

For the fixture run, save the two original JPEGs from `contracts/fixtures` to
Downloads and open **Scan → A1 → Choose fixture JPEG**. The app uses the SDK 58
FileSystem picker and its selected-file grant to stage a private draft. It checks
the JPEG signature and the 8 MiB limit. Review the photo before uploading.
The draft retains the scan ID on retry or restart. If the preview file has
gone missing after upload began, choose the same original JPEG to resume.

Run `npm.cmd run test:unit --workspace @shelfpilot/mobile` to check the fixture
bytes and draft replacement in a simulated file and metadata store.

Use the [local walkthrough](../../docs/18_LOCAL_DEVELOPMENT.md#phase-1-fixture-walkthrough)
for emulator port mapping, the development build and fixture selection.
If the generated Android project came from SDK 55, regenerate it for SDK 58
before building a new development APK.
