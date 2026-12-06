# HackPulse mobile checks

## Completed

- Inspected the live site and repository: Vite + React frontend, FastAPI backend, same-origin `/api` for the deployed website, and backend PostgreSQL/Supabase integration.
- Inspected the live PWA manifest, root service worker, HTTPS origin, and existing 192x192 and 512x512 icons. The site already has core PWA support.
- Generated the Android Bubblewrap TWA source project from the live manifest. It uses package ID `com.hackpulse.app`, portrait-primary orientation, standalone display, HackPulse branding colors, and the existing icon.
- Installed JDK 17 and Android SDK command-line tools. `npx bubblewrap doctor` passed.
- Generated the Capacitor iOS scaffold with app ID `com.hackpulse.app` and app name `HackPulse`.
- Frontend production build: `npm run build` - passed with Vite 6.4.6 (1,588 modules).
- After poster performance changes, frontend production build: `npm run build` - passed with Vite 6.4.6 (1,588 modules).
- Backend syntax check: `python -m py_compile backend/app/main.py` - passed.
- Android debug build: Gradle `assembleDebug` - passed. `HackPulse-Android-debug.apk` is 5,147,057 bytes and `apksigner verify` passed with the Android Debug certificate. It has not been installed on a device and is not a release APK.
- Mobile-mode frontend build: `npm run build:web` - passed with Vite 6.4.6 (1,588 modules).
- Capacitor sync: `npm run sync:ios` - passed; mobile web assets copied into the Xcode project.
- `npm audit --omit=dev` reported zero production dependency advisories for the inspected package roots. Development-tooling advisories remain; no automatic audit fix was applied.
- No Android release keystore was created and no release APK was built.

## Not verified

- Android release build and device installation are not complete. The debug APK is for local sideload testing only. A release signing key and Digital Asset Links setup are still needed.
- The live `/.well-known/assetlinks.json` does not currently serve Digital Asset Links JSON. Trusted fullscreen TWA behavior requires the exact release-certificate fingerprint to be published there.
- iOS Xcode build, simulator/device install, IPA signing, and native runtime cannot be checked on this Windows host; macOS and Xcode are required.
- No physical Android or iOS device was connected, so native-device runtime behavior was not tested.

## Security

- No Android release keystore, signing password, Apple credential, or Supabase service-role key was added to the repository.
- Native runtimes and release signatures remain unverified until built on their required platform with owner-controlled signing.
