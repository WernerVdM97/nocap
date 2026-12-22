# shellcheck shell=bash disable=SC2154
# The working directory, shortened to the shortest unique prefix per level: each directory
# between the first and the last becomes the shortest prefix no sibling shares, unless it holds
# one of the anchor files. Anchored directories stay whole, as does the last, in bold.
# The anchor list is the anchor_files config key (a space separated list of file names).
# The dimmed prefix of a shortened directory takes the color_dir_short colour.

# Call it in $( ): the nullglob must not leak into the rest of the script.
nc_shorten_dir() {
  local p=$1 parent head rest dir lead out f anchor i j last purple=$2 short=$3
  local -a parts m anchors
  shopt -s nullglob
  read -r -a anchors <<< "$NC_ANCHOR_FILES"
  case "$p" in
    "$HOME")   printf '%s' "${BOLD}~${NOBOLD}"; return ;;
    "$HOME"/*) head='~'; parent=$HOME; rest=${p#"$HOME"/} ;;
    *)
      rest=${p#/}; head=/${rest%%/*}; parent=$head
      case "$rest" in */*) rest=${rest#*/} ;; *) rest= ;; esac ;;
  esac
  IFS=/ read -r -a parts <<< "$rest"
  out="${BOLD}${head}${NOBOLD}"
  last=$(( ${#parts[@]} - 1 ))
  for (( i = 0; i <= last; i++ )); do
    dir=${parts[i]}
    anchor=""
    [ "$i" -eq "$last" ] && anchor=1
    for f in "${anchors[@]}"; do
      [ -z "$anchor" ] && [ -e "$parent/$dir/$f" ] && anchor=1
    done
    if [ -n "$anchor" ]; then
      out+="/${BOLD}${dir}${NOBOLD}"
    else
      # A dot dir is never cut to the bare dot.
      lead=${dir%%[!.]*}
      for (( j = ${#lead} + 1; j < ${#dir}; j++ )); do
        m=( "$parent/${dir:0:j}"*/ )
        [ "${#m[@]}" -eq 1 ] && break
      done
      if [ "$j" -lt "${#dir}" ]; then
        out+="/${short}${dir:0:j}${purple}"
      else
        out+="/${dir}"
      fi
    fi
    parent+="/$dir"
  done
  printf '%s' "$out"
}

# No cwd means no directory to name, and a lone folder glyph with nothing after it reads as a
# rendering fault rather than as missing data.
seg_dir() {
  local purple short path name
  [ -n "$nc_cwd" ] || return 0
  nc_fg purple; purple=$REPLY
  nc_fg "$NC_COLOR_DIR_SHORT"; short=$REPLY
  path=$(nc_shorten_dir "$nc_cwd" "$purple" "$short")
  tile 90 left purple "${ICON_FOLDER}${NOBOLD}" "$path" bold
  # The last folder is the name; home (a bare ~) and / have none.
  name=${nc_cwd%/}; name=${name##*/}
  case "$path" in *"$name$NOBOLD") nc_shrinks "$name" "${path%"$name$NOBOLD"}" ;; esac
}
