# shellcheck shell=bash disable=SC2154
# Vim mode, far left like a lualine mode section. Claude Code only sends it while vim mode is on;
# it replaces the `-- INSERT --` of its own (statusLine.hideVimModeIndicator).
seg_vim() {
  local label=$nc_vim color
  [ -n "$label" ] || return 0
  case "$label" in
    NORMAL)  color=green ;;
    INSERT)  color=orange ;;
    VISUAL*) color=purple ;;
    *)       color=red ;;
  esac
  [ "$label" = "VISUAL LINE" ] && label="V-LINE"
  tile_fill 60 left "$color" "$label"
}
