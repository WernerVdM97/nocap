# shellcheck shell=bash disable=SC2154
# The model answering, with its effort chip. Thinking rides on the model rather than taking a
# segment of its own: it is a property of the model, and the two are only ever read together.
#
# The chip is a filled block carrying the tier as a two or three letter code. It is filled, like
# the weekly gauge, because it is a setting and not a reading: everything else on the right is a
# number that moved on its own, this one moved because you changed it. Warmth ramps over the
# same six steps as the gauges and ranks by burn rather than depth, which is why UC sits past
# MAX despite running at xhigh: a tier that fans out to subagents empties the windows faster than
# one deep answer. xhigh is pink, not orange: orange is the token chip's fill, and two orange
# blocks on one bar read as the same thing.
# Colour and abbreviation live in one case, not two: they are the same fact.
nc_effort_chip() {
  local col abbr
  case "$1" in
    low)       col=teal;     abbr=lo ;;
    medium)    col=green;    abbr=m ;;
    high)      col=yellow;   abbr=hi ;;
    xhigh)     col=pink;     abbr=xH ;;
    max)       col=rose;     abbr=Mx ;;
    ultracode) col=red;      abbr=UC ;;
    off)       col=fg_faint; abbr=off ;;
    *)         col=fg_faint; abbr="$1" ;;
  esac
  tile_fill "$NC_RANK_FLOOR" right "$col" "$abbr"
}

seg_model() {
  local short
  [ -n "$nc_model" ] || return 0
  short="${nc_model#claude-}"
  short="${short/ (1M context)/}"
  tile "$NC_RANK_FLOOR" right purple "$ICON_MODEL" "$short" bold
  if [ "$nc_thinking" = off ]; then
    nc_effort_chip off
  elif [ -n "$nc_effort" ]; then
    nc_effort_chip "$nc_effort"
  fi
}
