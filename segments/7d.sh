# shellcheck shell=bash disable=SC2154
# The weekly window, a filled block like the effort chip: how much rope is left. No countdown:
# a reset four days out is not a number anyone acts on.
seg_7d() {
  nc_billing
  if [ -n "$nc_week_pct" ]; then
    ramp_pct "$nc_f_7d"
    tile_fill 85 right "$REPLY" "${ICON_7D} ${nc_f_7d}%"
  elif [ -z "$nc_on_demand" ]; then
    nc_skeleton 85 "$ICON_7D"
  fi
}
