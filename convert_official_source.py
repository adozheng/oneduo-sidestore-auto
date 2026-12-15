#!/usr/bin/env python3
"""Convert OneDuo official source.json into a SideStore-compatible source."""

import json
import sys
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

OFFICIAL_URL = "https://dl.oneduo.app/source.json"
OUTPUT = Path(__file__).resolve().parent / "source.json"


def iso_date(value):
    text = (value or "").strip()
    if len(text) == 10 and text[4] == "-":
        return text + "T00:00:00Z"
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError):
        return text


def convert(src):
    groups = OrderedDict()
    for app in src["apps"]:
        groups.setdefault(app["bundleIdentifier"], []).append(
            {
                "version": app["version"],
                "date": iso_date(app.get("versionDate")),
                "localizedDescription": app.get("versionDescription", ""),
                "downloadURL": app["downloadURL"],
                "size": int(app["size"]),
            }
        )

    apps = []
    for bundle_id, versions in groups.items():
        versions.sort(key=lambda item: item["date"], reverse=True)
        latest = versions[0]
        base = next(
            app
            for app in src["apps"]
            if app["bundleIdentifier"] == bundle_id and app["version"] == latest["version"]
        )
        converted = OrderedDict()
        for key in ("name", "subtitle", "localizedDescription", "iconURL", "tintColor"):
            converted[key] = base.get(key, "")
        converted["bundleIdentifier"] = bundle_id
        converted["developerName"] = base.get("developerName") or "OneDuo"
        converted["version"] = latest["version"]
        converted["versionDate"] = latest["date"]
        converted["versionDescription"] = latest["localizedDescription"]
        converted["downloadURL"] = latest["downloadURL"]
        converted["size"] = latest["size"]
        converted["versions"] = versions
        apps.append(converted)

    return OrderedDict(
        [
            ("name", "OneDuo 官方源 · SideStore"),
            ("identifier", src.get("identifier", "")),
            ("subtitle", "抖多 · 果多 · 音多 · Force Duo（SideStore 兼容版）"),
            ("description", src.get("message", "")),
            ("iconURL", src.get("sourceicon", "")),
            ("website", src.get("website", "")),
            ("tintColor", "FE2C55"),
            ("apps", apps),
            ("news", []),
        ]
    )


def main():
    request = urllib.request.Request(OFFICIAL_URL, headers={"User-Agent": "OneDuo-SideStore-Sync/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        source = json.load(response)
    result = convert(source)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")
    print("wrote", OUTPUT, "apps:", [(app["name"], app["version"]) for app in result["apps"]])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("conversion failed:", exc, file=sys.stderr)
        sys.exit(1)
