#!/usr/bin/env python3
"""
Render post-promotion deployment verification step.
Reloads a specific promoted model version on the web service and checks /ready health.
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request


def verify_deployment(base_url: str, target_version: str | None = None, timeout: float = 60.0) -> int:
    base = base_url.rstrip("/")

    if target_version:
        reload_url = f"{base}/api/model/reload?version={urllib.parse.quote(target_version)}"
        req = urllib.request.Request(reload_url, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                reload_data = json.loads(resp.read().decode("utf-8"))
                print(f"[Reload] {json.dumps(reload_data)}")
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", errors="replace")
            print(f"[Reload Failed] HTTP {err.code}: {body}", file=sys.stderr)
            return 1

    ready_url = f"{base}/ready"
    try:
        with urllib.request.urlopen(ready_url, timeout=timeout) as resp:
            ready_data = json.loads(resp.read().decode("utf-8"))
            print(f"[Ready] {json.dumps(ready_data)}")
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        print(f"[Ready Failed] HTTP {err.code}: {body}", file=sys.stderr)
        return 1

    if target_version and str(ready_data.get("registry_version")) != str(target_version):
        print(
            f"[Version Mismatch] Expected {target_version}, got {ready_data.get('registry_version')}",
            file=sys.stderr,
        )
        return 1

    print("[Success] Web service is healthy and serving the expected model version.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify promoted model version on Render web service")
    parser.add_argument("--url", required=True, help="Base URL of the deployed Render web service")
    parser.add_argument("--version", default=None, help="Promoted model version to load and verify")
    args = parser.parse_args()
    raise SystemExit(verify_deployment(args.url, args.version))
