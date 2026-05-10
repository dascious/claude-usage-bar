#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_SCRIPT="$SCRIPT_DIR/claude_usage_bar.py"
PYTHON="$(which python3)"
PLIST_LABEL="com.eshan.claude-usage-bar"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_LABEL.plist"

echo "=== Claude Usage Bar installer ==="
echo ""
echo "Python: $PYTHON"
echo "Script: $APP_SCRIPT"
echo ""

# ── 1. Install Python deps ────────────────────────────────────────────────────
echo "Installing Python dependencies..."
"$PYTHON" -m pip install --quiet --break-system-packages \
    rumps curl_cffi python-dotenv 2>&1 | grep -v "^$" | grep -v "already satisfied" || true
echo "  ✓ Dependencies installed"

# ── 2. Kill any existing instance ────────────────────────────────────────────
echo ""
echo "Stopping any existing instance..."
pkill -f "claude_usage_bar.py" 2>/dev/null && echo "  ✓ Stopped old instance" || echo "  (none running)"

# ── 3. Write LaunchAgent plist ────────────────────────────────────────────────
echo ""
echo "Writing LaunchAgent: $PLIST_PATH"
mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST_PATH" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$PLIST_LABEL</string>

    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON</string>
        <string>$APP_SCRIPT</string>
    </array>

    <key>RunAtLoad</key>
    <true/>

    <key>KeepAlive</key>
    <true/>

    <key>StandardOutPath</key>
    <string>/tmp/claude-usage-bar.log</string>

    <key>StandardErrorPath</key>
    <string>/tmp/claude-usage-bar.err</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
    </dict>
</dict>
</plist>
PLIST

echo "  ✓ Plist written"

# ── 4. Load LaunchAgent ───────────────────────────────────────────────────────
echo ""
echo "Loading LaunchAgent..."
launchctl unload "$PLIST_PATH" 2>/dev/null || true
launchctl load "$PLIST_PATH"
echo "  ✓ LaunchAgent loaded (app will start now and on every login)"

# ── 5. Also start immediately in background ───────────────────────────────────
echo ""
echo "Starting app..."
sleep 1
nohup "$PYTHON" "$APP_SCRIPT" > /tmp/claude-usage-bar.log 2>&1 &
sleep 2

# ── 6. Verify ─────────────────────────────────────────────────────────────────
echo ""
if pgrep -f "claude_usage_bar.py" > /dev/null; then
    echo "✅ Claude Usage Bar is running! Check your menu bar."
else
    echo "⚠️  Process didn't start. Check logs:"
    echo "   cat /tmp/claude-usage-bar.err"
fi

echo ""
echo "Logs:  tail -f /tmp/claude-usage-bar.log"
echo "Errors: tail -f /tmp/claude-usage-bar.err"
echo ""
echo "To uninstall:"
echo "  launchctl unload $PLIST_PATH && rm $PLIST_PATH"
