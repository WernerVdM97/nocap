# shellcheck shell=bash disable=SC2154
# Session traffic: sent as plain text, received as the filled chip. Only one of the two is
# filled: a pair of fills would read as one block and lose the distinction.
seg_tokens() {
  if [ -n "$nc_tok_in" ] || [ -n "$nc_tok_out" ]; then
    tile 70 right orange "$ICON_SENT" "$nc_f_in"
    tile_fill 70 right orange "${ICON_RECV} ${nc_f_out}"
  else
    tile 70 right fg_faint "$ICON_SENT" "-- ${ICON_RECV} --"
  fi
}
