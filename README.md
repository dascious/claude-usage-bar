# Claude Usage Bar

A lightweight Mac menu bar app that shows your **Claude Pro usage** in real time.

![Menu bar showing "Claude 14%"](https://img.shields.io/badge/Claude-14%25-blue?style=flat-square)

## What it shows

```
Claude 14%          ← 5-hour utilisation in the menu bar
├── 5h:   14% used  ·  resets 1:00 PM
├── 7d:    6% used  ·  resets May 16, 3:00 PM
├── ─────────────────
├── Updated 12:34 PM
├── ─────────────────
├── Refresh
└── Quit
```

- Auto-refreshes every **5 minutes**
- Shows `Claude ⚠️` if the API call fails
- Launches automatically on login via a LaunchAgent

## Requirements

- macOS (Apple Silicon or Intel)
- Python 3.9+
- A Claude Pro account logged in to Chrome

## Setup

### 1. Clone

```bash
git clone https://github.com/dascious/claude-usage-bar.git
cd claude-usage-bar
```

### 2. Configure

```bash
cp .env.example .env
```

Open `.env` and fill in three values (all fetched from Chrome DevTools on **claude.ai**):

| Variable | Where to find it |
|---|---|
| `CLAUDE_SESSION_KEY` | DevTools → Application → Cookies → `sessionKey` |
| `CLAUDE_CF_CLEARANCE` | DevTools → Application → Cookies → `cf_clearance` |
| `CLAUDE_ORG_ID` | Run `python3 discover_api.py` — it prints it for you |

> **Tip:** Open DevTools with `⌘ Option I`, then go to Application → Cookies → https://claude.ai.

### 3. Find your Org ID

```bash
pip3 install curl_cffi python-dotenv --break-system-packages
python3 discover_api.py
```

Copy the `Extracted org_id:` value into `.env`.

### 4. Install

```bash
bash install.sh
```

This installs Python dependencies, writes a LaunchAgent (so it starts on login), and launches the app immediately.

## Cookie expiry

| Cookie | Typical lifespan |
|---|---|
| `sessionKey` | Weeks to months |
| `cf_clearance` | ~1 month |

When the menu bar shows `Claude ⚠️`, just refresh both cookies from Chrome DevTools, update `.env`, and restart:

```bash
pkill -f claude_usage_bar.py
python3 /path/to/claude_usage_bar.py &
```

## Uninstall

```bash
launchctl unload ~/Library/LaunchAgents/com.eshan.claude-usage-bar.plist
rm ~/Library/LaunchAgents/com.eshan.claude-usage-bar.plist
pkill -f claude_usage_bar.py
```

## How it works

The app calls claude.ai's internal usage endpoint:

```
GET https://claude.ai/api/organizations/{org_id}/usage
```

This is the same endpoint the claude.ai web app uses to show your usage bar. Authentication requires your session cookie. The `curl_cffi` library impersonates a real Chrome TLS fingerprint to pass Cloudflare's bot detection.

## Files

| File | Purpose |
|---|---|
| `claude_usage_bar.py` | Main menu bar app |
| `discover_api.py` | One-time helper to find your org ID and verify API access |
| `install.sh` | Installs deps and sets up the LaunchAgent |
| `.env.example` | Template — copy to `.env` and fill in your values |

## Dependencies

- [`rumps`](https://github.com/jaredks/rumps) — macOS menu bar framework
- [`curl_cffi`](https://github.com/yifeikong/curl_cffi) — Chrome-impersonating HTTP client (bypasses Cloudflare)
- [`python-dotenv`](https://github.com/theskumar/python-dotenv) — `.env` file loader

## Disclaimer

This uses claude.ai's internal API, which is not publicly documented and may change without notice. If it breaks after a Claude update, re-run `discover_api.py` to check whether the endpoint or response shape has changed.
