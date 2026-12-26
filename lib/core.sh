# shellcheck shell=bash disable=SC2034
# nocap core: payload, data, segment registry, layout and print. Written for bash 3.2 and 5:
# no associative arrays, no mapfile.
#
# A segment is a function seg_<name> in segments/<name>.sh that calls one of
#   tile      RANK SIDE COLOR ICON TEXT [bold]   a pill: coloured text on the bar
#   tile_fill RANK SIDE COLOR TEXT               a block: COLOR as the fill, bar colour as text
#   tile_raw  RANK SIDE STRING                   a finished string, for mixed styles
# SIDE is left or right. A higher RANK drops later; RANK >= 90 never drops. The left drops
# last, after its names are shortened (nc_shrinks). Colours are hue or role names.
# Escapes inside strings stay literal (\033[...) and are interpreted once, by the final printf.

NC_ROOT="${NOCAP_ROOT:?}"
NC_RANK_FLOOR=90
NC_NAME_MIN=12                   # cells a shortened name keeps, the ellipsis included
NC_DOTS=$'\xe2\x80\xa6'          # U+2026
RST="\033[0m"; BOLD="\033[1m"; NOBOLD="\033[22m"; ITAL="\033[3m"; NOITAL="\033[23m"

# shellcheck source=palette.sh
. "$NC_ROOT/lib/palette.sh"

# ── colour ───────────────────────────────────────────────────────────────────
# nc_fg NAME / nc_bg NAME set REPLY to the foreground / background escape. Memoised per name.
# A name that is neither a hue nor a role gets the terminal's default colour. A #rrggbb is taken
# as it is: it can only come from the user's config (the color_* keys), never from a segment.
nc_color() {
  local mode=$1 name=$2 memo="NC_ESC_$1_$2" rgb
  case "$name" in
    '#'[0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f])
      printf -v rgb '%d;%d;%d' "0x${name:1:2}" "0x${name:3:2}" "0x${name:5:2}"
      REPLY="\\033[$mode;2;${rgb}m"
      return 0 ;;
    ''|*[!A-Za-z0-9_]*) REPLY="\\033[$(( mode + 1 ))m"; return 0 ;;
  esac
  if [ -z "${!memo:-}" ]; then
    if pal_resolve "$name"; then
      printf -v rgb '%d;%d;%d' "0x${REPLY:1:2}" "0x${REPLY:3:2}" "0x${REPLY:5:2}"
      printf -v "$memo" '%s' "\\033[$mode;2;${rgb}m"
    else
      printf -v "$memo" '%s' "\\033[$(( mode + 1 ))m"
    fi
  fi
  REPLY="${!memo}"
}
nc_fg() { nc_color 38 "$1"; }
nc_bg() { nc_color 48 "$1"; }

# ── icons ────────────────────────────────────────────────────────────────────
# UTF-8 bytes, not $'\uXXXX': macOS ships bash 3.2, which has no \u/\U in ANSI-C quoting and
# emits the escape verbatim. \x works everywhere.
# nc_set_icons nerd|plain. Plain is ordinary Unicode (geometric shapes and arrows), one cell
# wide in common fonts, for terminals without a Nerd Font.
nc_set_icons() {
  if [ "$1" = plain ]; then
    ICON_FOLDER=$'\xe2\x96\xa3'      # U+25A3
    ICON_BRANCH=$'\xe2\x8e\x87'      # U+2387
    ICON_BEHIND=$'\xe2\x86\x93'      # U+2193
    ICON_AHEAD=$'\xe2\x86\x91'       # U+2191
    ICON_STASH=$'\xe2\x89\xa1'       # U+2261
    ICON_CONFLICT='~'
    ICON_STAGED='+'
    ICON_MODIFIED='!'
    ICON_UNTRACKED='?'
    ICON_MCP=$'\xe2\x97\x88'         # U+25C8
    ICON_CTX=$'\xe2\x96\xa4'         # U+25A4
    ICON_MODEL=$'\xe2\x97\x89'       # U+25C9
    ICON_5H=$'\xe2\x97\xb7'          # U+25F7
    ICON_7D=$'\xe2\x96\xa6'          # U+25A6
    ICON_SENT=$'\xe2\x96\xb2'        # U+25B2
    ICON_RECV=$'\xe2\x96\xbc'        # U+25BC
    ICON_CACHE=$'\xcf\x9f'            # U+03DF
    ICON_COLD='*'
    return 0
  fi
  ICON_FOLDER=$'\xf3\xb0\x89\x8b'  # U+F024B nf-md-folder
  ICON_BRANCH=$'\xef\x84\xa6'      # U+F126  nf-fa-code_fork
  ICON_BEHIND=$'\xef\x80\x9a'      # U+F01A  nf-fa-circle_down
  ICON_AHEAD=$'\xef\x83\xae'       # U+F0EE  nf-fa-cloud_upload
  ICON_STASH=$'\xef\x94\x9e'       # U+F51E  nf-oct-stack
  ICON_CONFLICT=$'\xef\x81\xb1'    # U+F071  nf-fa-warning
  ICON_STAGED=$'\xef\x81\x95'      # U+F055  nf-fa-plus_circle
  ICON_MODIFIED=$'\xef\x81\xaa'    # U+F06A  nf-fa-exclamation_circle
  ICON_UNTRACKED=$'\xef\x81\x99'   # U+F059  nf-fa-question_circle
  ICON_MCP=$'\xf3\xb0\x9a\xa5'     # U+F06A5 nf-md-power_plug
  ICON_CTX=$'\xf3\xb0\x86\xbc'     # U+F01BC nf-md-database, context window
  ICON_MODEL=$'\xf3\xb0\xaf\x89'   # U+F0BC9 nf-md-robot_outline
  ICON_5H=$'\xef\x80\x97'          # U+F017  nf-fa-clock_o, 5-hour session limit
  ICON_7D=$'\xef\x81\xb3'          # U+F073  nf-fa-calendar, 7-day weekly limit
  ICON_SENT=$'\xf3\xb0\x9c\xb7'    # U+F0737 nf-md-arrow_up_bold, tokens sent
  ICON_RECV=$'\xf3\xb0\x9c\xae'    # U+F072E nf-md-arrow_down_bold, tokens received
  ICON_CACHE=$'\xf3\xb1\x90\x8b'   # U+F140B nf-md-lightning_bolt, the prompt cache
  ICON_COLD=$'\xf3\xb0\x9c\x97'    # U+F0717 nf-md-snowflake, replaces the TTL countdown
}

# ── tiles ────────────────────────────────────────────────────────────────────
NC_L_TEXT=(); NC_L_RANK=(); NC_L_NAME=(); NC_L_LEAD=()
NC_R_TEXT=(); NC_R_RANK=(); NC_R_DROP=()

tile_raw() {
  if [ "$2" = left ]; then
    NC_L_RANK[${#NC_L_RANK[@]}]="$1"
    NC_L_TEXT[${#NC_L_TEXT[@]}]="$3"
  else
    NC_R_RANK[${#NC_R_RANK[@]}]="$1"
    NC_R_TEXT[${#NC_R_TEXT[@]}]="$3"
    NC_R_DROP[${#NC_R_DROP[@]}]=""
  fi
}

# One space of padding each end; an empty ICON leaves no gap before TEXT.
tile() {
  local bg fg icon="" wt=""
  nc_bg "$NC_BAR"; bg=$REPLY
  nc_fg "$3"; fg=$REPLY
  [ -n "$4" ] && icon="$4 "
  [ "${6:-}" = bold ] && wt=$BOLD
  tile_raw "$1" "$2" "${bg}${fg}${wt} ${icon}${5} ${RST}"
}

tile_fill() {
  local fill fg
  nc_bg "$3"; fill=$REPLY
  nc_fg "$NC_BAR"; fg=$REPLY
  tile_raw "$1" "$2" "${fill}${fg}${BOLD} ${4} ${RST}"
}

# nc_shrinks NAME [LEAD]: the left tile just made may be shortened. NAME loses its
# end. LEAD is the path right before NAME, as styled in the tile; it loses its first folders.
nc_shrinks() {
  local i=$(( ${#NC_L_TEXT[@]} - 1 ))
  NC_L_NAME[i]=$1
  NC_L_LEAD[i]=${2:-}
}

# ── helpers for segments ─────────────────────────────────────────────────────
# sane_at AT MAX -> AT, or nothing. The length test keeps an overflow out of [.
sane_at() {
  case "$1" in ''|*[!0-9]*) return ;; esac
  [ "${#1}" -le 10 ] && [ "$1" -le "$2" ] && printf '%s' "$1"
}

# A decimal only while one digit sits before the point: 3.1k, then 32k, 321k.
# Rounded before the digits are counted, so 9.96k reads 10k rather than 10.0k.
NC_TOK_AWK='function tok(v, u,   s) {
  s = sprintf("%.1f", v); if (s + 0 >= 10) s = sprintf("%.0f", v)
  printf "%s%s", s, u
}'

# A session total runs to millions once cache reads are counted. M starts at 999.5k, which
# would otherwise round to 1000k.
fmt_k() {
  local n="$1"; [ -z "$n" ] && return
  LC_ALL=C awk -v n="$n" "$NC_TOK_AWK"'
  BEGIN {
    if      (n >= 999500) tok(n/1000000, "M")
    else if (n >= 1000)   tok(n/1000, "k")
    else                  printf "%d", n
  }'
}

# Time left until an epoch as one compact token: <1m, 45m, 1.5h, 2h, 4d. A clock a few seconds
# out can hand us a negative, hence the clamp.
fmt_left() {
  local secs=$(( $1 - NC_NOW )) div unit
  [ "$secs" -lt 0 ] && secs=0
  if [ "$secs" -lt 60 ];   then printf "<1m"; return; fi
  if [ "$secs" -lt 3600 ]; then printf "%dm" $(( secs / 60 )); return; fi
  div=3600; unit=h
  [ "$secs" -ge 86400 ] && { div=86400; unit=d; }
  LC_ALL=C awk -v s="$secs" -v d="$div" -v u="$unit" \
    'BEGIN { v = sprintf("%.1f", s/d); sub(/\.0$/, "", v); printf "%s%s", v, u }'
}

# Whole percentage, capped at 999.
fmt_pct() {
  LC_ALL=C awk -v p="$1" 'BEGIN { printf "%.0f", (p > 999 ? 999 : p) }'
}

# Subscription ramp for the 5-hour and 7-day windows: the same six hues on every gauge, only
# the thresholds differ per gauge (half a weekly allowance and half a context window are not
# equally alarming). Warmth rises monotonically so it reads as a ramp. Sets REPLY.
ramp_pct() {
  if   [ "$1" -ge 95 ]; then REPLY=red
  elif [ "$1" -ge 85 ]; then REPLY=rose
  elif [ "$1" -ge 70 ]; then REPLY=orange
  elif [ "$1" -ge 50 ]; then REPLY=yellow
  elif [ "$1" -ge 25 ]; then REPLY=green
  else                       REPLY=teal
  fi
}

# A placeholder for a reading that has not arrived yet, in the shape of the real one so the bar
# does not jump when it lands: muted, no fill. $3 non-empty adds a dash where a countdown goes.
# Only gauges about to have a value get one; a window that does not exist is simply absent.
nc_skeleton() {
  local tail=""
  [ -n "${3:-}" ] && tail=" --"
  tile "$1" right fg_faint "$2" "--%${tail}"
}

# ── data ─────────────────────────────────────────────────────────────────────
# One jq pass over the payload. Unit-separator fields so empty values keep their column.
nc_read_payload() {
  local US=$'\x1f' fields
  nc_cwd=""; nc_projdir=""; nc_model=""; nc_effort=""; nc_thinking="on"; nc_used_pct=""
  nc_five_pct=""; nc_week_pct=""; nc_five_at=""; nc_week_at=""; nc_cache_obs=""
  nc_cache_warm=""; nc_cache_hit=""; nc_cache_exp=""; nc_cost=""; nc_transcript=""
  nc_session=""; nc_vim=""; nc_pay_in=""; nc_pay_out=""
  fields=$(printf '%s' "$NC_INPUT" | jq -r '[
      (.workspace.current_dir // .cwd // ""),
      (.workspace.project_dir // .workspace.current_dir // .cwd // ""),
      (.model.display_name // .model.name // ""),
      (.effort.level // ""),
      (if .thinking.enabled == false then "off" else "on" end),
      (.context_window.used_percentage // ""),
      (.rate_limits.five_hour.used_percentage // ""),
      (.rate_limits.seven_day.used_percentage // ""),
      (.rate_limits.five_hour.resets_at // ""),
      (.rate_limits.seven_day.resets_at // ""),
      (.prompt_cache.caching_observed // ""),
      (.prompt_cache.warm // ""),
      (.prompt_cache.hit_ratio // ""),
      (.prompt_cache.expires_at // ""),
      (.cost.total_cost_usd // ""),
      (.transcript_path // ""),
      (.session_id // ""),
      (.vim.mode // ""),
      (.context_window.total_input_tokens // ""),
      (.context_window.total_output_tokens // "")
    ] | map(tostring | gsub("[\n\r\u001f]"; " ")) | join("\u001f")' 2>/dev/null)
  [ -n "$fields" ] || return 0
  IFS=$US read -r nc_cwd nc_projdir nc_model nc_effort nc_thinking nc_used_pct nc_five_pct \
    nc_week_pct nc_five_at nc_week_at nc_cache_obs nc_cache_warm nc_cache_hit nc_cache_exp \
    nc_cost nc_transcript nc_session nc_vim nc_pay_in nc_pay_out <<< "$fields"
  case "$nc_cache_exp" in ''|*[!0-9]*) nc_cache_exp="" ;; esac
}

# Limits belong to the account, not the session, so a fresh session has none in its payload
# until its first response. swarmdeck keeps the latest of each window in facts.json (the later
# resets_at wins, a tie takes the higher pct), so a new session opens with the real figures and
# sessions agree between responses. An elapsed window is ignored: its figure is spent.
# A resets_at further out than its window (plus an hour) is bogus and ignored.
nc_limits() {
  local h5_max=$(( NC_NOW + 5 * 3600 + 3600 )) wk_max=$(( NC_NOW + 7 * 86400 + 3600 ))
  local facts f5_pct f5_at fw_pct fw_at week_reset
  nc_sane "$nc_five_at" "$h5_max"; nc_five_reset=$REPLY
  nc_sane "$nc_week_at" "$wk_max"; week_reset=$REPLY
  nc_facts_seen=""
  facts="${SWD_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/swarmdeck}/facts.json"
  # The old location, only when swarmdeck's state dir is not set explicitly.
  [ -r "$facts" ] || { [ -z "${SWD_STATE_DIR:-}" ] && facts="$HOME/.local/state/swd/facts.json"; }
  [ -r "$facts" ] || return 0
  # One jq call; "-" keeps read from collapsing the columns.
  IFS=$'\t' read -r f5_pct f5_at fw_pct fw_at <<< "$(jq -r '
    [.limits.h5.pct, .limits.h5.resets_at, .limits.wk.pct, .limits.wk.resets_at]
    | map(if type == "number" then tostring else "-" end) | @tsv' "$facts" 2>/dev/null)"
  [ "${f5_pct:--}${fw_pct:--}" != "--" ] && nc_facts_seen=1
  nc_pick "$nc_five_pct" "$nc_five_reset" "$f5_pct" "$f5_at" "$h5_max"
  nc_five_pct=$NC_PICK_PCT; nc_five_reset=$NC_PICK_AT
  nc_pick "$nc_week_pct" "$week_reset" "$fw_pct" "$fw_at" "$wk_max"
  nc_week_pct=$NC_PICK_PCT
}

# nc_sane AT MAX: like sane_at, but sets REPLY instead of printing (no subshell).
nc_sane() {
  REPLY=""
  case "$1" in ''|*[!0-9]*) return 0 ;; esac
  [ "${#1}" -le 10 ] && [ "$1" -le "$2" ] && REPLY=$1
  return 0
}

# nc_pick PCT AT FACT_PCT FACT_AT MAX: the fresher live reading, in NC_PICK_PCT and NC_PICK_AT.
nc_pick() {
  local fpct=$3 fat
  NC_PICK_PCT=$1; NC_PICK_AT=$2
  nc_sane "$4" "$5"; fat=$REPLY
  case "$fpct" in *[!0-9.]*) fpct="" ;; esac
  [ -z "$fpct" ] && fat=""
  if [ -n "$fat" ] && [ "$fat" -gt "$NC_NOW" ] 2>/dev/null; then
    if [ -z "$NC_PICK_AT" ] || [ "$fat" -gt "$NC_PICK_AT" ] \
       || { [ "$fat" -eq "$NC_PICK_AT" ] && awk -v a="$fpct" -v b="${NC_PICK_PCT:-0}" 'BEGIN { exit !(a > b) }'; }; then
      NC_PICK_PCT=$fpct; NC_PICK_AT=$fat
    fi
  fi
}

# Session token totals, summed from the transcript rather than taken from the payload:
# context_window.total_output_tokens is the LAST response only, while total_input_tokens is the
# whole context window, so pairing them reads absurdly low on the received side. Streamed
# through jq line by line, not slurped. "output_tokens" appears twice per line (once inside
# output_tokens_details), so a regex sum would double it; one response is several lines with
# the same message.id and usage, so each id counts once. The same pass carries the ultracode
# marker out: it is not an effort level and the payload cannot say so (it reports xhigh), but
# entering and leaving it append an attachment to the transcript and the last one wins. That is
# a hint on undocumented internals, so it only promotes a level already called xhigh.
nc_transcript_totals() {
  local totals ultra=""
  nc_tok_in=""; nc_tok_out=""
  if [ "${NC_TRANSCRIPT:-on}" = on ] && [ -n "$nc_transcript" ] && [ -r "$nc_transcript" ]; then
    totals=$(jq -r 'if .type == "attachment" and ((.attachment.type // "") | startswith("ultra_effort_"))
        then ["U", .attachment.type, ""]
        elif .message.usage
        then ["T", (.message.id // ""), ((.message.usage.input_tokens // 0) + (.message.usage.cache_creation_input_tokens // 0)
                      + (.message.usage.cache_read_input_tokens // 0) | tostring),
                   (.message.usage.output_tokens // 0 | tostring)]
        else empty end | @tsv' "$nc_transcript" 2>/dev/null \
      | LC_ALL=C awk -F'\t' '$1 == "T" { if ($2 != "" && seen[$2]++) next; i += $3; o += $4 } $1 == "U" { u = $2 }
                              END { print i+0, o+0, (u == "ultra_effort_enter" ? 1 : 0) }')
    read -r nc_tok_in nc_tok_out ultra <<< "$totals"
  fi
  [ "$ultra" = 1 ] && [ "$nc_effort" = xhigh ] && nc_effort=ultracode
  # Before the first response, or with no readable transcript, use the payload's figures.
  [ -z "$nc_tok_in" ] && nc_tok_in=$nc_pay_in
  [ -z "$nc_tok_out" ] && nc_tok_out=$nc_pay_out
}

# Every number the bundled segments print, formatted in one awk call (a process start costs
# more than the work). The expressions are the ones fmt_pct, fmt_k and fmt_left use. Results:
# nc_f_ctx, nc_f_5h, nc_f_7d (whole percent, capped at 999), nc_f_hit (cache hit percent),
# nc_f_cost (two decimals), nc_f_in and nc_f_out (3.1k, 32k, 1.2M), nc_f_cache_left and
# nc_f_5h_left (time until the cache expires or the window resets); each empty when its input is.
nc_format() {
  local out
  out=$(LC_ALL=C awk -v up="$nc_used_pct" -v fp="$nc_five_pct" -v wp="$nc_week_pct" \
    -v hr="$nc_cache_hit" -v cs="$nc_cost" -v ti="$nc_tok_in" -v to="$nc_tok_out" \
    -v ce="$nc_cache_exp" -v fr="$nc_five_reset" -v now="$NC_NOW" '
    function pct(p) { return sprintf("%.0f", (p > 999 ? 999 : p)) }
    function tok(v, u,   s) { s = sprintf("%.1f", v); if (s + 0 >= 10) s = sprintf("%.0f", v); return s u }
    function fk(n) {
      if (n == "") return ""
      if (n >= 999500) return tok(n/1000000, "M")
      if (n >= 1000)   return tok(n/1000, "k")
      return sprintf("%d", n)
    }
    function left(t,   secs, div, unit, v) {
      secs = t - now; if (secs < 0) secs = 0
      if (secs < 60) return "<1m"
      if (secs < 3600) return sprintf("%dm", int(secs / 60))
      div = 3600; unit = "h"
      if (secs >= 86400) { div = 86400; unit = "d" }
      v = sprintf("%.1f", secs / div); sub(/\.0$/, "", v)
      return v unit
    }
    BEGIN {
      printf "%s\037%s\037%s\037%s\037%s\037%s\037%s\037%s\037%s",
        (up == "" ? "" : pct(up)), (fp == "" ? "" : pct(fp)), (wp == "" ? "" : pct(wp)),
        (hr == "" ? "" : sprintf("%.0f", hr * 100)), (cs == "" ? "" : sprintf("%.2f", cs)),
        fk(ti), fk(to), (ce == "" ? "" : left(ce)), (fr == "" ? "" : left(fr))
    }')
  IFS=$'\x1f' read -r nc_f_ctx nc_f_5h nc_f_7d nc_f_hit nc_f_cost nc_f_in nc_f_out \
    nc_f_cache_left nc_f_5h_left <<< "$out"
}

# Session-limited, or paying per request? The payload has no billing field; the 5-hour and
# 7-day windows appear for Claude.ai Pro and Max subscribers and nobody else, so their absence
# means per-request billing, the one case where a running price is a number you can act on.
# Latched per session in a self-cleaning runtime dir because Claude Code drops a window once its
# resets_at passes: a subscriber has no rate_limits between that moment and the next response,
# and an unlatched check would flash a price at them in the gap. The latch only turns on.
# Called by the segments that need it; computed once.
nc_billing() {
  [ -n "${NC_BILLING_DONE:-}" ] && return 0
  NC_BILLING_DONE=1
  nc_on_demand=""
  local dir="${XDG_RUNTIME_DIR:-${TMPDIR:-/tmp}}/nocap-sessions"
  if [ -n "$nc_five_pct" ] || [ -n "$nc_week_pct" ] || [ -n "$nc_facts_seen" ]; then
    if [ -n "$nc_session" ]; then
      mkdir -p "$dir" 2>/dev/null
      : > "$dir/$nc_session.sub" 2>/dev/null
    fi
  elif [ ! -e "$dir/${nc_session:-_}.sub" ]; then
    nc_on_demand=1
  fi
}

# Connected MCP servers, from config rather than a live handshake (the payload has no MCP
# state): the claude.ai connectors ever connected plus this project's local servers, minus
# those disabled for this project in ~/.claude.json.
nc_mcp_load() {
  [ -n "${NC_MCP_DONE:-}" ] && return 0
  NC_MCP_DONE=1
  nc_mcp_count=0
  if [ -f "$HOME/.claude.json" ] && [ -n "$nc_projdir" ]; then
    nc_mcp_count=$(jq -r --arg pd "$nc_projdir" '
      (.claudeAiMcpEverConnected // [])             as $known
      | ((.projects[$pd].disabledMcpServers) // []) as $dis
      | ((.projects[$pd].mcpServers // {}) | keys)  as $loc
      | (($known - $dis) + $loc) | length
    ' "$HOME/.claude.json" 2>/dev/null)
    case "$nc_mcp_count" in ''|*[!0-9]*) nc_mcp_count=0 ;; esac
  fi
}

# swarmdeck feed: the same JSON to `swd statusline`, with the MCP count (the payload has none),
# backgrounded and silent so the bar never waits on it; skipped when swd is not installed.
nc_feed() {
  command -v swd >/dev/null 2>&1 || return 0
  nc_mcp_load
  ( printf '%s\n' "$NC_INPUT" | swd statusline --mcp "$nc_mcp_count" >/dev/null 2>&1 & )
}

# ── config ───────────────────────────────────────────────────────────────────
# KEY=value lines, parsed and never executed. `#` starts a comment only at the beginning of a
# line; everything after the first `=` is the value. Keys are case-insensitive, a BOM is ignored,
# the last duplicate wins, a line that is not KEY=value is skipped, unknown keys are ignored and
# a value that does not fit its key falls back to the default.
nc_config_defaults() {
  NC_LEFT="vim dir git"
  NC_RIGHT="mcp ctx model cache tokens cost 5h 7d"
  NC_LISTS_SET=""
  NC_WRAP=stack
  NC_NARROW=80
  NC_ICONS=nerd
  NC_PALETTE_FILE=""
  NC_TRANSCRIPT=on
  NC_ANCHOR_FILES=".git .ruby-version .shorten_folder_marker package.json"
  # Colours of the dir and git segments, by meaning: a shortened prefix is de-emphasised text;
  # clean, modified and untracked are ok, warn and info; ahead (waiting to be pushed) is the
  # orange of "act on this"; a stash is set aside, and sits at the blue of the wheel.
  NC_COLOR_DIR_SHORT=fg_mute
  NC_COLOR_GIT_CLEAN=ok
  NC_COLOR_GIT_CONFLICT=error
  NC_COLOR_GIT_STAGED=ok
  NC_COLOR_GIT_MODIFIED=warn
  NC_COLOR_GIT_UNTRACKED=info
  NC_COLOR_GIT_AHEAD=orange
  NC_COLOR_GIT_STASH=blue
  NC_COLOR_BAR=""
}

# A colour value: a hue or role name, or #rrggbb. Anything else is rejected.
nc_color_ok() {
  case "$1" in
    '#'[0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f]) return 0 ;;
  esac
  pal_is_name "$1"
}

# A segment list: space or comma separated names of letters, digits and underscores.
nc_clean_list() {
  local item out="" list=${1//,/ }
  for item in $list; do
    case "$item" in *[!A-Za-z0-9_]*) continue ;; esac
    out="$out${out:+ }$item"
  done
  printf '%s' "$out"
}

nc_config_set() {
  local val=$2
  case "$1" in
    left)  NC_LEFT=$(nc_clean_list "$val"); NC_LISTS_SET=1 ;;
    right) NC_RIGHT=$(nc_clean_list "$val"); NC_LISTS_SET=1 ;;
    wrap)
      case "$val" in stack|shed|truncate) NC_WRAP=$val ;; esac ;;
    narrow_cols)
      case "$val" in ''|*[!0-9]*) ;; *) [ "${#val}" -le 4 ] && NC_NARROW=$(( 10#$val )) ;; esac ;;
    icons)
      case "$val" in nerd|plain) NC_ICONS=$val ;; esac ;;
    palette)
      NC_PALETTE_FILE=$val ;;
    transcript)
      case "$val" in
        on|1|true|yes) NC_TRANSCRIPT=on ;;
        off|0|false|no) NC_TRANSCRIPT=off ;;
      esac ;;
    color_bar)           nc_color_ok "$val" && NC_COLOR_BAR=$val ;;
    color_dir_short)     nc_color_ok "$val" && NC_COLOR_DIR_SHORT=$val ;;
    color_git_clean)     nc_color_ok "$val" && NC_COLOR_GIT_CLEAN=$val ;;
    color_git_conflict)  nc_color_ok "$val" && NC_COLOR_GIT_CONFLICT=$val ;;
    color_git_staged)    nc_color_ok "$val" && NC_COLOR_GIT_STAGED=$val ;;
    color_git_modified)  nc_color_ok "$val" && NC_COLOR_GIT_MODIFIED=$val ;;
    color_git_untracked) nc_color_ok "$val" && NC_COLOR_GIT_UNTRACKED=$val ;;
    color_git_ahead)     nc_color_ok "$val" && NC_COLOR_GIT_AHEAD=$val ;;
    color_git_stash)     nc_color_ok "$val" && NC_COLOR_GIT_STASH=$val ;;
    anchor_files)
      case "$val" in *[!A-Za-z0-9._\ -]*) ;; *) NC_ANCHOR_FILES=$val ;; esac ;;
  esac
}

nc_config_load() {
  local file="${NOCAP_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/nocap/nocap.conf}" line key val
  nc_config_defaults
  [ -r "$file" ] && [ ! -d "$file" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line#$'\xef\xbb\xbf'}
    line=${line%$'\r'}
    case "$line" in *=*) ;; *) continue ;; esac
    key=${line%%=*}; val=${line#*=}
    key=${key#"${key%%[![:space:]]*}"}; key=${key%"${key##*[![:space:]]}"}
    val=${val#"${val%%[![:space:]]*}"}; val=${val%"${val##*[![:space:]]}"}
    case "$key" in ''|'#'*|*[!A-Za-z0-9_]*) continue ;; esac
    case "$key" in *[A-Z]*) key=$(printf '%s' "$key" | LC_ALL=C tr '[:upper:]' '[:lower:]') ;; esac
    nc_config_set "$key" "$val"
  done < "$file"
}

# ── layout ───────────────────────────────────────────────────────────────────
# Closes the gap between two plain segments to one space; next to a fill it stays two, as the
# fill's padding sits inside its colour. Every segment carries exactly one space of padding at
# each end, so a segment that adds its own spacer is the reason a gap reads wrong.
# %s, not %b: escapes stay literal until the final printf.
nc_is_plain() { [ "${1#"$NC_BG"}" != "$1" ]; }

nc_join() {
  local seg out="" tail
  for seg in "$@"; do
    tail=${out%"$RST"}; tail=${tail##*"$RST"}
    nc_is_plain "$tail" && nc_is_plain "$seg" && seg=${seg/ /}
    out+="$seg"
  done
  printf '%s' "$out"
}

# Characters that take two cells, as UTF-8 byte patterns for the C locale.
NC_WIDE=(
  $'\xe1\x84?' $'\xe1\x85[\x80-\x9f]'                                # Hangul Jamo
  $'\xe2[\xba-\xbf]?' $'\xe3??' $'[\xe4-\xe9]??' $'\xf0[\xa0-\xbf]??'  # CJK, kana
  $'\xea[\x80-\x93\xb0-\xbf]?' $'\xea\xa5[\xa0-\xbf]'                 # Yi, Hangul
  $'[\xeb\xec]??' $'\xed[\x80-\x9e]?'                               # Hangul
  $'\xef[\xa4-\xab\xbc]?' $'\xef\xb8[\x90-\x99\xb0-\xbf]'           # CJK compatibility, full width
  $'\xef\xb9[\x80-\xaf]' $'\xef\xbd[\x80-\xa0]' $'\xef\xbf[\xa0-\xa6]'
  $'\xf0\x9f\x86[\x8e\x91-\x9a]' $'\xf0\x9f[\x88-\x98\x9a\x9b\xa4-\xa7\xaa\xab]?'  # emoji
  $'\xf0\x9f\x99[\x80-\x8f]' $'\xf0\x9f\x9f[\xa0-\xb0]' $'\xf0\x9f\xa9[\xb0-\xbf]'
  $'\xe2\x8c[\x9a\x9b]' $'\xe2\x8f[\xa9-\xac\xb0\xb3]' $'\xe2\x97[\xbd\xbe]'
  $'\xe2\x98[\x94\x95]' $'\xe2\x99[\x88-\x93\xbf]' $'\xe2\x9a[\x93\xa1\xaa\xab\xbd\xbe]'
  $'\xe2\x9b[\x84\x85\x8e\x94\xaa\xb2\xb3\xb5\xba\xbd]' $'\xe2\x9c[\x85\x8a\x8b\xa8]'
  $'\xe2\x9d[\x8c\x8e\x93-\x95\x97]' $'\xe2\x9e[\x95-\x97\xb0\xbf]' $'\xe2\xac[\x9b\x9c]'
  $'\xe2\xad[\x90\x95]'
)

# Printed width: escapes removed, then characters counted as bytes minus UTF-8 continuation
# bytes, so the answer does not depend on the locale, with wide ones counted twice. A combining
# mark still counts as one cell: too many is safe, too few overflows. Pure bash: every escape in
# a tile is the literal text \033[...m. Sets REPLY.
nc_width() {
  local s=$1 pre rest had=${LC_ALL+x} old=${LC_ALL-} t
  while :; do
    case "$s" in
      *'\033['*) pre=${s%%'\033['*}; rest=${s#*'\033['}; rest=${rest#*m}; s=$pre$rest ;;
      *) break ;;
    esac
  done
  LC_ALL=C
  # A skin tone, an emoji selector and a joined emoji add nothing to the emoji before them.
  s=${s//$'\xf0\x9f\x8f'[$'\xbb'-$'\xbf']/}
  # shellcheck disable=SC2295
  for t in "${NC_WIDE[@]}"; do s=${s//$t/xx}; done
  s=${s//xx$'\xef\xb8\x8f'/xx}
  s=${s//$'\xe2\x80\x8d'xx/}
  t=${s//[$'\x80'-$'\xbf']/}
  REPLY=${#t}
  LC_ALL=$old
  [ -n "$had" ] || unset LC_ALL
}

# The start of a name in at most CELLS cells, the ellipsis included. Sets REPLY.
nc_cut() {
  local s=$1 cells=$(( $2 - 1 )) k had=${LC_ALL+x} old=${LC_ALL-}
  LC_ALL=C
  while nc_width "$s"; [ "$REPLY" -gt "$cells" ]; do
    # A character takes two cells at most, so half the excess can go before measuring again.
    for (( k = (REPLY - cells + 1) / 2; k > 0; k-- )); do
      s=${s%[!$'\x80'-$'\xbf']*}
    done
  done
  LC_ALL=$old
  [ -n "$had" ] || unset LC_ALL
  REPLY=$s$NC_DOTS
}

# Shortens the names on the left, lowest rank first, until the group fits: a path loses its first
# folders, then the name its end, down to MIN cells. Starts from the full texts each time, so a
# dropped pill gives its room back. Sets left and left_len of nc_print; fails when still too wide.
nc_shrink_left() {
  local width=$1 min=$2 ranks=$3 rank i name lead rest head tail len over now=()
  for i in "${!NC_L_TEXT[@]}"; do now[i]=${NC_L_TEXT[$i]}; done
  left=$(nc_join "${now[@]}")
  nc_width "$left"; left_len=$REPLY
  over=$(( left_len - width ))
  for rank in $ranks; do
    for i in "${!now[@]}"; do
      name=${NC_L_NAME[$i]:-}
      [ "$over" -gt 0 ] && [ -n "$name" ] && [ "${NC_L_RANK[$i]}" = "$rank" ] || continue
      lead=${NC_L_LEAD[$i]:-}
      head=${now[$i]%"$name"*}; head=${head%"$lead"}
      tail=${now[$i]##*"$name"}
      nc_width "$lead"; len=$REPLY
      rest=$lead
      while [ "$over" -gt 0 ] && [ "${rest#*/}" != "$rest" ]; do
        rest=${rest#*/}
        nc_width "$NC_DOTS/$rest"
        [ "$REPLY" -lt "$len" ] || continue
        lead=$NC_DOTS/$rest
        over=$(( over - len + REPLY )); len=$REPLY
      done
      nc_width "$name"; len=$REPLY
      if [ "$over" -gt 0 ] && [ "$len" -gt "$min" ]; then
        nc_cut "$name" $(( len - over > min ? len - over : min )); name=$REPLY
        nc_width "$name"; over=$(( over - len + REPLY ))
      fi
      now[i]=$head$lead$name$tail
    done
  done
  left=$(nc_join "${now[@]}")
  nc_width "$left"; left_len=$REPLY
  [ "$left_len" -le "$width" ]
}

# Makes the left group fit WIDTH: shorter names first, then pills by rank, and with only pills
# that never drop left, names shorter than NC_NAME_MIN.
nc_fit_left() {
  local width=$1 ranks rank i
  ranks=$(printf '%s\n' "${NC_L_RANK[@]}" | sort -n | uniq)
  nc_shrink_left "$width" "$NC_NAME_MIN" "$ranks" && return
  for rank in $ranks; do
    [ "$rank" -ge "$NC_RANK_FLOOR" ] && break
    for i in "${!NC_L_TEXT[@]}"; do
      [ "${NC_L_RANK[$i]}" = "$rank" ] && unset "NC_L_TEXT[$i]"
    done
    nc_shrink_left "$width" "$NC_NAME_MIN" "$ranks" && return
  done
  nc_shrink_left "$width" 2 "$ranks"
}

nc_join_right() {
  local i kept=()
  for i in "${!NC_R_TEXT[@]}"; do
    [ "${NC_R_DROP[$i]}" = 1 ] || kept[${#kept[@]}]="${NC_R_TEXT[$i]}"
  done
  nc_join "${kept[@]}"
}

nc_print() {
  local cols=${COLUMNS:-0} width left right left_len right_len budget rank i pad lpad stacked=""
  # Claude Code captures the output instead of handing it a tty, so `tput cols` answers its own
  # 80 at every width; it sets COLUMNS for exactly this reason.
  case "$cols" in ''|*[!0-9]*) cols=0 ;; esac
  [ "$cols" -lt 20 ] && cols=120
  # Claude Code indents the bar two cells, keeps two clear at the right and cuts anything wider
  # with an ellipsis. Every row, stacked or not, is padded to exactly this.
  width=$(( cols - 4 ))
  # stack: below narrow_cols the left group gets a row and the right group one below it.
  # shed: always one row. truncate: one row, nothing dropped, and Claude Code cuts the rest.
  [ "$NC_WRAP" = stack ] && [ "$cols" -lt "$NC_NARROW" ] && stacked=1

  left=$(nc_join "${NC_L_TEXT[@]}")
  nc_width "$left"; left_len=$REPLY
  [ -n "$stacked" ] && [ "$left_len" -gt "$width" ] && nc_fit_left "$width"

  # Shed until the group fits. Stacked it has a row to itself and only has to clear the
  # terminal; sharing a row it must also leave the left group its space and one cell between.
  right=$(nc_join_right)
  nc_width "$right"; right_len=$REPLY
  budget=$width
  [ -z "$stacked" ] && budget=$(( width - left_len - 1 ))

  if [ "$NC_WRAP" != truncate ] && [ "$right_len" -gt "$budget" ]; then
    for rank in $(printf '%s\n' "${NC_R_RANK[@]}" | sort -n | uniq); do
      [ "$rank" -ge "$NC_RANK_FLOOR" ] && break
      for i in "${!NC_R_TEXT[@]}"; do
        [ "${NC_R_RANK[$i]}" = "$rank" ] && NC_R_DROP[i]=1
      done
      # Re-measured whole: a drop can bring two plain pills together and change the spacing.
      right=$(nc_join_right)
      nc_width "$right"; right_len=$REPLY
      [ "$right_len" -le "$budget" ] && break
    done
  fi

  # On one row the left group gives way last, once only pills that never drop are left beside it.
  if [ -z "$stacked" ] && [ "$NC_WRAP" != truncate ] && [ "$right_len" -gt "$budget" ]; then
    nc_fit_left $(( width - right_len - 1 ))
  fi

  if [ -n "$stacked" ]; then
    lpad=$(( width - left_len ))
    [ "$lpad" -lt 0 ] && lpad=0
    pad=$(( width - right_len ))
    [ "$pad" -lt 0 ] && pad=0
    printf "%b%b%${lpad}s%b\n" "$left" "$NC_BG" "" "$RST"
    printf "%b%${pad}s%b\n" "$NC_BG" "" "$right"
  else
    pad=$(( width - left_len - right_len ))
    [ "$pad" -lt 1 ] && pad=1
    printf "%b%b%${pad}s%b\n" "$left" "$NC_BG" "" "$right"
  fi
}

# ── entry ────────────────────────────────────────────────────────────────────
# Bundled segments first, then provider segments (installed by other tools), then the user's;
# a later file redefining seg_<name> wins. A provider or user file is tried in a subshell first:
# one that does not parse, or exits non-zero when sourced, is skipped and never fatal.
nc_source_segment() {
  # shellcheck source=/dev/null
  [ "${2:-}" = probe ] && { ( . "$1" ) >/dev/null 2>&1 || return 0; }
  # shellcheck source=/dev/null
  . "$1" 2>/dev/null || true
}

nc_load_segments() {
  local f name dir
  NC_EXTRA=""
  for f in "$NC_ROOT"/segments/*.sh; do
    [ -f "$f" ] && nc_source_segment "$f"
  done
  for dir in "${XDG_DATA_HOME:-$HOME/.local/share}/nocap/segments" \
             "${XDG_CONFIG_HOME:-$HOME/.config}/nocap/segments"; do
    for f in "$dir"/*.sh; do
      [ -f "$f" ] || continue
      name=${f##*/}; name=${name%.sh}; name=${name//-/_}
      case "$name" in *[!A-Za-z0-9_]*) continue ;; esac
      nc_source_segment "$f" probe
      if [ "$(type -t "seg_$name")" = function ]; then
        case " $NC_EXTRA " in *" $name "*) ;; *) NC_EXTRA="$NC_EXTRA $name" ;; esac
      fi
    done
  done
}

# The listed segments in order. With neither left nor right set in the config, segments from
# the provider and user folders that are not already listed run after them; an explicit list is
# taken exactly.
nc_run_segments() {
  local name extra=""
  if [ -z "$NC_LISTS_SET" ]; then
    for name in $NC_EXTRA; do
      case " $NC_LEFT $NC_RIGHT " in *" $name "*) ;; *) extra="$extra $name" ;; esac
    done
  fi
  for name in $NC_LEFT $NC_RIGHT $extra; do
    if [ "$(type -t "seg_$name")" = function ]; then
      "seg_$name" 2>/dev/null
    fi
  done
}

# The current huemax theme (github.com/WernerVdM97/hue-maxxing) when it is installed, else
# empty. A relative XDG_STATE_HOME is invalid by the spec, so it is ignored, as huemax does.
nc_huemax_palette() {
  local state="${XDG_STATE_HOME:-}"
  case $state in /*) ;; *) state="$HOME/.local/state" ;; esac
  REPLY="$state/huemax/current/palette.env"
  [ -r "$REPLY" ] || REPLY=""
}

nocap_render() {
  NC_INPUT=$(cat)
  nc_config_load
  NC_NOW="${NOCAP_NOW:-}"
  case "$NC_NOW" in ''|*[!0-9]*) NC_NOW=$(date +%s) ;; esac

  local palette="${NOCAP_PALETTE:-$NC_PALETTE_FILE}"
  if [ -z "$palette" ]; then
    nc_huemax_palette
    palette=$REPLY
  fi
  pal_load "$palette"
  # Not bg_sunk: inside tmux Claude Code cuts colours down to 256, where a dark blue-grey such as
  # Catppuccin Mocha's becomes navy. on_accent stays near black.
  NC_BAR=${NC_COLOR_BAR:-on_accent}
  nc_bg "$NC_BAR"; NC_BG=$REPLY
  nc_set_icons "$NC_ICONS"
  nc_read_payload
  nc_limits
  nc_transcript_totals
  nc_format
  nc_load_segments
  nc_run_segments
  nc_feed
  nc_print
}
