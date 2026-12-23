#!/usr/bin/env bash
# nocap doctor: is the statusline wired, and does its colour survive? Only reads.
# Exits 1 when something needs doing; the line says what. NOCAP_ROOT comes from bin/nocap.

# shellcheck source=../lib/core.sh
. "${NOCAP_ROOT:?run nocap doctor}/lib/core.sh"

BAD=0
TRUECOLOR=CLAUDE_CODE_TMUX_TRUECOLOR
SHIM="${XDG_DATA_HOME:-$HOME/.local/share}/nocap/statusline"
SETTINGS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"

row() { printf '%-11s%-8s %s\n' "$1" "$2" "$3"; }
ok() { row "$1" ok "$2"; }
bad() { row "$1" "$2" "$3"; row "" "" "$4"; BAD=1; }

setting() { jq -r "$1 // empty" "$SETTINGS" 2>/dev/null; }

check_settings() {
  local cmd
  if ! command -v jq >/dev/null 2>&1; then
    bad jq missing "nocap reads everything with jq" "install jq"
    return
  fi
  ok jq "$(command -v jq)"
  if [ -s "$SETTINGS" ] && ! jq -e 'type == "object"' "$SETTINGS" >/dev/null 2>&1; then
    bad settings broken "$SETTINGS is not a JSON object" "fix the file; Claude Code ignores it like this"
    return
  fi
  cmd=$(setting .statusLine.command)
  case "$cmd" in
    *nocap*) ok statusline "$SETTINGS runs $cmd" ;;
    "") bad statusline missing "no statusLine in $SETTINGS" "run: nocap setup" ;;
    *) bad statusline other "statusLine runs $cmd" "run: nocap setup (it keeps the old one for --remove)" ;;
  esac
  case "$cmd" in
    *nocap/statusline*) [ -r "$SHIM" ] || bad shim missing "$SHIM" "run: nocap setup" ;;
  esac
}

# Inside tmux Claude Code cuts every colour down to 256 unless told not to, whatever the terminal can do.
check_colour() {
  local features
  if [ -n "${!TRUECOLOR:-}" ]; then
    ok colour "full colour inside tmux ($TRUECOLOR in the environment)"
  elif [ -n "$(setting ".env.$TRUECOLOR")" ]; then
    ok colour "full colour inside tmux ($TRUECOLOR in settings.json)"
  elif command -v tmux >/dev/null 2>&1; then
    bad colour reduced "inside tmux Claude Code cuts colours down to 256" "run: nocap setup (it sets $TRUECOLOR=1 in settings.json)"
    return
  else
    ok colour "no tmux here"
    return
  fi
  [ -n "${TMUX:-}" ] || return
  # tmux before 3.2 has no client_termfeatures and says nothing
  features=$(tmux display-message -p '#{client_termfeatures}' 2>/dev/null)
  case ",$features," in
    ,,) ;;
    *,RGB,*) ok tmux "passes full colour to this terminal" ;;
    *) bad tmux reduced "tmux does not know that this terminal takes full colour" \
      "if it does, add to tmux.conf: set -as terminal-features ',$(tmux display-message -p '#{client_termname}'):RGB'" ;;
  esac
}

check_palette() {
  local file
  nc_config_load
  file="${NOCAP_PALETTE:-$NC_PALETTE_FILE}"
  if [ -n "$file" ]; then
    pal_load "$file"
    if [ ! -r "$file" ] || [ -d "$file" ]; then
      bad palette missing "$file cannot be read, so the built-in one is used" "fix palette in nocap.conf, or NOCAP_PALETTE"
    elif [ -n "$PAL_ERROR" ]; then
      bad palette foreign "$file has Catppuccin's colour names, so the built-in one is used" \
        "huemax reads those, make it a theme: $PAL_HUEMAX_DOCS"
    else
      ok palette "$file${PAL_UNKNOWN:+ (unknown names: $PAL_UNKNOWN)}"
    fi
    return
  fi
  nc_huemax_palette
  ok palette "${REPLY:-built-in Catppuccin Mocha}"
}

check_settings
check_colour
check_palette
exit "$BAD"
