# Reseam Anddea

<p align="center"><img src="assets/reseam-anddea-banner.svg" alt="Reseam Anddea" width="100%"></p>

<p align="center">
<a href="https://github.com/ausypher/reseam-anddea/actions"><img src="https://img.shields.io/github/actions/workflow/status/ausypher/reseam-anddea/build-anddea.yml?branch=main&label=build&logo=githubactions" alt="Build status"></a>
<a href="https://github.com/ausypher/reseam-anddea/releases"><img src="https://img.shields.io/github/v/release/ausypher/reseam-anddea?display_name=tag&label=latest%20release" alt="Latest release"></a>
<a href="https://img.shields.io/badge/patches-Anddea-blueviolet" alt="Anddea patches"></a>
<a href="https://img.shields.io/badge/engine-Reseam-3978c6" alt="Reseam CLI"></a>
</p>

<p align="center"><a href="README.md">🇬🇧 English</a> · <a href="README_RU.md">🇷🇺 Русский</a></p>

Build **YouTube** and **YouTube Music** with [Reseam CLI](https://github.com/Reseam/reseam) and [Anddea patches](https://github.com/anddea/revanced-patches). GitHub Actions downloads the source APK, applies patches, signs the result, and publishes it.

## Build

1. Open **Actions** → **Build Anddea YouTube apps** → **Run workflow**.
2. Select the app: **both**, **youtube**, or **music**.
3. Select a preset: **recommended**, **all**, or **none**.
4. Start the workflow and download the APK from its artifacts or release.

## Patch configuration

Edit [config/patches.json](config/patches.json). The `youtube` and `music` sections are configured independently.

| Field | Purpose |
| --- | --- |
| `version` | Pins the source APK version. If omitted, the builder searches for a compatible version. |
| `abis` | Target CPU architectures. Passed to Reseam as ordered, repeatable `--abi` arguments. |
| `enable` | Adds patches on top of the selected preset. |
| `disable` | Excludes patches from the selected preset. |
| `options` | Sets values for options exposed by individual patches. |

### Preset

The preset is selected when starting the workflow; it is not a field in `patches.json`.

- `recommended` — Reseam's recommended patch set.
- `all` — all available patches.
- `none` — start with no patches.

The `enable` and `disable` lists then add or remove individual patches.

### ABI values

Supported values:

- `arm64-v8a` — 64-bit ARM.
- `armeabi-v7a` — 32-bit ARM.
- `armeabi` — ARM.
- `x86_64` — 64-bit x86.
- `x86` — 32-bit x86.
- `[]` — no ABI filter.

Order matters. For example, `["arm64-v8a", "armeabi-v7a"]` prefers 64-bit ARM. APK acquisition uses the first ABI to select a download variant; Reseam receives the full list.

### Patch options

Each patch defines its own options. The JSON key must be the full option reference, and the value must be a **string**. Reseam receives each entry as `--option "REFERENCE=VALUE"`.

Example:

~~~json
{
  "options": {
    "rvx-patches/app.morphe.patches.youtube.layout.branding.customBrandingPatch.appIcon": "mmt",
    "rvx-patches/app.morphe.patches.youtube.layout.translations.translationsPatch.selectedStringResources": "ru"
  }
}
~~~

The available keys and accepted values depend on the selected patch bundle. Use the **Inspect Anddea Reseam bundle** workflow to find patch names and option references. Common option values may be text, numbers, booleans, or comma-separated/list values as defined by the patch.

### Example app configuration

~~~json
{
  "youtube": {
    "version": "21.39.525",
    "abis": ["arm64-v8a"],
    "enable": ["Translations for YouTube"],
    "disable": [],
    "options": {
      "rvx-patches/app.morphe.patches.youtube.layout.translations.translationsPatch.selectedStringResources": "ru"
    }
  },
  "music": {
    "abis": ["arm64-v8a"],
    "enable": ["Translations for YouTube Music"],
    "disable": [],
    "options": {}
  }
}
~~~

## Reseam CLI: `reseam patch`

Reseam's `patch` command applies signed patch bundles to an app and signs the result. See the [official CLI documentation](https://reseam.app/docs/cli/patch/).

```bash
reseam patch <APK> --bundle <path> --trust <public-key> [options]
```

The input can be an APK, APKM, XAPK, or APKS archive. Extra split APKs can be supplied with `--split`.

### All command arguments

| **Flag** | **Description** |
| --- | --- |
| `<APK>` | The APK, APKM, XAPK, or APKS to patch. |
| `--bundle <path>` | A bundle to load; repeatable, required. |
| `--trust <key>` | A signer to accept; repeatable. |
| `--split <path>` | An extra split APK; repeatable. |
| `--preset <preset>` | `recommended` (default), `all`, or `none`. |
| `--enable <patch>`, `--disable <patch>` | Add or remove a patch; repeatable. |
| `--option <patch>.<key>=<value>` | Set an option; repeatable. |
| `--ignore-versions` | Run patches on app versions they weren't made for. |
| `--output <file>` | Output file: an APK for a single APK, or an `.apks` file for any input. |
| `--output-dir <dir>` | Output folder. |
| `--key <pk8>`, `--cert <der>` | Signing key and certificate, together. |
| `--keystore <file>` | Sign with the first key in a PKCS#12 keystore. |
| `--keystore-password <password>` | The keystore's password; also read from `RESEAM_KEYSTORE_PASSWORD`. |
| `--abi <abi>` | Build for a phone with this ABI, keeping only the native libraries it loads; repeatable, in the phone's order. |
| `--mount` | Build for mounting over the installed app; leaves out patches that edit the manifest, or native code the app loads from extracted libraries. |
| `--leave-out-failed` | Write the output without failed patches and the patches that need them. |
| `--trace` | Test build: log each place a patch changed the app's code when the app runs it. |
| `--dry-run` | Check the bundles, selection, and options, without patching or writing. |

Patch names can be given by display name, patch ID, or full reference `<bundle>/<id>`.

### APK vs APKS in this project

Reseam can output an **APKS** archive containing APK files, for example when working with split packages. This project explicitly sets `--output` to a single **.apk** file instead. The result is a regular APK that can be installed and updated through **Obtainium**, without requiring an APKS installer.

The workflow currently passes `--bundle`, `--trust`, `--preset`, `--keystore`, and `--output` automatically. It builds repeatable `--abi`, `--enable`, `--disable`, and `--option` arguments from `config/patches.json`. The remaining CLI arguments are documented for reference and are not currently exposed as workflow settings.

## Output

Each successful build produces a signed, single-file **.apk**. Actions artifacts are kept for 14 days; published APKs are available in [GitHub Releases](https://github.com/ausypher/reseam-anddea/releases).

Keep the same signing key between builds to allow installing updates over an existing app.

## Thanks

- [Reseam](https://github.com/Reseam/reseam) — patching CLI.
- [Anddea](https://github.com/anddea/revanced-patches) — patch collection.
- [Vantage](https://github.com/pmaxhogan/vantage) — thanks for the APK acquisition approach.
