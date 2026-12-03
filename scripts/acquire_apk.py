#!/usr/bin/env python3
"""Acquire a stock APKM/APK using the morphe-bldr APKMirror scraper port.

Changes from upstream: standalone Reseam-oriented acquisition and cache probing.
The upstream GPLv3 notices remain in the imported scraper modules.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = {
    "youtube": {
        "package": "com.google.android.youtube",
        "url": "https://www.apkmirror.com/apk/google-inc/youtube",
    },
    "music": {
        "package": "com.google.android.apps.youtube.music",
        "url": "https://www.apkmirror.com/apk/google-inc/youtube-music",
    },
}


def run(cmd: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=False, text=True, capture_output=capture)


def main() -> int:
    if len(sys.argv) != 6:
        print("usage: acquire_apk.py <youtube|music> <reseam> <bundle> <trust-key> <cache-dir>", file=sys.stderr)
        return 2
    app_id, reseam, bundle, trust_key, cache_dir = sys.argv[1:]
    if app_id not in APPS:
        raise SystemExit(f"Unknown app id: {app_id}")

    app = APPS[app_id]
    package = app["package"]
    arch = "arm64-v8a"
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)

    meta = run([
        sys.executable, str(ROOT / "apkmirror_bridge.py"),
        "metadata", app["url"],
    ], capture=True)
    if meta.returncode:
        print(meta.stderr, file=sys.stderr)
        raise SystemExit("Could not read APKMirror version list")
    versions = json.loads(meta.stdout).get("versions", [])
    if not versions:
        raise SystemExit(f"APKMirror returned no stable versions for {package}")

    # APKMirror scraper lists releases newest first. Keep this order; Reseam's
    # own dry-run is the compatibility authority, not Morphe's version parser.
    for version in versions:
        safe_version = re.sub(r"[^A-Za-z0-9._+-]", "-", str(version))
        cached_candidates = [
            cache / f"{package}-{safe_version}-{arch}.apkm",
            cache / f"{package}-{safe_version}-{arch}.apk",
        ]
        candidates = [p for p in cached_candidates if p.is_file() and p.stat().st_size > 0]

        if not candidates:
            output = cache / f"{package}-{safe_version}-{arch}.apk"
            download = run([
                sys.executable, str(ROOT / "apkmirror_bridge.py"),
                "download", app["url"], str(version), str(output), arch, "nodpi",
            ], capture=True)
            if download.returncode:
                print(f"APKMirror download failed for {version}: {download.stderr}", file=sys.stderr)
                continue
            try:
                result = json.loads(download.stdout)
                downloaded = Path(result["path"])
                if not downloaded.is_file() or downloaded.stat().st_size == 0:
                    continue
                candidates = [downloaded]
            except (ValueError, KeyError, TypeError):
                continue

        for apk in candidates:
            check = run([
                reseam, "patch", str(apk),
                "--bundle", bundle, "--trust", trust_key,
                "--dry-run",
            ], capture=True)
            if check.returncode == 0:
                print(f"SELECTED_APK={apk}")
                print(f"SELECTED_VERSION={version}")
                print(f"SELECTED_PACKAGE={package}")
                return 0
            print(f"Reseam rejected {version}; trying older APK. {check.stderr[-1200:]}", file=sys.stderr)
            # A cached APK that no longer passes current patch compatibility
            # is discarded; it will not be reused on a later run.
            if apk.parent == cache:
                apk.unlink(missing_ok=True)

    raise SystemExit(f"No APKMirror version passed Reseam compatibility checks for {package}")


if __name__ == "__main__":
    raise SystemExit(main())
