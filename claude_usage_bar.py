#!/usr/bin/env python3
"""
Claude Pro usage menu bar app.
Shows 5h and 7d utilisation percentages from claude.ai.
"""

import os
import sys
import threading
from datetime import datetime
from pathlib import Path

# ── Load .env ──────────────────────────────────────────────────────────────────
ENV_PATH = Path(__file__).parent / ".env"
try:
    from dotenv import load_dotenv
    load_dotenv(ENV_PATH)
except ImportError:
    # Manually parse .env if python-dotenv isn't installed yet
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

# ── Config ─────────────────────────────────────────────────────────────────────
SESSION_KEY  = os.getenv("CLAUDE_SESSION_KEY", "")
CF_CLEARANCE = os.getenv("CLAUDE_CF_CLEARANCE", "")
ORG_ID       = os.getenv("CLAUDE_ORG_ID", "")
USAGE_URL    = f"https://claude.ai/api/organizations/{ORG_ID}/usage"
REFRESH_SEC  = 300  # 5 minutes

# ── Dependency check ───────────────────────────────────────────────────────────
try:
    import rumps
except ImportError:
    sys.exit("rumps not installed. Run: pip3 install rumps --break-system-packages")

try:
    from curl_cffi import requests as cffi_requests
except ImportError:
    sys.exit("curl_cffi not installed. Run: pip3 install curl_cffi --break-system-packages")

# ── Helpers ────────────────────────────────────────────────────────────────────

def fmt_reset(iso_str: str, today: bool = False) -> str:
    """Return a tidy local-time string for a reset timestamp."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str).astimezone()
        if today:
            return dt.strftime("%-I:%M %p")          # e.g. "1:00 PM"
        return dt.strftime("%b %-d, %-I:%M %p")      # e.g. "May 16, 3:00 PM"
    except Exception:
        return iso_str


def fetch_usage() -> dict:
    cookies = {"sessionKey": SESSION_KEY}
    if CF_CLEARANCE:
        cookies["cf_clearance"] = CF_CLEARANCE

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://claude.ai/",
        "sec-fetch-site": "same-origin",
        "sec-fetch-mode": "cors",
        "sec-fetch-dest": "empty",
    }

    r = cffi_requests.get(
        USAGE_URL,
        headers=headers,
        cookies=cookies,
        impersonate="chrome124",
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


# ── App ────────────────────────────────────────────────────────────────────────

class ClaudeUsageApp(rumps.App):

    def __init__(self):
        super().__init__("Claude …", quit_button=None)

        self.five_item    = rumps.MenuItem("5h:  loading…")
        self.seven_item   = rumps.MenuItem("7d:  loading…")
        self.updated_item = rumps.MenuItem("Updated: —")
        refresh_item      = rumps.MenuItem("Refresh", callback=self.on_refresh)
        quit_item         = rumps.MenuItem("Quit",    callback=rumps.quit_application)

        self.menu = [
            self.five_item,
            self.seven_item,
            None,
            self.updated_item,
            None,
            refresh_item,
            quit_item,
        ]

        # First fetch in background so the app starts immediately
        threading.Thread(target=self._update, daemon=True).start()

        # Auto-refresh every 5 min
        self._timer = rumps.Timer(self._on_timer, REFRESH_SEC)
        self._timer.start()

    # ── Internals ──────────────────────────────────────────────────────────────

    def _on_timer(self, _sender):
        threading.Thread(target=self._update, daemon=True).start()

    def _update(self):
        try:
            data = fetch_usage()

            five  = data.get("five_hour") or {}
            seven = data.get("seven_day")  or {}

            five_pct  = five.get("utilization",  0.0)
            seven_pct = seven.get("utilization", 0.0)
            five_reset  = five.get("resets_at")
            seven_reset = seven.get("resets_at")

            # Decide if 5h reset is today
            five_today = False
            if five_reset:
                try:
                    dt = datetime.fromisoformat(five_reset).astimezone()
                    five_today = dt.date() == datetime.now().astimezone().date()
                except Exception:
                    pass

            five_reset_str  = f"  ·  resets {fmt_reset(five_reset,  today=five_today)}" if five_reset  else ""
            seven_reset_str = f"  ·  resets {fmt_reset(seven_reset, today=False)}"       if seven_reset else ""

            # Update UI on main thread via rumps' thread-safe setter
            self.title = f"Claude {five_pct:.0f}%"
            self.five_item.title    = f"5h:   {five_pct:.0f}% used{five_reset_str}"
            self.seven_item.title   = f"7d:   {seven_pct:.0f}% used{seven_reset_str}"
            self.updated_item.title = f"Updated {datetime.now().strftime('%-I:%M %p')}"

        except Exception as exc:
            self.title = "Claude ⚠️"
            short = str(exc)[:60]
            self.five_item.title  = f"Error: {short}"
            self.seven_item.title = "Check .env / cookies"
            self.updated_item.title = f"Failed {datetime.now().strftime('%-I:%M %p')}"

    def on_refresh(self, _sender):
        self.title = "Claude …"
        threading.Thread(target=self._update, daemon=True).start()


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if not SESSION_KEY or not ORG_ID:
        rumps.alert(
            title="Claude Usage Bar — Config missing",
            message="CLAUDE_SESSION_KEY or CLAUDE_ORG_ID not set.\n"
                    f"Edit: {ENV_PATH}",
        )
        sys.exit(1)
    ClaudeUsageApp().run()
