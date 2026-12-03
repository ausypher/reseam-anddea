#!/usr/bin/env python3
"""Acquire and patch the newest APKMirror version accepted by Reseam."""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = {
    "youtube": {"package": "com.google.android.youtube", "url": "https://www.apkmirror.com/apk/google-inc/youtube"},
    "music": {"package": "com.google.android.apps.youtube.music", "url": "https://www.apkmirror.com/apk/google-inc/youtube-music"},
}

def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=False, text=True, capture_output=True)

def cache_asset_stem(package: str, version: str, arch: str) -> str:
    safe = lambda value: re.sub(r"[^A-Za-z0-9._+-]", "-", value)
    return f"stock__{safe(package)}__{safe(version)}__{safe(arch)}"


def cache_download(package: str, version: str, arch: str, cache_dir: Path) -> Path | None:
    """Restore the persistent morphe-bldr Stock APK Cache release."""
    if not shutil.which("gh") or not os.getenv("GITHUB_REPOSITORY"):
        return None
    stem = cache_asset_stem(package, version, arch)
    cache_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("apkm", "apk"):
        asset = f"{stem}.{ext}"
        checksum = f"{asset}.sha256"
        env = os.environ.copy()
    if env.get("GITHUB_TOKEN") and not env.get("GH_TOKEN"):
        env["GH_TOKEN"] = env["GITHUB_TOKEN"]
    result = subprocess.run(["gh", "release", "download", "stock-cache",
                             "--pattern", asset, "--pattern", checksum,
                             "--dir", str(cache_dir)],
                            text=True, capture_output=True, env=env)
        candidate = cache_dir / asset
        checksum_file = cache_dir / checksum
        if result.returncode or not candidate.is_file() or not checksum_file.is_file():
            continue
        # sha256sum must run in the directory containing the downloaded assets.
        verified = subprocess.run(["sha256sum", "-c", checksum], cwd=cache_dir,
                                  text=True, capture_output=True)
        if verified.returncode:
            candidate.unlink(missing_ok=True)
            checksum_file.unlink(missing_ok=True)
            continue
        try:
            with zipfile.ZipFile(candidate) as archive:
                if archive.testzip() is not None:
                    raise zipfile.BadZipFile("CRC check failed")
                names = archive.namelist()
                if ext == "apk" and "AndroidManifest.xml" not in names:
                    raise zipfile.BadZipFile("not an APK")
                if ext == "apkm" and not any(name.lower().endswith(".apk") for name in names):
                    raise zipfile.BadZipFile("APKM has no APK splits")
        except (zipfile.BadZipFile, OSError):
            candidate.unlink(missing_ok=True)
            checksum_file.unlink(missing_ok=True)
            continue
        print(f"Using cached stock APK: {package} {version} ({arch})", file=sys.stderr)
        return candidate
    return None


def cache_upload(source: Path, package: str, version: str, arch: str) -> None:
    """Store a validated original APK in the persistent stock-cache release."""
    if not shutil.which("gh") or not os.getenv("GITHUB_REPOSITORY") or not source.is_file():
        return
    stem = cache_asset_stem(package, version, arch)
    ext = "apkm" if source.suffix.lower() == ".apkm" else "apk"
    asset = source.parent / f"{stem}.{ext}"
    checksum = source.parent / f"{stem}.{ext}.sha256"
    shutil.copy2(source, asset)
    digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    checksum.write_text(f"{digest}  {asset.name}\\n", encoding="utf-8")
    env = os.environ.copy()
    if env.get("GITHUB_TOKEN") and not env.get("GH_TOKEN"):
        env["GH_TOKEN"] = env["GITHUB_TOKEN"]
    def gh(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["gh", *args], text=True, capture_output=True, env=env)

    view = gh(["release", "view", "stock-cache"])
    if view.returncode:
        created = gh(["release", "create", "stock-cache", "--draft",
                       "--title", "Stock APK cache",
                       "--notes", "Original APK cache keyed by package, version and architecture."])
        if created.returncode:
            print(f"Could not create stock-cache release: {created.stderr}", file=sys.stderr)
            return
    else:
        gh(["release", "edit", "stock-cache", "--draft"])
    uploaded = gh(["release", "upload", "stock-cache", str(asset), str(checksum), "--clobber"])
    if uploaded.returncode:
        print(f"Could not upload stock APK to cache: {uploaded.stderr}", file=sys.stderr)
    else:
        print(f"Cached stock APK: {package} {version} ({arch})", file=sys.stderr)
    asset.unlink(missing_ok=True)
    checksum.unlink(missing_ok=True)


def main() -> int:
    if len(sys.argv) != 9:
        print("usage: acquire_apk.py <youtube|music> <reseam> <bundle> <trust-key> <cache-dir> <preset> <keystore> <output>", file=sys.stderr)
        return 2
    app_id, reseam, bundle, trust_key, cache_dir, preset, keystore, final_output = sys.argv[1:]
    if app_id not in APPS or preset not in {"recommended", "all", "none"}:
        raise SystemExit("Invalid app id or preset")
    app = APPS[app_id]
    cache, final_path = Path(cache_dir), Path(final_output)
    cache.mkdir(parents=True, exist_ok=True)
    final_path.parent.mkdir(parents=True, exist_ok=True)

    # Per-app patch overrides live in config/patches.json.
    config_path = ROOT / "config" / "patches.json"
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.is_file() else {}
    app_config = config.get(app_id, {})
    enable = app_config.get("enable", [])
    disable = app_config.get("disable", [])
    options = app_config.get("options", {})
    pinned_version = app_config.get("version")
    # Reseam's official --abi flag is repeatable; order matters and follows
    # the target device's ABI preference order. An empty list means no filtering.
    abis = app_config.get("abis", ["arm64-v8a"])
    supported_abis = {"arm64-v8a", "armeabi-v7a", "armeabi", "x86_64", "x86"}
    if not isinstance(abis, list) or any(
        not isinstance(abi, str) or abi not in supported_abis for abi in abis
    ):
        raise SystemExit(
            f"Invalid 'abis' list for {app_id}: use ABI names such as "
            "arm64-v8a, armeabi-v7a, armeabi, x86_64, x86, or []"
        )
    # APKMirror chooses one variant using the first preferred ABI. It may
    # return a universal or multi-ABI bundle; Reseam then applies the full
    # ordered ABI list to the downloaded APK/APKM/APKS input.
    download_arch = abis[0] if abis else "all"
    cache_arch = download_arch
    package = app["package"]
    if not isinstance(enable, list) or not all(isinstance(x, str) and x.strip() for x in enable):
        raise SystemExit(f"Invalid 'enable' list for {app_id} in {config_path}")
    if not isinstance(disable, list) or not all(isinstance(x, str) and x.strip() for x in disable):
        raise SystemExit(f"Invalid 'disable' list for {app_id} in {config_path}")
    if not isinstance(options, dict) or not all(
        isinstance(key, str) and "/" in key and "." in key and "=" not in key and isinstance(value, str)
        for key, value in options.items()
    ):
        raise SystemExit(f"Invalid 'options' object for {app_id} in {config_path}; use patch.option: value strings")

    meta = run([sys.executable, str(ROOT / "apkmirror_bridge.py"), "metadata", app["url"]])
    if meta.returncode:
        print(meta.stderr, file=sys.stderr)
        raise SystemExit("Could not read APKMirror version list")
    versions = json.loads(meta.stdout).get("versions", [])
    if pinned_version:
        # APKMirror's uploads index can omit older releases even though its
        # release search/download endpoint can still resolve them. Treat the
        # Anddea-supported version as authoritative and ask the scraper to
        # resolve it directly; never fall back to an unsupported version.
        versions = [str(pinned_version).strip()]
    if not versions:
        raise SystemExit(f"APKMirror returned no stable versions for {package}")

    # APKMirror returns newest-first. A real patch attempt is the compatibility
    # check: Reseam --dry-run does not inspect patch targets.
    for version in versions:
        safe = re.sub(r"[^A-Za-z0-9._+-]", "-", str(version))
        candidates = [cache / f"{package}-{safe}-{cache_arch}.apkm", cache / f"{package}-{safe}-{cache_arch}.apk"]
        existing = []
        for candidate in candidates:
            if not candidate.is_file() or candidate.stat().st_size < 4:
                continue
            try:
                with zipfile.ZipFile(candidate) as archive:
                    names = archive.namelist()
                    if archive.testzip() is None and (
                        "AndroidManifest.xml" in names or any(name.endswith(".apk") for name in names)
                    ):
                        existing.append(candidate)
            except (zipfile.BadZipFile, OSError):
                candidate.unlink(missing_ok=True)
        if not existing:
            cached = cache_download(package, str(version), cache_arch, cache)
            if cached:
                existing = [cached]
        if not existing:
            output = cache / f"{package}-{safe}-{cache_arch}.apk"
            dl = run([sys.executable, str(ROOT / "apkmirror_bridge.py"), "download", app["url"], str(version), str(output), download_arch, "nodpi"])
            if dl.returncode:
                print(f"APKMirror download failed for {version}: {dl.stderr}", file=sys.stderr)
                continue
            try:
                downloaded = Path(json.loads(dl.stdout)["path"])
                if downloaded.is_file() and downloaded.stat().st_size >= 4:
                    try:
                        with zipfile.ZipFile(downloaded) as archive:
                            names = archive.namelist()
                            valid = archive.testzip() is None and (
                                "AndroidManifest.xml" in names
                                or any(name.endswith(".apk") for name in names)
                            )
                        if valid:
                            existing = [downloaded]
                        else:
                            downloaded.unlink(missing_ok=True)
                            print(f"Rejected invalid APK container from source: {downloaded}", file=sys.stderr)
                    except (zipfile.BadZipFile, OSError):
                        downloaded.unlink(missing_ok=True)
                        print(f"Rejected non-ZIP download from source: {downloaded}", file=sys.stderr)
            except (ValueError, KeyError, TypeError):
                continue

        for apk in existing:
            # A cache hit is already persistent. A newly downloaded source APK
            # is cached only after Reseam successfully accepts and patches it.
            trial = final_path.with_name(f".{final_path.stem}-{safe}.apks")
            trial.unlink(missing_ok=True)
            cmd = [reseam, "patch", str(apk), "--bundle", bundle, "--trust", trust_key,
                   "--preset", preset, "--keystore", keystore, "--output", str(trial)]
            for abi in abis:
                cmd.extend(["--abi", abi])
            for patch in enable:
                cmd.extend(["--enable", patch])
            for patch in disable:
                cmd.extend(["--disable", patch])
            for option, value in options.items():
                cmd.extend(["--option", f"{option}={value}"])
            patched = run(cmd)
            if patched.returncode == 0 and trial.is_file() and trial.stat().st_size:
                trial.replace(final_path)
                if apk.parent == cache and apk.name.startswith("stock__"):
                    pass
                else:
                    cache_upload(apk, package, str(version), cache_arch)
                print(f"SELECTED_APK={apk}")
                print(f"SELECTED_VERSION={version}")
                print(f"SELECTED_PACKAGE={package}")
                print("SELECTED_ABIS=" + (",".join(abis) if abis else "all (unfiltered)"))
                print(f"PATCHED_OUTPUT={final_path}")
                return 0
            trial.unlink(missing_ok=True)
            print(f"Reseam build failed for {version}; trying older APK. {patched.stderr[-1800:]}", file=sys.stderr)
    raise SystemExit(f"No APKMirror version could be patched for {package}")

if __name__ == "__main__":
    raise SystemExit(main())
