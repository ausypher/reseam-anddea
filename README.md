# Reseam Anddea

<p align="center"><img src="assets/reseam-anddea-banner.svg" alt="Reseam Anddea — automated Android APK builder" width="100%"></p>

<p align="center">
<a href="https://github.com/ausypher/reseam-anddea/actions"><img src="https://img.shields.io/github/actions/workflow/status/ausypher/reseam-anddea/build-anddea.yml?branch=main&label=build&logo=githubactions" alt="Build status"></a>
<a href="https://github.com/ausypher/reseam-anddea/releases"><img src="https://img.shields.io/github/v/release/ausypher/reseam-anddea?display_name=tag&label=latest%20release" alt="Latest release"></a>
<a href="https://img.shields.io/badge/patches-Anddea-blueviolet"><img src="https://img.shields.io/badge/patches-Anddea-blueviolet" alt="Anddea patches"></a>
<a href="https://img.shields.io/badge/engine-Reseam-3978c6"><img src="https://img.shields.io/badge/engine-Reseam-3978c6" alt="Reseam CLI"></a>
</p>

<p align="center"><a href="README.md">🇬🇧 English</a> · <a href="README_RU.md">🇷🇺 Русский</a></p>

**Reseam Anddea** is a GitHub Actions-based builder for patching stock Android APKs of **YouTube** and **YouTube Music** with **Anddea patches**, powered by **Reseam CLI**.

It automates APK acquisition, patch configuration, patching, signing, and publishing while keeping settings for both apps independently configurable.

## Features

- **YouTube and YouTube Music** — build either app or both.
- **Reseam CLI** — downloads the latest stable CLI when a build starts.
- **Anddea patches** — retrieves the published patch bundle and applies selected patches.
- **Automated APK acquisition** — finds compatible stock APKs, validates them for patching, and caches valid downloads.
- **Flexible configuration** — choose a base preset and customize patches, options, APK version, and Android ABIs.
- **Signed APK output** — produces regular single-file **.apk** packages, not **.apks** archives.
- **Automated publishing** — successful builds are uploaded as Actions artifacts and timestamped GitHub Releases. Release type follows the Anddea tag: **dev-*** becomes a pre-release and **stable-*** a regular release. The rolling **latest** release is also updated.

## Quick start

1. Open the repository's **Actions** tab.
2. Select **Build Anddea YouTube apps** and click **Run workflow**.
3. Choose **YouTube**, **YouTube Music**, or **both**.
4. Select the base patch preset: **recommended**, **all**, or **none**.
5. Run the workflow and download the APK from the successful run or its GitHub Release.

## Configuration

Edit [config/patches.json](config/patches.json) to configure each app separately.

| Key | Description |
| --- | --- |
| **version** | Optional exact stock APK version. If set, the workflow will not silently fall back to another version. |
| **enable** | Patches to add to the selected preset. |
| **disable** | Patches to remove from the selected preset. |
| **options** | Reseam patch options, keyed by the full patch-option reference. |
| **abis** | Android CPU architectures to include in the output. |

Example:

~~~json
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
~~~

The patch names above are examples. Use the exact display name, patch ID, or full reference shown by the **Inspect Anddea Reseam bundle** workflow.

### Android architectures

The ABI list is passed to Reseam as repeatable **--abi** arguments, in the order listed.

- **arm64-v8a** — 64-bit ARM.
- **arm64-v8a + armeabi-v7a** — 64-bit ARM first, then 32-bit ARM.
- **armeabi-v7a** — 32-bit ARM.
- An empty list — do not pass an ABI filter.

Check a connected Android device's ABI preference:

~~~bash
adb shell getprop ro.product.cpu.abilist
~~~

Some native-code patches support only selected architectures. APK acquisition also uses the configured ABI to find a compatible APK variant.

## APK acquisition and inspiration

This repository implements its **own APK acquisition workflow**. Its design was **inspired by ideas and approaches from [Vantage](https://github.com/pmaxhogan/vantage)**.

Vantage is an inspiration and a project we want to acknowledge; it is **not a runtime dependency** of Reseam Anddea. The acquisition logic used by this builder is implemented in this repository.

Special thanks to **[pmaxhogan](https://github.com/pmaxhogan)** for creating Vantage and for the inspiration.

## Releases and output

- Each successfully patched app produces one signed **.apk**.
- The output is not packaged as **.apks**.
- Timestamped releases preserve build history.
- [The rolling latest release](https://github.com/ausypher/reseam-anddea/releases/tag/latest) points to the latest successful publication.
- **dev-*** patch tags are published as pre-releases; **stable-*** tags are regular releases.

> **Signing key:** keep using the same signing key for future builds. If the signing certificate changes, Android may refuse to install an update over the existing app.

> **Actions artifacts:** workflow artifacts expire after 14 days. Use GitHub Releases for longer-term access to published builds.

## Credits

- **[Reseam](https://github.com/Reseam/reseam)** — CLI patching engine.
- **[Anddea patches](https://github.com/anddea/revanced-patches)** — patch collection.
- **[Vantage](https://github.com/pmaxhogan/vantage)** by **[pmaxhogan](https://github.com/pmaxhogan)** — inspiration for the APK acquisition approach.
- **[Reseam CLI documentation](https://reseam.app/docs/cli/patch/)** — CLI reference.

---

<p align="center">Made with care for the Android modding community</p>
