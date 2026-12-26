#!/usr/bin/env bash
# check-update.sh — Check if a newer version is available on GitHub
# Usage: check-update.sh <local_version>
# Runs silently, only prints if update is available
set -euo pipefail

LOCAL_VERSION="${1:-1.1.0}"
REPO="abhiabby3008/flutter-reverse-engineering-skill"
SKILL_NAME="flutter-reverse-engineering"

# Try to fetch remote version (timeout 3s, fail silently)
REMOTE_VERSION=$(curl -sf --connect-timeout 3 --max-time 5 \
  "https://raw.githubusercontent.com/$REPO/master/.claude-plugin/plugin.json" 2>/dev/null \
  | grep -o '"version": *"[^"]*"' | grep -o '[0-9][0-9.]*' || echo "")

if [[ -z "$REMOTE_VERSION" ]]; then
  # Network error or timeout — skip silently
  exit 0
fi

if [[ "$REMOTE_VERSION" != "$LOCAL_VERSION" ]]; then
  # Compare versions (simple string compare works for semver)
  echo ""
  echo "=================================================="
  echo "  UPDATE AVAILABLE: $SKILL_NAME"
  echo "  Installed: v$LOCAL_VERSION → Latest: v$REMOTE_VERSION"
  echo ""
  echo "  To update, run:"
  echo "    claude plugin update $SKILL_NAME"
  echo "=================================================="
  echo ""
fi
