# shellcheck shell=bash disable=SC2154
# The 5-hour subscription window: how much is gone in the ramp colour, when it comes back as a
# muted footnote. A subscriber gets a skeleton until the first reading; billed per request
# there is no window to wait for.
seg_5h() {
  local left="" c
  nc_billing
  if [ -n "$nc_five_pct" ]; then
    ramp_pct "$nc_f_5h"; c=$REPLY
    if [ -n "$nc_five_reset" ]; then
      nc_fg fg_faint
      left="${NOBOLD}${REPLY} ${nc_f_5h_left}"
    fi
    tile 80 right "$c" "$ICON_5H" "${nc_f_5h}%${left}" bold
  elif [ -z "$nc_on_demand" ]; then
    nc_skeleton 80 "$ICON_5H" x
  fi
}
