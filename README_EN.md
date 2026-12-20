# Reseam Anddea

<p align="center"><img src="assets/reseam-anddea-banner.svg" alt="Reseam Anddea" width="100%"></p>

<p align="center">
<a href="https://github.com/ausypher/reseam-anddea/actions"><img src="https://img.shields.io/github/actions/workflow/status/ausypher/reseam-anddea/build-anddea.yml?branch=main&label=build&logo=githubactions" alt="Build status"></a>
<a href="https://github.com/ausypher/reseam-anddea/releases"><img src="https://img.shields.io/github/v/release/ausypher/reseam-anddea?display_name=tag&label=latest%20release" alt="Latest release"></a>
<a href="https://img.shields.io/badge/patches-Anddea-blueviolet" alt="Anddea patches"></a>
<a href="https://img.shields.io/badge/engine-Reseam-3978c6" alt="Reseam CLI"></a>
</p>

<p align="center"><a href="README.md">🇷🇺 Русский</a> · <a href="README_EN.md">🇬🇧 English</a></p>

Build **YouTube** and **YouTube Music** with [Reseam CLI](https://github.com/Reseam/reseam) and [Anddea patches](https://github.com/anddea/revanced-patches). GitHub Actions downloads the source APK, applies patches, signs the result, and publishes it.

## Build

1. Open **Actions** → **Build Anddea YouTube apps** → **Run workflow**.
2. Select the app: **both**, **youtube**, or **music**.
3. Select a preset: **recommended**, **all**, or **none**.
4. Start the workflow and download the APK from its artifacts or release.

To build an **exact YouTube version**, open **Actions → Patch specific YouTube version → Run workflow**. The version input defaults to `21.39.525`. This workflow downloads and verifies only the requested version; it will not silently fall back to another version if the APK is unavailable or incompatible with the current patches. The preset and YouTube patch settings are taken from `config/patches.json`.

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

## APK acquisition and cache

The workflow looks up available app versions on APKMirror. If APKMirror version discovery is unavailable, it falls back to Uptodown's version list. For each candidate version, it tries to obtain the original APK from APKMirror first, then Uptodown; YouTube also has a configured GitHub Releases fallback.

Versions are checked from newest to oldest. The workflow does not choose a version only because it is the newest: it runs the actual Reseam patch operation and accepts the first version that Reseam successfully patches. If `version` is pinned in `config/patches.json`, only that exact version is attempted; it will not silently switch to another version.

Before an APK is used, the workflow checks that it is a valid archive and verifies its original Google signing certificate against the trusted fingerprints in `sig.txt`. Untrusted or damaged downloads and cache files are rejected.

### What is cached

The cache stores the **original, unpatched APK**, not the final patched app. Cache entries are separated by app package, app version, and selected ABI, so a cached file is reused only for the matching version/architecture.

Two cache layers are used:

- GitHub Actions cache restores APK files between workflow runs.
- The repository's `stock-cache` GitHub Release stores persistent APK cache assets with SHA-256 checksum files. A downloaded cache asset is checksum-verified and its APK signature is checked again before use.

On a cache hit, the original APK is passed through Reseam again using the current patch bundle, preset, ABI and `patches.json` settings. This means a new patch release or changed configuration can produce a new patched APK without downloading the same original app version again. A newly downloaded original APK is added to the persistent cache only after Reseam successfully patches it.

## Fork setup: signing key and GitHub Secrets

A fork needs its own signing keystore and password. The keystore is used to sign every generated APK. Keep using the same keystore for future builds: changing it means Android will treat the result as a differently signed app, and it cannot update an installation signed with the previous key.

1. On your phone, open **Reseam Manager** and patch any app once. During the signing setup, create a keystore and set a password.
2. Save/export the generated signing key (keystore) from the phone to a secure location. Keep a backup; do not regenerate it for every build.
3. Convert the keystore file to a Base64 string. On Linux:
   ```bash
   base64 -w 0 reseam-signing.p12
   ```
   On macOS:
   ```bash
   base64 -i reseam-signing.p12 | tr -d '\\n'
   ```
4. In your fork on GitHub, open **Settings → Secrets and variables → Actions → New repository secret**.
5. Create these two repository secrets:
   - `RESEAM_SIGNING_KEYSTORE_BASE64` — paste the Base64 string from step 3.
   - `RESEAM_SIGNING_KEYSTORE_PASSWORD` — enter the password you created in Reseam Manager.
6. Save both secrets and run the build workflow.

The workflow decodes `RESEAM_SIGNING_KEYSTORE_BASE64` into a temporary PKCS#12 file, passes the password to Reseam through `RESEAM_KEYSTORE_PASSWORD`, and removes the temporary signing file at the end of the job.

**Security:** never commit the keystore, its password, or the Base64 string to the repository. Base64 is only an encoding, not encryption. Store the original keystore and password safely; anyone who obtains both can sign apps as your build.

## Output

Each successful build produces a signed, single-file **.apk**. Actions artifacts are kept for 14 days; published APKs are available in [GitHub Releases](https://github.com/ausypher/reseam-anddea/releases).

Keep the same signing key between builds to allow installing updates over an existing app.

## Thanks

- [Reseam](https://github.com/Reseam/reseam) — patching CLI.
- [Anddea](https://github.com/anddea/revanced-patches) — patch collection.
- [Vantage](https://github.com/pmaxhogan/vantage) — thanks for the APK acquisition approach.

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)**. See [LICENSE](LICENSE).
