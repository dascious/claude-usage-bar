#!/bin/bash
# Push claude-usage-bar to a new GitHub repository.
# Requires: git, gh (GitHub CLI — https://cli.github.com)
set -e

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_NAME="claude-usage-bar"
REPO_DESC="Mac menu bar app that shows your Claude Pro usage (5h + 7d limits)"

echo "=== Claude Usage Bar → GitHub ==="
echo ""

# ── Preflight checks ──────────────────────────────────────────────────────────
if ! command -v git &>/dev/null; then
  echo "❌  git not found. Install Xcode Command Line Tools: xcode-select --install"
  exit 1
fi

if ! command -v gh &>/dev/null; then
  echo "❌  GitHub CLI not found."
  echo "    Install it: brew install gh"
  echo "    Then re-run this script."
  exit 1
fi

# ── Auth check ────────────────────────────────────────────────────────────────
if ! gh auth status &>/dev/null; then
  echo "You need to log in to GitHub CLI first:"
  echo ""
  gh auth login
fi

GITHUB_USER="$(gh api user --jq '.login')"
echo "✓ Logged in as: $GITHUB_USER"
echo ""

# ── Safety: confirm .env is gitignored ───────────────────────────────────────
if ! grep -q "^\.env$" "$REPO_DIR/.gitignore"; then
  echo "❌  .env is NOT in .gitignore — aborting to protect your secrets."
  exit 1
fi
echo "✓ .env is in .gitignore"

# ── Secret scan ───────────────────────────────────────────────────────────────
echo "Scanning for secrets in tracked files..."
if grep -rn "sk-ant-sid02-[A-Za-z0-9_-]\{20,\}\|5b23f98d-c0f0" \
     "$REPO_DIR" --exclude=".env" --exclude="push_to_github.sh" --exclude-dir=".git" 2>/dev/null \
     | grep -v ".env.example" | grep -q .; then
  echo "❌  Real secret detected in a tracked file — aborting."
  grep -rn "sk-ant-sid02-[A-Za-z0-9_-]\{20,\}\|5b23f98d-c0f0" \
    "$REPO_DIR" --exclude=".env" --exclude="push_to_github.sh" --exclude-dir=".git" 2>/dev/null \
    | grep -v ".env.example"
  exit 1
fi
echo "✓ No secrets found in tracked files"
echo ""

# ── Git init ──────────────────────────────────────────────────────────────────
cd "$REPO_DIR"

if [ ! -d ".git" ]; then
  echo "Initialising git repo..."
  git init -b main
  echo "  ✓ git init"
fi

# Stage everything (respects .gitignore — .env won't be included)
git add .

# Show what will be committed
echo ""
echo "Files to commit:"
git status --short
echo ""

# Confirm .env is NOT staged
if git status --short | grep -q "^A.*\.env$"; then
  echo "❌  .env is staged — something went wrong with .gitignore. Aborting."
  exit 1
fi

git commit -m "Initial commit: Claude Pro usage menu bar app" 2>/dev/null || \
  echo "  (nothing new to commit)"

# ── Create GitHub repo ────────────────────────────────────────────────────────
echo "Creating GitHub repository: $GITHUB_USER/$REPO_NAME"

if gh repo view "$GITHUB_USER/$REPO_NAME" &>/dev/null; then
  echo "  (repo already exists — will push to existing repo)"
else
  gh repo create "$REPO_NAME" \
    --public \
    --description "$REPO_DESC" \
    --source="$REPO_DIR" \
    --remote=origin \
    --push
  echo "  ✓ Repo created and pushed"
  echo ""
  echo "✅  Done! View your repo:"
  echo "   https://github.com/$GITHUB_USER/$REPO_NAME"
  exit 0
fi

# ── Push to existing repo ─────────────────────────────────────────────────────
if ! git remote get-url origin &>/dev/null; then
  git remote add origin "https://github.com/$GITHUB_USER/$REPO_NAME.git"
fi

git push -u origin main
echo ""
echo "✅  Done! View your repo:"
echo "   https://github.com/$GITHUB_USER/$REPO_NAME"
