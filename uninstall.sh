#!/bin/sh
set -eu

MARK="rex-claude-sessions"
DEST="$HOME/.local/share/rex-claude-sessions"
TARGET="$HOME/.local/bin/sessions"
CONFIG="${REX_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/rex/init.lua}"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

say() { printf '%s\n' "$*"; }

ours=0
if [ -f "$TARGET" ] && [ ! -L "$TARGET" ] && grep -q "$MARK" "$TARGET" 2>/dev/null; then ours=1; fi

if [ "$ours" = 1 ]; then
  "$TARGET" hook --remove >/dev/null 2>&1 || true
  "$TARGET" undock 2>/dev/null || true
  rm -f "$TARGET"
  say "Removed $TARGET"
fi

if [ -f "$CONFIG" ] && grep -q "$MARK" "$CONFIG"; then
  grep -v "$MARK" "$CONFIG" > "$CONFIG.tmp-$MARK" || true
  cat "$CONFIG.tmp-$MARK" > "$CONFIG"
  rm -f "$CONFIG.tmp-$MARK"
  say "Removed the rex-claude-sessions line from $CONFIG"
fi

rm -rf "$CLAUDE_HOME/skills/rex-claude-sessions" "$HOME/.cache/rex-claude-sessions"

if command -v rex >/dev/null 2>&1; then
  rex config reload >/dev/null 2>&1 || true
elif [ -n "${REX_BIN_DIR:-}" ] && [ -x "$REX_BIN_DIR/rex" ]; then
  "$REX_BIN_DIR/rex" config reload >/dev/null 2>&1 || true
fi

rm -rf "$DEST"
say "rex-claude-sessions is removed."
