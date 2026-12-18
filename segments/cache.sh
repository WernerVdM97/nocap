# shellcheck shell=bash disable=SC2154
# How much of the input is read from cache, and how long the prefix has left. Claude Code
# re-runs the status line when a warm cache reaches its expires_at, so the countdown turns into
# a snowflake without waiting for a reply.
#
# Hit ratio, where high is the good end and the story is told in the top fifth. A well-cached
# session lives between 85 and 99, so that is where the resolution is: the five good colours
# split 81 to 100 in even fours. 80 and below is red, all of it: the prefix is being rewritten
# rather than read, and the number beside the glyph says how bad. Sets REPLY.
nc_ramp_hit() {
  if   [ "$1" -ge 97 ]; then REPLY=teal
  elif [ "$1" -ge 93 ]; then REPLY=green
  elif [ "$1" -ge 89 ]; then REPLY=yellow
  elif [ "$1" -ge 85 ]; then REPLY=orange
  elif [ "$1" -ge 81 ]; then REPLY=rose
  else                       REPLY=red
  fi
}

# The caching_observed gate: only "true" draws the segment. Not reported at all draws a
# skeleton; a reported false is not told apart from that.
seg_cache() {
  local hit_pct="$nc_f_hit" hit_c bg out faint fgc
  if [ "$nc_cache_obs" = true ]; then
    # The glyph is identity, not state: it says "this percentage is the cache". The tail slot
    # carries the state instead, the time left while the prefix is live and a snowflake once it
    # is not. Glyph and percentage share the hit ramp, so the segment warms or cools as one;
    # with no ratio yet there is nothing to grade and the glyph waits in grey.
    hit_c=fg_faint
    if [ -n "$hit_pct" ]; then nc_ramp_hit "$hit_pct"; hit_c=$REPLY; fi
    nc_fg "$hit_c"; fgc=$REPLY
    out="${NC_BG}${fgc}${BOLD} ${ICON_CACHE}"
    [ -n "$hit_pct" ] && out="${out} ${hit_pct}%"
    if [ "$nc_cache_warm" = true ] && [ -n "$nc_cache_exp" ]; then
      nc_fg fg_faint; faint=$REPLY
      out="${out}${NOBOLD}${faint} ${nc_f_cache_left}"
    elif [ "$nc_cache_warm" != true ]; then
      nc_fg fg; bg=$REPLY
      out="${out}${NOBOLD}${bg} ${ICON_COLD}"
    fi
    tile_raw 45 right "${out} ${RST}"
  elif [ -z "$nc_cache_obs" ]; then
    nc_skeleton 45 "$ICON_CACHE" x
  fi
}
