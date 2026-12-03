#!/usr/bin/env python3
"""Report the version Reseam Manager would recommend from an Anddea patch index.

This is diagnostic only: it does not download APKs or change the production build.
"""
from __future__ import annotations
import json
import re
import sys
from collections import Counter
from pathlib import Path

PACKAGES = {
    "youtube": "com.google.android.youtube",
    "music": "com.google.android.apps.youtube.music",
}

def version_key(value: str):
    # Numeric component ordering (21.9.1 < 21.10.1), matching Reseam's
    # newest-first comparison for the version formats used by Android apps.
    parts = re.findall(r"\d+|[A-Za-z]+", value)
    return tuple((0, int(p)) if p.isdigit() else (1, p.lower()) for p in parts)

def package_name(obj):
    if not isinstance(obj, dict):
        return None
    for key in ("package", "packageName", "package_name"):
        value = obj.get(key)
        if isinstance(value, str) and value.startswith("com."):
            return value
    return None

def add_compatibility(node, target, counts, any_version):
    if isinstance(node, dict):
        # Current Reseam SDK metadata: compatibility.packages[] contains
        # CompatiblePackage records with package + versions.
        pkg = package_name(node)
        versions = node.get("versions")
        if pkg == target and isinstance(versions, list):
            if versions:
                for version in set(str(v).strip() for v in versions if str(v).strip()):
                    counts[version] += 1
            else:
                any_version[0] += 1
            return
        # Legacy Anddea patches-list.json format.
        compat = node.get("compatiblePackages")
        if isinstance(compat, dict) and target in compat:
            versions = compat[target]
            if isinstance(versions, list):
                if versions:
                    counts.update(set(str(v).strip() for v in versions if str(v).strip()))
                else:
                    any_version[0] += 1
        for key, value in node.items():
            if key in ("options", "description", "name", "text"):
                continue
            add_compatibility(value, target, counts, any_version)
    elif isinstance(node, list):
        for item in node:
            add_compatibility(item, target, counts, any_version)

def ranked_versions(data, target):
    """Return explicit Anddea-supported versions ranked by patch coverage.

    Universal declarations (empty/missing version lists) are deliberately
    excluded. Each patch contributes at most once to each version.
    """
    counts = Counter()
    ignored_universal = [0]
    add_compatibility(data, target, counts, ignored_universal)
    return sorted(counts.items(), key=lambda item: (item[1], version_key(item[0])), reverse=True)


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in PACKAGES:
        raise SystemExit("usage: recommend_anddea_version.py <patches.json> <youtube|music>")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    target = PACKAGES[sys.argv[2]]
    counts = Counter()
    any_version = [0]
    add_compatibility(data, target, counts, any_version)

    if not counts:
        print("Could not find compatible package/version declarations for", target, file=sys.stderr)
        print("Top-level keys:", list(data) if isinstance(data, dict) else type(data).__name__, file=sys.stderr)
        raise SystemExit(3)

    ranked = sorted(counts.items(), key=lambda item: (-item[1], version_key(item[0])), reverse=False)
    ranked.sort(key=lambda item: (-item[1], tuple((-kind, -value if kind == 0 else value) for kind, value in version_key(item[0]))))
    print(f"APP_PACKAGE={target}")
    print(f"PATCHES_WITH_ANY_VERSION={any_version[0]}")
    print("RANK\tVERSION\tPATCH_COUNT")
    for index, (version, count) in enumerate(ranked, 1):
        print(f"{index}\t{version}\t{count}")
    print(f"RECOMMENDED_VERSION={ranked[0][0]}")

if __name__ == "__main__":
    main()
