# Reseam Anddea

GitHub Actions project for applying the signed Anddea Reseam bundle to Android APKs.

## Build

- Downloads the latest stable Reseam CLI and the latest published signed Anddea bundle (dev or stable).
- Acquires YouTube and YouTube Music APKs from APKMirror, tests real patch compatibility, and caches valid stock APKs.
- Builds for the ABI list configured separately for YouTube and YouTube Music, using the configured signing key. YouTube uses the exact `version` pinned in `config/patches.json`; it will fail instead of silently choosing another version.
- Uploads each successful build as an Actions artifact and publishes a timestamped release. The release channel is detected from the Anddea patch tag: `dev-*` releases are marked as pre-releases, while `stable-*` releases are regular releases. The rolling [Latest Anddea builds release](https://github.com/ausypher/reseam-anddea/releases/tag/latest) is also updated for compatibility; older timestamped releases remain available.

Run it from **Actions → Build Anddea YouTube apps → Run workflow**. Choose YouTube, YouTube Music, or both, then select the base preset: `recommended`, `all`, or `none`.

## Choose architectures

Edit the `abis` array for each app in [config/patches.json](config/patches.json). The array is passed to Reseam as repeatable `--abi` flags, in the order listed:

- `["arm64-v8a"]` — 64-bit ARM only (recommended for most modern Android phones).
- `["arm64-v8a", "armeabi-v7a"]` — prefer 64-bit ARM, fall back to 32-bit ARM if the input contains it.
- `["armeabi-v7a"]` — 32-bit ARM.
- `[]` — omit `--abi` and keep all ABIs available in the downloaded APK variant.

Reseam documents `--abi` as repeatable and says the order must match the phone's ABI preference list. The device list can be checked with `adb shell getprop ro.product.cpu.abilist`. Native-code patches can edit `arm64-v8a` and `armeabi-v7a`; native-code patches may fail for other ABIs such as `x86_64`. APKMirror variant acquisition uses the first configured ABI, or its universal/multi-ABI variants when the list is empty.

## Choose your patches

Edit [config/patches.json](config/patches.json). You can set separate lists for YouTube and YouTube Music:

- `version`: optional exact APK version to build. If set, the workflow will not fall back to any other version.
- `enable`: patches to add to the selected preset.
- `disable`: patches to remove from the selected preset.
- `options`: Reseam options keyed by the full `<bundle>/<patch-id>.<option-key>` reference, e.g. `rvx-patches/app.morphe.patches.youtube.layout.translations.translationsPatch.selectedTranslations`.

Use the exact patch display name, ID, or full reference shown by the **Inspect Anddea Reseam bundle** workflow. Example:

```json
{
  "youtube": {
    "enable": ["Hide player flyout"],
    "disable": ["Shorts"]
  },
  "music": {
    "enable": [],
    "disable": []
  }
}
```

The example names are illustrative; verify exact names/IDs in the current bundle inspection output before using them. Changes to this file take effect on the next build.

## Important

- The output is a single signed `.apk` file. The workflow accepts single-file stock APK inputs and skips split packages (APKM/XAPK) rather than publishing an `.apks` archive. The build is restricted to `arm64-v8a`.
- Keep the same PKCS#12 signing key for future updates, otherwise Android may refuse to install an update over the existing patched app.
- GitHub Actions artifacts expire after 14 days. Timestamped Releases preserve build history; the rolling `latest` Release always points to the most recent successful publication.

## Official sources

- [Reseam CLI](https://github.com/Reseam/reseam)
- [Reseam CLI patch documentation](https://reseam.app/docs/cli/patch/)
- [Reseam Manager](https://reseam.app/download/)
- [Anddea patches](https://github.com/anddea/revanced-patches)
