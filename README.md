# Reseam Anddea

GitHub Actions project for applying the signed Anddea Reseam bundle to Android APKs.

## Build

- Downloads the latest stable Reseam CLI and latest signed Anddea bundle.
- Acquires YouTube and YouTube Music APKs from APKMirror, tests real patch compatibility, and caches valid stock APKs.
- Builds **arm64-v8a only** (one Android ABI), using the configured signing key.
- Uploads each successful build as an Actions artifact and publishes available outputs to the rolling [Latest Anddea builds release](https://github.com/ausypher/reseam-anddea/releases/tag/latest).

Run it from **Actions → Build Anddea YouTube apps → Run workflow**. Choose YouTube, YouTube Music, or both, then select the base preset: `recommended`, `all`, or `none`.

## Choose your patches

Edit [config/patches.json](config/patches.json). You can set separate lists for YouTube and YouTube Music:

- `enable`: patches to add to the selected preset.
- `disable`: patches to remove from the selected preset.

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

- The output is an `.apks` archive. This can contain the base APK plus required split APKs; it is not two processor architectures. The build is restricted to `arm64-v8a`.
- Keep the same PKCS#12 signing key for future updates, otherwise Android may refuse to install an update over the existing patched app.
- GitHub Actions artifacts expire after 14 days; the rolling Release is the persistent download location.

## Official sources

- [Reseam CLI](https://github.com/Reseam/reseam)
- [Reseam CLI patch documentation](https://reseam.app/docs/cli/patch/)
- [Reseam Manager](https://reseam.app/download/)
- [Anddea patches](https://github.com/anddea/revanced-patches)
