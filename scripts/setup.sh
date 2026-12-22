#!/usr/bin/env bash
# nocap setup: write the statusLine setting (and the shim it points at) into Claude Code's
# settings.json, and full colour inside tmux; or take them out again with --remove.
#
#   nocap setup [--remove] [--plan] [--yes]
#
# --plan prints what would change and writes nothing. Without --yes a terminal gets a y/N
# question and anything else is refused. Used by /nocap:setup and reusable from the curl installer.
#
# Settings: ${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json. The old file is copied to a timestamped
# backup first; only statusLine and env.CLAUDE_CODE_TMUX_TRUECOLOR are touched. Without that one
# Claude Code cuts every colour down to 256 inside tmux; a value already there is kept. What was
# there before is kept in ${XDG_DATA_HOME:-~/.local/share}/nocap/previous-statusline.json so
# --remove can restore it.

set -u

here() {
  local src="${BASH_SOURCE[0]}" dir
  while [ -h "$src" ]; do
    dir="$(cd "$(dirname "$src")" && pwd)"
    src="$(readlink "$src")"
    case "$src" in /*) ;; *) src="$dir/$src" ;; esac
  done
  (cd "$(dirname "$src")" && pwd)
}

HERE="$(here)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/nocap"
SHIM="$DATA/statusline"
PREV="$DATA/previous-statusline.json"
SETTINGS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"
TRUECOLOR=CLAUDE_CODE_TMUX_TRUECOLOR

die() { printf 'nocap setup: %s\n' "$*" >&2; exit 1; }

# Follow a symlinked settings.json (a stowed dotfile, say) so the write goes through it.
resolve() {
  local f=$1 dir
  while [ -h "$f" ]; do
    dir="$(cd "$(dirname "$f")" && pwd)"
    f="$(readlink "$f")"
    case "$f" in /*) ;; *) f="$dir/$f" ;; esac
  done
  printf '%s\n' "$f"
}

# Print settings.json (or {}) after checking it is a JSON object.
load() {
  if [ -s "$SETTINGS" ]; then
    jq -e 'type == "object"' "$SETTINGS" >/dev/null 2>&1 \
      || die "$SETTINGS is not a JSON object; nothing was changed"
    cat "$SETTINGS"
  else
    echo '{}'
  fi
}

write_settings() {
  local target tmp backup stamp n
  target="$(resolve "$SETTINGS")"
  mkdir -p "$(dirname "$target")" || die "cannot create $(dirname "$target")"
  if [ -e "$SETTINGS" ]; then
    stamp="$(date +%Y%m%d-%H%M%S)"; n=0
    backup="$SETTINGS.nocap-$stamp.bak"
    while [ -e "$backup" ]; do n=$((n + 1)); backup="$SETTINGS.nocap-$stamp-$n.bak"; done
    cp -p "$SETTINGS" "$backup" || die "cannot write a backup beside $SETTINGS; nothing was changed"
    echo "backup: $backup"
  fi
  tmp="$(mktemp "$(dirname "$target")/.settings.XXXXXX")" || die "cannot write beside $target"
  printf '%s\n' "$1" > "$tmp"
  jq -e . "$tmp" >/dev/null 2>&1 || { rm -f "$tmp"; die "internal error: bad JSON, nothing was changed"; }
  # cat > keeps the file's mode and any symlink to it
  cat "$tmp" > "$target" || { rm -f "$tmp"; die "cannot write $target"; }
  rm -f "$tmp"
}

install_shim() {
  mkdir -p "$DATA" || die "cannot create $DATA"
  cp "$HERE/statusline-shim.sh" "$SHIM" || die "cannot write $SHIM"
  chmod 755 "$SHIM"
}

# Whether statusLine already points at the shim, also as `bash $HOME/...` or `~/...`.
is_ours() {
  local cmd
  cmd="$(jq -r '.statusLine.command // empty' <<< "$1")"
  cmd=${cmd//\"/}; cmd=${cmd#bash }
  # shellcheck disable=SC2016,SC2088
  case "$cmd" in
    '~/'*) cmd=$HOME/${cmd#??} ;;
    '$HOME/'*) cmd=$HOME/${cmd#*/} ;;
    '${HOME}/'*) cmd=$HOME/${cmd#*/} ;;
  esac
  [ "$cmd" = "$SHIM" ]
}

# Any value counts, 0 too: Claude Code only looks whether it is there.
has_truecolor() { jq -e --arg v "$TRUECOLOR" '.env[$v]? != null' <<< "$1" >/dev/null; }

do_setup() {
  local data cur new prev colour=0
  data="$(load)" || exit 1
  has_truecolor "$data" || colour=1
  if is_ours "$data" && [ "$colour" = 0 ]; then
    echo "nocap is already set up in $SETTINGS (shim: $SHIM)"
    [ "$mode" = plan ] || install_shim
    return 0
  fi
  echo "settings: $SETTINGS"
  new=$data
  if is_ours "$data"; then
    prev="$(jq -c . "$PREV" 2>/dev/null)"
  else
    cur="$(jq -c '.statusLine // null' <<< "$data")"
    prev="$(jq -nc --argjson prev "$cur" '{previous: $prev}')"
    new="$(jq --arg cmd "$SHIM" '
      .statusLine = ({type: "command", command: $cmd}
        + (if (.statusLine | type) == "object" and (.statusLine.refreshInterval != null)
           then {refreshInterval: .statusLine.refreshInterval} else {} end))' <<< "$data")"
    echo "shim:     $SHIM"
    if [ "$cur" = null ]; then echo "statusLine: none yet"; else echo "statusLine now: $cur"; fi
    echo "statusLine new: $(jq -c .statusLine <<< "$new")"
  fi
  if [ "$colour" = 1 ]; then
    new="$(jq --arg v "$TRUECOLOR" '.env = ((.env // {}) + {($v): "1"})' <<< "$new" 2>/dev/null)" \
      || die "env in $SETTINGS is not an object; nothing was changed"
    [ -n "$prev" ] || prev='{}'
    prev="$(jq -c '. + {truecolor: true}' <<< "$prev")"
    echo "env new:  $TRUECOLOR=1 (full colour inside tmux, for all of Claude Code)"
  fi
  [ "$mode" = plan ] && return 0
  confirm || exit 1
  install_shim
  mkdir -p "$DATA"
  printf '%s\n' "$prev" > "$PREV"
  write_settings "$new"
  echo "nocap is set up; it shows from the next session"
}

do_remove() {
  local data prev new
  data="$(load)" || exit 1
  if ! is_ours "$data"; then
    echo "statusLine in $SETTINGS is not nocap's; leaving it alone"
    [ "$mode" = plan ] || remove_files
    return 0
  fi
  prev=null
  [ -r "$PREV" ] && prev="$(jq -c '.previous // null' "$PREV" 2>/dev/null || echo null)"
  if [ "$prev" = null ]; then
    new="$(jq 'del(.statusLine)' <<< "$data")"
    echo "statusLine will be removed from $SETTINGS"
  else
    new="$(jq --argjson prev "$prev" '.statusLine = $prev' <<< "$data")"
    echo "statusLine will be restored to: $prev"
  fi
  if [ "$(jq -r '.truecolor // empty' "$PREV" 2>/dev/null)" = true ]; then
    new="$(jq --arg v "$TRUECOLOR" 'del(.env[$v]) | if .env == {} then del(.env) else . end' <<< "$new")"
    echo "$TRUECOLOR will be removed from env"
  fi
  [ "$mode" = plan ] && return 0
  confirm || exit 1
  write_settings "$new"
  remove_files
  echo "nocap is removed from $SETTINGS"
}

remove_files() {
  rm -f "$SHIM" "$PREV"
  rmdir "$DATA" 2>/dev/null || true
}

confirm() {
  [ "$yes" = 1 ] && return 0
  if [ -t 0 ] && [ -t 1 ]; then
    printf 'Go ahead? [y/N] '
    read -r ans
    case "$ans" in y | Y | yes) return 0 ;; esac
    echo "nothing changed"
    return 1
  fi
  echo "nothing changed: pass --yes to confirm" >&2
  return 1
}

mode=run remove=0 yes=0
for a in "$@"; do
  case "$a" in
    --remove) remove=1 ;;
    --plan) mode=plan ;;
    --yes | -y) yes=1 ;;
    -h | --help) sed -n '2,9p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown argument: $a" ;;
  esac
done

command -v jq >/dev/null 2>&1 || die "jq is required"
[ -r "$HERE/statusline-shim.sh" ] || die "statusline-shim.sh is missing beside this script"
if [ "$remove" = 1 ]; then do_remove; else do_setup; fi
