# shellcheck shell=bash disable=SC2154
# Context fill. Flat at the bottom, steep at the top: a context window is harmless until it very
# much is not. Nothing changes between 10% and 50%, while the last ten points are the difference
# between finishing the task and being compacted mid-thought, so half the range is one colour
# and the top fifteen points get three. Sets REPLY.
nc_ramp_ctx() {
  if   [ "$1" -ge 97 ]; then REPLY=red
  elif [ "$1" -ge 92 ]; then REPLY=rose
  elif [ "$1" -ge 85 ]; then REPLY=orange
  elif [ "$1" -ge 75 ]; then REPLY=yellow
  elif [ "$1" -ge 60 ]; then REPLY=green
  else                       REPLY=teal
  fi
}

seg_ctx() {
  if [ -n "$nc_used_pct" ]; then
    nc_ramp_ctx "$nc_f_ctx"
    tile "$NC_RANK_FLOOR" right "$REPLY" "$ICON_CTX" "${nc_f_ctx}%"
  else
    nc_skeleton "$NC_RANK_FLOOR" "$ICON_CTX"
  fi
}
