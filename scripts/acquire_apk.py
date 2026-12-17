#!/usr/bin/env python3
"""Acquire and patch the newest APKMirror version accepted by Reseam."""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from recommend_anddea_version import ranked_versions

ROOT = Path(__file__).resolve().parents[1]
APPS = {
    "youtube": {"package": "com.google.android.youtube", "url": "https://www.apkmirror.com/apk/google-inc/youtube", "uptodown": "https://youtube.en.uptodown.com/android", "github": "https://github.com/dj-tanjid/AppRepo/releases/tag/com.google.android.youtube"},
    "music": {"package": "com.google.android.apps.youtube.music", "url": "https://www.apkmirror.com/apk/google-inc/youtube-music", "uptodown": "https://youtube-music.en.uptodown.com/android", "github": ""},
}

def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=False, text=True, capture_output=True)

def aapt_path() -> str | None:
    candidates = [shutil.which("aapt")]
    for root in (os.getenv("ANDROID_HOME"), os.getenv("ANDROID_SDK_ROOT")):
        if root:
            build_tools = Path(root) / "build-tools"
            if build_tools.is_dir():
                candidates.extend(str(p / "aapt") for p in sorted(build_tools.iterdir(), reverse=True))
    return next((p for p in candidates if p and Path(p).is_file()), None)


def apk_resource_table(path: Path) -> str | None:
    """Return Android's compiled resource table; ZIP member names are not authoritative."""
    tool = aapt_path()
    if not tool:
        print("Cannot inspect patched APK resources: aapt is not installed", file=sys.stderr)
        return None
    result = run([tool, "dump", "resources", str(path)])
    if result.returncode:
        detail = (result.stderr or result.stdout)[-1200:]
        print(f"Cannot inspect patched APK resource table: {detail}", file=sys.stderr)
        return None
    return result.stdout


def has_android_resource(resource_table: str, resource_type: str, name: str) -> bool:
    """Match an actual entry in aapt's compiled resource table."""
    # aapt prints entries as "resource 0x7f... string/name:" (without
    # a package prefix). Some versions/tools include "package:string/name".
    # Accept both forms and the colon that precedes the entry's value.
    pattern = (
        rf"(?m)^\s*resource\s+0x[0-9a-fA-F]+\s+"
        rf"(?:[^/\s:]+:)?{re.escape(resource_type)}/{re.escape(name)}(?=[:\s]|$)"
    )
    return re.search(pattern, resource_table) is not None


def apk_identity(path: Path) -> tuple[str, str, str] | None:
    """Read package, versionCode and versionName from a single APK."""
    tool = aapt_path()
    if not tool or path.suffix.lower() != ".apk":
        return None
    result = run([tool, "dump", "badging", str(path)])
    if result.returncode:
        print(f"Cannot inspect APK metadata for {path.name}: {result.stderr[-600:]}", file=sys.stderr)
        return None
    match = re.search(
        r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']*)'",
        result.stdout,
        re.MULTILINE,
    )
    return match.groups() if match else None


def verify_stock_identity(path: Path, package: str, version: str) -> bool:
    identity = apk_identity(path)
    if not identity:
        print(f"Rejected APK: cannot read package/version metadata ({path.name})", file=sys.stderr)
        return False
    actual_package, version_code, actual_version = identity
    print(
        f"APK_METADATA={actual_package}; versionName={actual_version}; versionCode={version_code}",
        file=sys.stderr,
    )
    if actual_package != package or actual_version != version:
        print(
            f"Rejected APK identity: expected {package} {version}, "
            f"got {actual_package} {actual_version} ({version_code})",
            file=sys.stderr,
        )
        return False
    return True


def apksigner_path() -> str | None:
    candidates = [shutil.which("apksigner")]
    for root in (os.getenv("ANDROID_HOME"), os.getenv("ANDROID_SDK_ROOT")):
        if root:
            build_tools = Path(root) / "build-tools"
            if build_tools.is_dir():
                candidates.extend(str(p / "apksigner") for p in sorted(build_tools.iterdir(), reverse=True))
    return next((p for p in candidates if p and Path(p).is_file()), None)


def verify_stock_signature(path: Path, package: str) -> bool:
    """Require the trusted Google signing certificate from sig.txt."""
    sig_file = ROOT / "sig.txt"
    expected = {}
    if sig_file.is_file():
        for line in sig_file.read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if len(fields) == 2:
                expected[fields[1]] = fields[0].lower()
    trusted = expected.get(package)
    signer = apksigner_path()
    if not trusted or not signer:
        print(f"Cannot verify stock APK signer for {package}: trusted digest or apksigner missing", file=sys.stderr)
        return False

    def verify_one(apk: Path) -> bool:
        result = run([signer, "verify", "--print-certs", str(apk)])
        if result.returncode:
            print(f"APK signature verification failed: {result.stderr[-800:]}", file=sys.stderr)
            return False
        digests = re.findall(r"certificate SHA-256 digest:\s*([0-9a-fA-F:]+)", result.stdout + result.stderr, re.I)
        return trusted in {d.replace(":", "").lower() for d in digests}

    if path.suffix.lower() == ".apk":
        return verify_one(path)
    if path.suffix.lower() not in (".apkm", ".xapk", ".zip"):
        return False
    try:
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory() as temp:
            names = [n for n in archive.namelist() if n.lower().endswith(".apk")]
            if not names or len(names) != len(set(names)):
                return False
            base_seen = False
            for index, name in enumerate(names):
                extracted = Path(temp) / f"split-{index}.apk"
                extracted.write_bytes(archive.read(name))
                if not verify_one(extracted):
                    print(f"Untrusted split signer: {name}", file=sys.stderr)
                    return False
                if Path(name).name.lower() in ("base.apk", "base-master.apk"):
                    base_seen = True
            return base_seen or len(names) == 1
    except (OSError, zipfile.BadZipFile, KeyError):
        return False


def cache_asset_stem(package: str, version: str, arch: str) -> str:
    safe = lambda value: re.sub(r"[^A-Za-z0-9._+-]", "-", value)
    return f"stock__{safe(package)}__{safe(version)}__{safe(arch)}"


def cache_download(package: str, version: str, arch: str, cache_dir: Path) -> Path | None:
    """Restore the persistent morphe-bldr Stock APK Cache release."""
    if not shutil.which("gh") or not os.getenv("GITHUB_REPOSITORY"):
        return None
    stem = cache_asset_stem(package, version, arch)
    cache_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("apk",):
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
        if not verify_stock_signature(candidate, package) or not verify_stock_identity(candidate, package, version):
            print(f"Rejected cached APK with untrusted signer or mismatched version: {asset}", file=sys.stderr)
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
    checksum.write_text(f"{digest}  {asset.name}\n", encoding="utf-8")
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


def uptodown_versions(url: str) -> list[str]:
    """Read version labels from the same Uptodown versions page used by morphe-bldr."""
    try:
        from bs4 import BeautifulSoup
        from curl_cffi import requests
        response = requests.get(url.rstrip("/") + "/versions", impersonate="chrome", timeout=40)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        found = []
        for node in soup.select(".version"):
            value = node.get_text(strip=True)
            if value and value not in found:
                found.append(value)
        return found
    except Exception as exc:
        print(f"Uptodown version discovery failed: {exc}", file=sys.stderr)
        return []


def download_apkmirror(url: str, version: str, output: Path, arch: str) -> Path | None:
    result = run([sys.executable, str(ROOT / "apkmirror_bridge.py"), "download",
                  url, version, str(output), arch, "nodpi"])
    if result.returncode:
        print(f"APKMirror failed for {version}: {result.stderr[-1200:]}", file=sys.stderr)
        return None
    try:
        return Path(json.loads(result.stdout)["path"])
    except (ValueError, KeyError, TypeError):
        return None



def _chrome_session():
    from curl_cffi import requests
    return requests.Session(impersonate="chrome")


def download_apkcombo(package: str, version: str, output: Path, arch: str) -> Path | None:
    """APKCombo exact-version fallback. Output is still subjected to Google signer verification."""
    slug = {
        "com.google.android.youtube": ("youtube", "com.google.android.youtube"),
        "com.google.android.apps.youtube.music": ("youtube-music", "com.google.android.apps.youtube.music"),
    }.get(package)
    if not slug:
        return None
    try:
        session = _chrome_session()
        repo, app_slug = slug
        page_url = f"https://apkcombo.app/{repo}/{app_slug}/download/phone-{version}-apk"
        response = session.get(page_url, headers={"Referer": "https://apkcombo.app/"}, timeout=40)
        response.raise_for_status()
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")
        candidates = []
        for node in soup.select("a[href]"):
            href = node.get("href", "").replace("&amp;", "&")
            label = node.get_text(" ", strip=True).lower()
            if ".apk" in href.lower() and not any(x in href.lower() for x in ("xapk", "bundle", "apkm")):
                candidates.append((0 if arch.lower() in (href + " " + label).lower() else 1, href))
        if not candidates:
            # Some APKCombo pages expose the signed download redirect in raw HTML.
            candidates = [(0, x.replace("&amp;", "&")) for x in re.findall(r'https?://[^"\s<>]+apk[^"\s<>]*', response.text, re.I)
                           if not re.search(r"xapk|bundle|apkm", x, re.I)]
        if not candidates:
            raise RuntimeError("no single-APK download link found")
        target = candidates[0][1]
        if target.startswith("/"):
            target = "https://apkcombo.app" + target
        token_response = session.get("https://apkcombo.app/checkin", headers={"Referer": page_url}, timeout=30)
        token = token_response.text.strip()
        if token and "?" in target:
            target += "&" + token
        elif token:
            target += "?" + token
        with session.get(target, headers={"Referer": page_url}, stream=True, timeout=120) as download:
            download.raise_for_status()
            with output.open("wb") as stream:
                for chunk in download.iter_content(1024 * 1024):
                    if chunk:
                        stream.write(chunk)
        return output if output.is_file() and output.stat().st_size > 4 else None
    except Exception as exc:
        print(f"APKCombo fallback failed for {version}: {exc}", file=sys.stderr)
        output.unlink(missing_ok=True)
        return None


def download_aptoide(package: str, version: str, output: Path) -> Path | None:
    """Aptoide REST fallback; selects only an exact versionName match."""
    try:
        session = _chrome_session()
        api = "https://ws75.aptoide.com/api/7"
        listing = session.get(f"{api}/listAppVersions",
                              params={"package_name": package, "limit": 100}, timeout=40)
        listing.raise_for_status()
        rows = listing.json().get("list", [])
        vercodes = [str(row.get("file", {}).get("vercode", "")) for row in rows
                    if str(row.get("file", {}).get("vername", "")) == version]
        for vercode in vercodes[:5]:
            if not vercode:
                continue
            meta_response = session.get(f"{api}/app/getMeta",
                                        params={"package_name": package, "vercode": vercode}, timeout=40)
            meta_response.raise_for_status()
            file_info = meta_response.json().get("data", {}).get("file", {})
            if file_info.get("aab"):
                continue
            url = file_info.get("path") or file_info.get("path_alt")
            if not url:
                continue
            with session.get(url, stream=True, timeout=120) as download:
                download.raise_for_status()
                with output.open("wb") as stream:
                    for chunk in download.iter_content(1024 * 1024):
                        if chunk:
                            stream.write(chunk)
            if output.is_file() and output.stat().st_size > 4:
                return output
        raise RuntimeError(f"no downloadable single APK for exact version {version}")
    except Exception as exc:
        print(f"Aptoide fallback failed for {version}: {exc}", file=sys.stderr)
        output.unlink(missing_ok=True)
        return None


def download_uptodown(url: str, version: str, output: Path, arch: str) -> Path | None:
    """Fallback matching morphe-bldr's Uptodown exact-version/ABI selection."""
    try:
        from bs4 import BeautifulSoup
        from curl_cffi import requests
        session = requests.Session(impersonate="chrome")
        versions_url = url.rstrip("/") + "/versions"
        page = session.get(versions_url, timeout=40)
        page.raise_for_status()
        soup = BeautifulSoup(page.text, "html.parser")
        detail = soup.select_one("#detail-app-name[data-code]")
        data_code = detail.get("data-code") if detail else None
        if not data_code:
            match = re.search(r"""data-code=["'](\d+)["']""", page.text)
            data_code = match.group(1) if match else None
        if not data_code:
            raise RuntimeError("Uptodown data-code not found")
        target = version.strip()
        entry = None
        for page_no in range(1, 21):
            response = session.get(f"{url.rstrip('/')}/apps/{data_code}/versions/{page_no}", timeout=40)
            if response.status_code != 200:
                continue
            try:
                rows = response.json().get("data", [])
            except Exception:
                continue
            for row in rows:
                if str(row.get("version", "")).strip() == target:
                    entry = row
                    break
            if entry:
                break
        if not entry:
            raise RuntimeError(f"Uptodown does not list exact version {version}")
        vdata = entry.get("versionURL") or {}
        version_url = "/".join(str(vdata.get(k, "")).strip("/") for k in ("url", "extraURL", "versionID") if vdata.get(k))
        detail_response = session.get(version_url, timeout=40)
        detail_response.raise_for_status()
        detail_soup = BeautifulSoup(detail_response.text, "html.parser")
        variants = detail_soup.select_one(".button.variants[data-version]")
        is_bundle = str(entry.get("kindFile", "")).lower() == "xapk"
        if variants:
            base_url = url.rstrip("/").rsplit("/", 1)[0]
            files_response = session.get(f"{base_url}/app/{data_code}/version/{variants['data-version']}/files", timeout=40)
            files_html = files_response.json().get("content", "")
            files_soup = BeautifulSoup(files_html, "html.parser")
            matched_id = None
            for variant in files_soup.select(".variant"):
                label = variant.get_text(" ", strip=True).lower()
                file_type = variant.select_one(".v-file > span")
                bundle = bool(file_type and file_type.get_text(strip=True).lower() == "xapk")
                file_id = variant.select_one(".v-report[data-file-id]")
                if not file_id:
                    continue
                if arch.lower() in label or "all" in label or "universal" in label:
                    matched_id = file_id["data-file-id"]
                    is_bundle = bundle
                    break
            if matched_id:
                detail_response = session.get(f"{url.rstrip('/')}/download/{matched_id}-x", timeout=40)
                detail_response.raise_for_status()
                detail_soup = BeautifulSoup(detail_response.text, "html.parser")
        button = detail_soup.select_one("#detail-download-button[data-url]")
        if not button:
            raise RuntimeError("Uptodown download button missing")
        download_url = "https://dw.uptodown.com/dwn/" + button["data-url"]
        destination = output.with_suffix(".apkm") if is_bundle else output
        with session.get(download_url, stream=True, timeout=120) as response:
            response.raise_for_status()
            with destination.open("wb") as stream:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        stream.write(chunk)
        with zipfile.ZipFile(destination) as archive:
            if archive.testzip() is not None:
                raise zipfile.BadZipFile("Uptodown download failed ZIP validation")
        return destination
    except Exception as exc:
        print(f"Uptodown fallback failed for {version}: {exc}", file=sys.stderr)
        return None


def download_github_release(url: str, package: str, version: str, output: Path, arch: str) -> Path | None:
    """Exact version/ABI GitHub Releases fallback used by morphe-bldr."""
    try:
        match = re.search(r"github\.com/([^/]+)/([^/]+)/releases/tags?/([^/?#]+)", url, re.I)
        if not match:
            raise RuntimeError("GitHub source URL is not a release-tag URL")
        owner, repo, tag = match.groups()
        api = f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{tag}"
        env = os.environ.copy()
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        token = env.get("GH_TOKEN") or env.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        from curl_cffi import requests
        response = requests.get(api, headers=headers, impersonate="chrome", timeout=40)
        response.raise_for_status()
        release = response.json()
        wanted_arch = "armeabi-v7a" if arch == "arm-v7a" else arch
        matches = []
        for asset in release.get("assets", []):
            name = str(asset.get("name", ""))
            low = name.lower()
            if not low.endswith((".apk", ".apkm", ".xapk", ".zip")):
                continue
            stem = name.rsplit(".", 1)[0]
            prefix = package + "-"
            if not stem.lower().startswith(prefix.lower()):
                continue
            value = stem[len(prefix):]
            asset_arch = "all"
            for candidate in ("arm64-v8a", "armeabi-v7a", "arm-v7a", "x86_64", "x86", "all"):
                suffix = "-" + candidate
                if value.lower().endswith(suffix):
                    asset_arch = candidate
                    value = value[:-len(suffix)]
                    break
            if value != version or asset_arch not in (wanted_arch, "all"):
                continue
            matches.append((0 if asset_arch == wanted_arch else 1, asset))
        if not matches:
            raise RuntimeError(f"No exact {package} {version} {wanted_arch} asset in GitHub release")
        asset = sorted(matches, key=lambda item: item[0])[0][1]
        is_bundle = str(asset["name"]).lower().endswith((".apkm", ".xapk", ".zip"))
        destination = output.with_suffix(".apkm") if is_bundle else output
        with requests.get(asset["browser_download_url"], impersonate="chrome", timeout=120, stream=True) as response:
            response.raise_for_status()
            with destination.open("wb") as stream:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        stream.write(chunk)
        return destination
    except Exception as exc:
        print(f"GitHub Releases fallback failed for {version}: {exc}", file=sys.stderr)
        return None


def main() -> int:
    if len(sys.argv) != 10:
        print("usage: acquire_apk.py <youtube|music> <reseam> <bundle> <trust-key> <patch-index> <cache-dir> <preset> <keystore> <output>", file=sys.stderr)
        return 2
    app_id, reseam, bundle, trust_key, patch_index, cache_dir, preset, keystore, final_output = sys.argv[1:]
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
    print(f"CONFIGURED_PATCHES={','.join(enable)}")
    for option, value in options.items():
        print(f"CONFIGURED_PATCH_OPTION={option}={value}")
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

    # Rank versions using explicit compatibility declared by Anddea patches.
    # Universal patches are excluded from this calculation.
    index_path = Path(patch_index)
    if not index_path.is_file():
        raise SystemExit(f"Anddea patch index not found: {index_path}")
    try:
        patch_data = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot read Anddea patch index: {exc}")
    ranked = ranked_versions(patch_data, package)
    if not ranked:
        raise SystemExit(f"No explicit Anddea version requirements found for {package}")
    versions = [version for version, _ in ranked]
    print(f"ANDDEA_RECOMMENDED_VERSION={versions[0]}")
    print("ANDDEA_VERSION_RANKING=" + ", ".join(f"{version}:{count}" for version, count in ranked))

    # Process Anddea-compatible versions in ranked order. For each version:
    # local/persistent cache -> download if absent -> persist original -> patch.
    for version in versions:
        safe = re.sub(r"[^A-Za-z0-9._+-]", "-", str(version))
        candidates = [
            cache / f"{package}-{safe}-{cache_arch}.apkm",
            cache / f"{package}-{safe}-{cache_arch}.apk",
        ]
        existing: list[Path] = []

        # First look for this exact version and ABI in the runner-local cache.
        for candidate in candidates:
            if not candidate.is_file() or candidate.stat().st_size < 4:
                continue
            try:
                with zipfile.ZipFile(candidate) as archive:
                    names = archive.namelist()
                    valid = archive.testzip() is None and (
                        "AndroidManifest.xml" in names
                        or any(name.lower().endswith(".apk") for name in names)
                    )
                if (valid and verify_stock_signature(candidate, package)
                        and candidate.suffix.lower() == ".apk"
                        and verify_stock_identity(candidate, package, str(version))):
                    existing.append(candidate)
                else:
                    candidate.unlink(missing_ok=True)
            except (zipfile.BadZipFile, OSError):
                candidate.unlink(missing_ok=True)

        # If absent locally, try the persistent stock-cache release for this version.
        if not existing:
            cached = cache_download(package, str(version), cache_arch, cache)
            if cached:
                existing = [cached]

        # Only download this version when it is not present in either cache.
        if not existing:
            output = cache / f"{package}-{safe}-{cache_arch}.apk"
            # Preserve the existing source priority; newly added mirrors are
            # appended only as additional fallbacks. Persistent/local cache is
            # checked before this list is ever reached.
            source_attempts = [
                ("APKMirror", lambda: download_apkmirror(app["url"], str(version), output, download_arch)),
                ("Uptodown", lambda: download_uptodown(app["uptodown"], str(version), output, download_arch)),
            ]
            if app.get("github"):
                source_attempts.append(("GitHub Releases", lambda: download_github_release(
                    app["github"], package, str(version), output, download_arch
                )))
            source_attempts.extend([
                ("APKCombo", lambda: download_apkcombo(package, str(version), output, download_arch)),
                ("Aptoide", lambda: download_aptoide(package, str(version), output)),
            ])

            for source_name, fetch in source_attempts:
                print(f"Trying {source_name} for {package} {version} ({download_arch})", file=sys.stderr)
                downloaded_path = fetch()
                if not downloaded_path or not downloaded_path.is_file() or downloaded_path.stat().st_size < 4:
                    continue
                if downloaded_path.suffix.lower() != ".apk":
                    print(f"Skipping split package from {source_name}: {downloaded_path.name}", file=sys.stderr)
                    continue
                try:
                    with zipfile.ZipFile(downloaded_path) as archive:
                        names = archive.namelist()
                        valid = archive.testzip() is None and "AndroidManifest.xml" in names
                    if (not valid or not verify_stock_signature(downloaded_path, package)
                            or not verify_stock_identity(downloaded_path, package, str(version))):
                        raise ValueError("invalid APK, untrusted signer, or mismatched package/version")
                except (zipfile.BadZipFile, OSError, ValueError) as exc:
                    downloaded_path.unlink(missing_ok=True)
                    print(f"Rejected APK from {source_name}: {exc}", file=sys.stderr)
                    continue

                # Cache immediately after successful download and verification,
                # before invoking Reseam. Patch failure must not lose the stock APK.
                cache_upload(downloaded_path, package, str(version), cache_arch)
                existing = [downloaded_path]
                break

        if not existing:
            print(f"No verified APK found for {package} {version}; trying next compatible version", file=sys.stderr)
            continue

        existing.sort(key=lambda candidate: (candidate.suffix.lower() != ".apk", candidate.name))
        patched_this_version = False
        for apk in existing:
            if apk.suffix.lower() != ".apk":
                print(f"Skipping split package {apk.name}: this workflow publishes single APK files only", file=sys.stderr)
                continue

            trial = final_path.with_name(f".{final_path.stem}-{safe}.apk")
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

            print("RESEAM_COMMAND=" + __import__("shlex").join(cmd), flush=True)
            patched = run(cmd)
            if patched.stdout.strip():
                print("RESEAM_STDOUT_BEGIN", flush=True)
                print(patched.stdout.rstrip(), flush=True)
                print("RESEAM_STDOUT_END", flush=True)
            if patched.stderr.strip():
                print("RESEAM_STDERR_BEGIN", file=sys.stderr, flush=True)
                print(patched.stderr.rstrip(), file=sys.stderr, flush=True)
                print("RESEAM_STDERR_END", file=sys.stderr, flush=True)
            valid_apk = False
            if patched.returncode == 0 and trial.is_file() and trial.stat().st_size:
                try:
                    with zipfile.ZipFile(trial) as archive:
                        names = archive.namelist()
                        valid_apk = archive.testzip() is None and "AndroidManifest.xml" in names
                except (zipfile.BadZipFile, OSError):
                    valid_apk = False

            branding_requested = any("custom branding" in patch.lower() for patch in enable)
            if valid_apk and branding_requested:
                # Android compiles most resources into resources.arsc. They are not reliably
                # represented by ZIP member names, so inspect the resource table with aapt.
                resource_table = apk_resource_table(trial)
                if resource_table is None:
                    valid_apk = False
                else:
                    branding_resources = (
                        ("string", "morphe_custom_branding_default_icon"),
                        ("string", "morphe_custom_branding_main_activity"),
                    )
                    missing_branding = [
                        f"{resource_type}/{name}"
                        for resource_type, name in branding_resources
                        if not has_android_resource(resource_table, resource_type, name)
                    ]
                    if missing_branding:
                        print(
                            f"Branding patch resources missing for {app_id} {version}: "
                            + ", ".join(missing_branding),
                            file=sys.stderr,
                            flush=True,
                        )
                        valid_apk = False
                    else:
                        print("VERIFIED_CUSTOM_BRANDING_RESOURCES=2", flush=True)

                    branding_icon = next(
                        (
                            value.strip().lower()
                            for key, value in options.items()
                            if key.endswith(".appIcon")
                        ),
                        "original",
                    )
                    if valid_apk and branding_icon != "original":
                        icon_resources = [("mipmap", f"morphe_launcher_{branding_icon}")]
                        if branding_icon == "mmt":
                            icon_resources.extend(
                                [
                                    ("mipmap", "morphe_adaptive_background_mmt"),
                                    ("mipmap", "morphe_adaptive_foreground_mmt"),
                                ]
                            )
                        missing_icon = [
                            f"{resource_type}/{name}"
                            for resource_type, name in icon_resources
                            if not has_android_resource(resource_table, resource_type, name)
                        ]
                        if missing_icon:
                            print(
                                f"Selected branding icon '{branding_icon}' is incomplete for "
                                f"{app_id} {version}; missing: " + ", ".join(missing_icon),
                                file=sys.stderr,
                                flush=True,
                            )
                            valid_apk = False
                        else:
                            print(
                                f"VERIFIED_BRANDING_ICON={branding_icon}; "
                                f"resources={len(icon_resources)}",
                                flush=True,
                            )

            if valid_apk:
                trial.replace(final_path)
                print(f"SELECTED_APK={apk}")
                print(f"SELECTED_VERSION={version}")
                print(f"SELECTED_PACKAGE={package}")
                print("SELECTED_ABIS=" + (",".join(abis) if abis else "all (unfiltered)"))
                print(f"PATCHED_OUTPUT={final_path}")
                return 0

            trial.unlink(missing_ok=True)
            print(f"Reseam build failed for {version}; trying next compatible version. {patched.stderr[-1800:]}", file=sys.stderr)
            patched_this_version = True

    raise SystemExit(f"No verified APK from configured sources could be patched for {package}")

if __name__ == "__main__":
    raise SystemExit(main())
