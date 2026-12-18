#!/bin/bash
# nocap statusline shim. Written by `nocap setup` and install.sh; `statusLine.command` points here,
# so the setting survives plugin updates. It finds bin/nocap and runs it with the payload on stdin.

data=${XDG_DATA_HOME:-$HOME/.local/share}/nocap
cfg=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
nc=""

# Newer of two dotted versions: true when $1 > $2 (numeric parts, then string).
newer() {
  local IFS=. a b i x y
  read -r -a a <<< "$1"; read -r -a b <<< "$2"
  for i in 0 1 2 3; do
    x=${a[i]:-0}; y=${b[i]:-0}
    case "$x$y" in
      *[!0-9]*) [ "$x" = "$y" ] && continue; [[ "$x" > "$y" ]]; return ;;
    esac
    [ "$x" -eq "$y" ] && continue
    [ "$x" -gt "$y" ]; return
  done
  return 1
}

if [ -n "${NOCAP_HOME:-}" ] && [ -x "$NOCAP_HOME/bin/nocap" ]; then
  nc=$NOCAP_HOME/bin/nocap
fi

# The user-scope plugin install. The file's format is not documented, so any failure falls through.
if [ -z "$nc" ] && [ -r "$cfg/plugins/installed_plugins.json" ]; then
  p=$(jq -r '[.plugins | to_entries[] | select(.key | startswith("nocap@")) | .value[]
    | select(.scope == "user") | .installPath][0] // empty' "$cfg/plugins/installed_plugins.json" 2>/dev/null)
  [ -n "$p" ] && [ -x "$p/bin/nocap" ] && nc=$p/bin/nocap
fi

# Else the newest cached plugin version that is not orphaned.
if [ -z "$nc" ]; then
  best=""
  for d in "$cfg"/plugins/cache/*/nocap/*/; do
    [ -x "${d}bin/nocap" ] && [ ! -e "${d}.orphaned_at" ] || continue
    d=${d%/}
    if [ -z "$best" ] || newer "${d##*/}" "${best##*/}"; then best=$d; fi
  done
  [ -n "$best" ] && nc=$best/bin/nocap
fi

# Else the curl-installed copy.
if [ -z "$nc" ] && [ -x "$data/current/bin/nocap" ]; then
  nc=$data/current/bin/nocap
fi

if [ -z "$nc" ]; then
  printf 'nocap: not installed\n'
  exit 0
fi
exec "$nc"
