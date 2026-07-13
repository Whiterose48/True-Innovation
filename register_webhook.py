"""Register the current PUBLIC_BASE_URL as the LINE webhook + verify it.

Idempotent — safe to call repeatedly (the watchdog does). Reads the URL from
the environment / .env, PUTs it as the webhook endpoint, then runs LINE's own
reachability test. Exit code 0 only if LINE could actually reach the webhook.

Usage:
    python register_webhook.py            # register PUBLIC_BASE_URL from .env
    python register_webhook.py <url>      # register a specific base url
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _call(method: str, path: str, token: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        "https://api.line.me" + path, data=data, method=method,
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main() -> int:
    token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    if not token:
        print("[register] LINE_CHANNEL_ACCESS_TOKEN not set", file=sys.stderr)
        return 2

    base = sys.argv[1] if len(sys.argv) > 1 else os.getenv("PUBLIC_BASE_URL", "")
    base = base.rstrip("/")
    if not base:
        print("[register] no PUBLIC_BASE_URL", file=sys.stderr)
        return 2
    url = base + "/webhook"

    # A brand-new trycloudflare hostname takes ~15-30s to resolve globally, and
    # the endpoint update itself can lag a few seconds — so re-PUT and re-test a
    # few times before giving up, making the first registration reliable.
    retries = int(os.getenv("REGISTER_RETRIES", "6"))
    body = ""
    for attempt in range(retries):
        _call("PUT", "/v2/bot/channel/webhook/endpoint", token, {"endpoint": url})
        _, body = _call("POST", "/v2/bot/channel/webhook/test", token)
        try:
            if json.loads(body).get("success") is True:
                print(f"[register] {url} -> OK")
                return 0
        except Exception:
            pass
        if attempt < retries - 1:
            time.sleep(5)
    print(f"[register] {url} -> UNREACHABLE {body}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
