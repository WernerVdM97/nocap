#!/usr/bin/env bash
# nocap installer. Usage:
#   curl -fsSL https://raw.githubusercontent.com/WernerVdM97/nocap/main/install.sh | bash
# or download it, read it, run it. Options: --ref REF, --uninstall, --help.
# No sudo: everything goes under ~/.local. Runs on macOS bash 3.2 and bash 5. Needs jq and tar.
# It never edits Claude Code's settings: it prints the statusLine to paste, and scripts/setup.sh
# (the same script as /nocap:setup) does the edit when you ask it to.
OWNER=WernerVdM97
REPO=nocap
# Overrides, for testing: NOCAP_TARBALL=<local .tar.gz>, NOCAP_URL_BASE, NOCAP_API_BASE.

main() {
  set -eu

  local url_base="${NOCAP_URL_BASE:-https://github.com/$OWNER/$REPO/archive}"
  local api_base="${NOCAP_API_BASE:-https://api.github.com/repos/$OWNER/$REPO}"
  local data="${XDG_DATA_HOME:-$HOME/.local/share}/nocap"
  local bin="$HOME/.local/bin"
  local ref="" uninstall=0

  while [ $# -gt 0 ]; do
    case "$1" in
      --ref) [ $# -ge 2 ] || die "--ref needs a branch or tag"; ref="$2"; shift 2 ;;
      --ref=*) ref="${1#--ref=}"; shift ;;
      --uninstall) uninstall=1; shift ;;
      -h|--help) usage; return 0 ;;
      *) usage >&2; die "unknown option: $1" ;;
    esac
  done

  if [ "$uninstall" = 1 ]; then
    do_uninstall "$data" "$bin"
    return $?
  fi

  check_prereqs
  local tmp
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/nocap-install.XXXXXX")"
  # shellcheck disable=SC2064
  trap "rm -rf '$tmp'" EXIT

  local tarball
  if [ -n "${NOCAP_TARBALL:-}" ]; then
    [ -f "$NOCAP_TARBALL" ] || die "NOCAP_TARBALL=$NOCAP_TARBALL is not a file"
    tarball="$NOCAP_TARBALL"
  else
    command -v curl >/dev/null 2>&1 || die "curl is required to download nocap"
    [ -n "$ref" ] || ref="$(latest_tag "$api_base")"
    say "downloading $OWNER/$REPO $ref"
    tarball="$tmp/src.tar.gz"
    curl -fsSL -o "$tarball" "$url_base/$ref.tar.gz" || die "could not download $url_base/$ref.tar.gz"
  fi

  mkdir -p "$tmp/x"
  tar -xzf "$tarball" -C "$tmp/x" --strip-components=1 || die "could not unpack $tarball"
  [ -x "$tmp/x/bin/nocap" ] && [ -f "$tmp/x/VERSION" ] && [ -x "$tmp/x/scripts/statusline-shim.sh" ] \
    || die "$tarball does not look like a nocap release"

  local version="$ref"
  if [ -z "$version" ]; then
    version="$(head -n 1 "$tmp/x/VERSION" | tr -d '[:space:]')"
    [ -n "$version" ] || version=local
  fi
  version="$(printf '%s' "$version" | tr '/ ' '--')"

  # Refuse before touching anything when the command name is someone else's.
  check_link "$bin/nocap"

  local made_bin=0
  if [ ! -d "$bin" ]; then made_bin=1; fi
  mkdir -p "$data" "$bin"
  if [ ! -f "$data/.installer" ]; then
    : >"$data/.installer"
    if [ "$made_bin" = 1 ]; then echo "created-bin-dir" >>"$data/.installer"; fi
  fi

  rm -rf "${data:?}/${version:?}"
  mv "$tmp/x" "$data/$version"
  ln -sfn "$version" "$data/current"
  say "installed $data/$version"
  say "linked    $data/current -> $version"

  # Drop older versions (a version folder is one that holds bin/nocap; providers' segments stay).
  local d
  for d in "$data"/*; do
    if [ -d "$d" ] && [ ! -L "$d" ] && [ -x "$d/bin/nocap" ] && [ "$(basename "$d")" != "$version" ]; then
      rm -rf "$d"
    fi
  done

  ln -sfn "$data/current/bin/nocap" "$bin/nocap"
  say "linked    $bin/nocap -> $data/current/bin/nocap"
  cp "$data/current/scripts/statusline-shim.sh" "$data/statusline"
  chmod 755 "$data/statusline"
  say "wrote     $data/statusline"

  case ":$PATH:" in
    *":$bin:"*) ;;
    *) warn "$bin is not on your PATH; add it to your shell profile:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
  esac
  say "to check the setup at any time, run:  nocap doctor"
  say "to show it in Claude Code, either run:  $data/current/scripts/setup.sh"
  say "(it asks first, backs up settings.json and can be undone with --remove), or add this to ~/.claude/settings.json"
  say "(the env line keeps full colour inside tmux):"
  printf '{\n  "statusLine": { "type": "command", "command": "%s/statusline" },\n  "env": { "CLAUDE_CODE_TMUX_TRUECOLOR": "1" }\n}\n' "$data"
  return 0
}

usage() {
  cat <<'USAGE'
usage: install.sh [--ref REF] [--uninstall]

  --ref REF     install a branch or tag (default: the latest release tag)
  --uninstall   remove everything this installer wrote; your settings and config stay

Installs under ~/.local/share/nocap, links nocap into ~/.local/bin and writes the statusline
shim. It prints the statusLine setting to add; it never edits Claude Code's settings itself.
USAGE
}

say() { printf 'nocap: %s\n' "$*"; }
warn() { printf 'nocap: warning: %s\n' "$*" >&2; }
die() { printf 'nocap: %s\n' "$*" >&2; exit 1; }

check_prereqs() {
  command -v tar >/dev/null 2>&1 || die "tar is required"
  command -v jq >/dev/null 2>&1 || die "jq is required (brew install jq, or apt install jq)"
}

latest_tag() {
  local api="$1" body tag
  body="$(curl -fsSL "$api/releases/latest" 2>/dev/null || true)"
  tag="$(printf '%s' "$body" | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1)"
  if [ -z "$tag" ]; then
    body="$(curl -fsSL "$api/tags?per_page=1" 2>/dev/null || true)"
    tag="$(printf '%s' "$body" | sed -n 's/.*"name": *"\([^"]*\)".*/\1/p' | head -n 1)"
  fi
  [ -n "$tag" ] || die "no release found; pass --ref main (or another branch or tag)"
  printf '%s\n' "$tag"
}

check_link() {
  local at="$1"
  if [ -e "$at" ] || [ -L "$at" ]; then
    if [ -L "$at" ]; then
      case "$(readlink "$at")" in
        */nocap/*) ;;
        *) die "$at exists and is not a nocap link; move it away and re-run" ;;
      esac
    else
      die "$at exists and is not a link; move it away and re-run"
    fi
  fi
}

do_uninstall() {
  local data="$1" bin="$2" found=0 made_bin=0 settings
  settings="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"
  if [ -f "$settings" ] && command -v jq >/dev/null 2>&1 \
     && [ "$(jq -r '.statusLine.command // empty' "$settings" 2>/dev/null || true)" = "$data/statusline" ]; then
    warn "$settings still points statusLine at $data/statusline; run  $data/current/scripts/setup.sh --remove  first, or remove that key yourself"
  fi
  if [ -L "$bin/nocap" ]; then
    case "$(readlink "$bin/nocap")" in
      */nocap/*) rm -f "$bin/nocap"; say "removed   $bin/nocap"; found=1 ;;
    esac
  fi
  if [ -d "$data" ]; then
    if [ -f "$data/.installer" ] && grep -q '^created-bin-dir$' "$data/.installer"; then made_bin=1; fi
    local d
    for d in "$data"/*; do
      if [ -L "$d" ] && [ "$(basename "$d")" = current ]; then
        rm -f "$d"
      elif [ -d "$d" ] && [ -x "$d/bin/nocap" ]; then
        rm -rf "${d:?}"
      fi
    done
    rm -f "$data/statusline" "$data/.installer" "$data/previous-statusline.json"
    if rmdir "$data" 2>/dev/null; then
      say "removed   $data"
    else
      say "kept      $data (it still holds files that other tools put there)"
    fi
    found=1
    if [ "$made_bin" = 1 ] && rmdir "$bin" 2>/dev/null; then say "removed   $bin (it was empty)"; fi
  fi
  [ "$found" = 1 ] || say "nothing to remove"
  say "kept your config: delete ~/.config/nocap yourself if you want it gone"
}

main "$@"
