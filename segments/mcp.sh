# shellcheck shell=bash disable=SC2154
# How many MCP servers are configured for this project (config-derived, see nc_mcp_load).
seg_mcp() {
  nc_mcp_load
  if [ "$nc_mcp_count" -gt 0 ] 2>/dev/null; then
    tile 20 right red "$ICON_MCP" "$nc_mcp_count"
  else
    tile 20 right fg_faint "$ICON_MCP" 0
  fi
}
