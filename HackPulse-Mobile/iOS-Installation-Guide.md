# Install HackPulse on iPhone or iPad

HackPulse can be added from Safari as a web app without installing a separate App Store app.

1. Open [HackPulse](https://hackpulse-beta-five-76.vercel.app/) in **Safari**.
2. Tap **Share**.
3. Choose **Add to Home Screen**. If shown, keep **Open as Web App** enabled.
4. Tap **Add**, then launch HackPulse from its new Home Screen icon.

This uses the live HTTPS website, so it needs an internet connection for current events, sign-in, and other server data. The web app uses the existing HackPulse PWA icon and standalone metadata.

## Native iOS project

The Capacitor Xcode project is in `Native-iOS-Project/ios`. It must be opened and built on a Mac with Xcode. From that directory:

```sh
npm install
npm run sync:ios
npm run open:ios
```

In Xcode, select the App target, set your own development team and bundle signing settings, then run on a simulator or registered device. Distribution requires an Apple Developer account and Apple's signing/provisioning process. Do not share account passwords or signing certificates in chat or commit them to Git.

The native wrapper loads the live HackPulse API over HTTPS. A development API must allow the Capacitor origin (`capacitor://localhost`) if you point the app at a different backend.

An IPA has not been built or signed here: this project environment is Windows and does not include macOS or Xcode.
