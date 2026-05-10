#!/usr/bin/env python3
"""
Probe claude.ai internal endpoints to find where usage/rate-limit data lives.
Run once: python3 discover_api.py
"""

import json, os, sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

SESSION_KEY   = os.getenv("CLAUDE_SESSION_KEY", "")
CF_CLEARANCE  = os.getenv("CLAUDE_CF_CLEARANCE", "")

if not SESSION_KEY:
    sys.exit("CLAUDE_SESSION_KEY not set in .env")

try:
    from curl_cffi import requests as cffi_requests
except ImportError:
    sys.exit(
        "curl_cffi not installed.\n"
        "Run: pip3 install curl_cffi --break-system-packages"
    )

COOKIES = {"sessionKey": SESSION_KEY}
if CF_CLEARANCE:
    COOKIES["cf_clearance"] = CF_CLEARANCE

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://claude.ai/",
    "sec-fetch-site": "same-origin",
    "sec-fetch-mode": "cors",
    "sec-fetch-dest": "empty",
}

def probe(label, url):
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"  {url}")
    print('='*60)
    try:
        r = cffi_requests.get(
            url,
            headers=HEADERS,
            cookies=COOKIES,
            impersonate="chrome124",
            timeout=15,
        )
        print(f"  HTTP {r.status_code}")
        if r.status_code == 200:
            try:
                data = r.json()
                print(json.dumps(data, indent=2)[:6000])
            except Exception:
                print(r.text[:2000])
        else:
            print(r.text[:800])
    except Exception as e:
        print(f"  ERROR: {e}")

# ── Step 1: bootstrap ──────────────────────────────────────────────────────────
print("\n>>> Step 1: Bootstrap")
probe("Bootstrap", "https://claude.ai/api/bootstrap")

# ── Step 2: org-scoped endpoints ───────────────────────────────────────────────
print("\n\n>>> Step 2: Org-scoped endpoints")
try:
    r = cffi_requests.get(
        "https://claude.ai/api/bootstrap",
        headers=HEADERS,
        cookies=COOKIES,
        impersonate="chrome124",
        timeout=15,
    )
    if r.status_code != 200:
        print(f"Bootstrap failed ({r.status_code}) — can't derive org_id")
    else:
        boot = r.json()
        print("\nFull bootstrap keys:", list(boot.keys()))

        # Extract org_id — location varies by account type
        org_id = None
        acct = boot.get("account", {})
        memberships = acct.get("memberships", [])
        if memberships:
            org_id = memberships[0].get("organization", {}).get("uuid")
        if not org_id:
            org_id = boot.get("organization", {}).get("uuid")
        if not org_id:
            org_id = (boot.get("organizations") or [{}])[0].get("uuid")

        print(f"  Extracted org_id: {org_id}")

        if org_id:
            for label, path in [
                ("Rate limit status",  f"organizations/{org_id}/rate_limit_status"),
                ("Usage",              f"organizations/{org_id}/usage"),
                ("Limits",             f"organizations/{org_id}/limits"),
                ("Org detail",         f"organizations/{org_id}"),
                ("Feature flags",      f"organizations/{org_id}/feature_flags"),
            ]:
                probe(label, f"https://claude.ai/api/{path}")
        else:
            print("  Could not extract org_id — see bootstrap output above")

except Exception as e:
    print(f"Error: {e}")

print("\n\nDone. Paste the full output back.")
