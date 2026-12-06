# HackPulse mobile build instructions

## What is included

- `Android/` contains Bubblewrap tooling for a Trusted Web Activity (TWA).
- `iOS/Native-iOS-Project/` contains the Capacitor iOS wrapper and Xcode project.
- `frontend/` remains the website source and Vercel deployment. Mobile builds use the same existing website UI and live backend.

## iOS (Mac required)

Install Node.js 24 or later and Xcode on macOS. In `HackPulse-Mobile/iOS/Native-iOS-Project`:

```sh
npm install
npm run sync:ios
npm run open:ios
```

Choose the App target in Xcode, set the bundle signing team, then run on a simulator or device. An App Store/TestFlight build requires an Apple Developer account, valid signing identity, and provisioning profile. This repository intentionally contains no signing credentials.

## Android TWA

The generated Bubblewrap source project is in `Android/project/`. It targets `https://hackpulse-beta-five-76.vercel.app/` with package ID `com.hackpulse.app`, portrait orientation, standalone display, and the existing HackPulse icon. This machine now has JDK 17 and Android command-line tools installed, and `npx bubblewrap doctor` passes.

To build on this machine, open a terminal in `Android/` and use:

```sh
npm install
npx bubblewrap build --manifest=project
```

The `twa-manifest.json` already has the required app ID, name, origin, portrait orientation, colors, and icon URL. Bubblewrap needs a release signing key to produce a distributable APK. The scaffold has no keystore yet, and no APK has been built. Choose and back up the release key securely before building; never commit it or share its passwords. If you already have a release key for this package, keep using it so future app updates remain installable over prior releases.

For a local install-only test, a debug-signed APK is available at `Android/HackPulse-Android-debug.apk`. It is not suitable for Play Store or public release and does not verify the TWA domain association.

If you create a new keystore with Bubblewrap, protect it and its passwords in a secure local backup. Then build using:

```sh
npx bubblewrap build --manifest=project
```

Bubblewrap may ask to install Android Build Tools and accept the Android SDK license terms. Complete the SDK setup locally in Android Studio or the SDK Manager before building.

TWA fullscreen verification additionally requires a Digital Asset Links file at `https://hackpulse-beta-five-76.vercel.app/.well-known/assetlinks.json`. It must contain the package ID and SHA-256 fingerprint of the exact release certificate. Publish it to the website only after the release key is chosen. Until it is valid and deployed, Android may show browser UI. Never put the private key in the website or Git repository.

The final release APK is not currently produced by this checked-out project. The release signing key and matching production Digital Asset Links fingerprint are not configured.

## Website deployment

The mobile additions are compatible with the existing Vercel frontend build. Deploy the existing `frontend` and backend services using the same deployment setup already in use. Do not add private keys or service-role credentials to frontend variables. The native wrappers point to the current HTTPS site; updates to website UI continue through its normal Vercel deployment.
