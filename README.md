# Reseam Anddea

GitHub Actions project for applying the signed Anddea Reseam bundle to Android APKs.

## Current foundation

- Every workflow run downloads the **latest stable Reseam CLI** from the official [Reseam/reseam](https://github.com/Reseam/reseam) GitHub Releases API.
- The CLI binary is checked against the SHA-256 digest published by GitHub.
- Java 17 is installed automatically.
- The project uses the ready-made signed bundle from [anddea/revanced-patches](https://github.com/anddea/revanced-patches); it does not use Morphe CLI or convert legacy patch formats.
- The Anddea bundle and `patches.json` index are downloaded from the same Anddea release. Both assets are checked against GitHub's published SHA-256 digests.
- The signer's public key is read from Anddea's `patches.json` and compared with `manifest.pubkey` inside the downloaded bundle before Reseam is allowed to list its patches.

## Applications

The target apps are:
- YouTube
- YouTube Music

Separate APK acquisition and patch configurations for both apps will be added after the Anddea bundle is connected and inspected.

## Inspect Anddea patches

Open **Actions → Inspect Anddea Reseam bundle → Run workflow**.

- Leave the release input empty to use the latest Anddea release.
- Optionally enter a release tag to inspect a specific release.

The workflow downloads the bundle and index, verifies their digests and signer identity, then runs `reseam bundle list`.

## APK acquisition

Reseam Manager on Android can acquire the source app itself and patch it on-device. The CLI does not discover or download an app APK by itself: a GitHub Actions workflow must provide an APK/APKM/XAPK/APKS input. That downloader will be added separately, using a reliable app source and cache.

## Official sources

- [Reseam CLI](https://github.com/Reseam/reseam)
- [Reseam CLI documentation](https://reseam.app/docs/cli/)
- [Reseam Manager](https://reseam.app/download/)
- [Anddea patches](https://github.com/anddea/revanced-patches)
