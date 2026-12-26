# shellcheck shell=bash disable=SC2154
# Branch and working-tree counters. Not bold; the branch name alone is italic.
# Colours come from the color_git_* config keys (clean also colours the branch and behind).

seg_git() {
  local c_clean c_conf c_staged c_mod c_new c_out c_stash branch="" conflicts=0 staged=0 modified=0 untracked=0 ahead=0 behind=0 stashes=0 line ab x y out status
  # Guarded on a non-empty cwd: `git -C ""` does not fail, it silently falls back to the
  # directory the status line itself was spawned in, so a payload with no cwd would report some
  # other repo's branch as if it were the session's.
  # --no-optional-locks is a git-level flag, so it must precede the subcommand. Behind it,
  # `git status --porcelain --no-optional-locks` errors out and the counters silently stay zero.
  [ -n "$nc_cwd" ] || return 0
  # Porcelain v2 for its `# branch.ab +A -B` header, which v1 has no form of, and `# branch.head`,
  # which saves asking for the branch separately. Entries mark an unchanged side with "." where
  # v1 used a space. One git start-up is most of what this segment costs.
  if status=$(git --no-optional-locks -C "$nc_cwd" status --porcelain=v2 --branch 2>/dev/null); then
    while IFS= read -r line; do
      case "$line" in
        '# branch.head '*)
          branch=${line#'# branch.head '} ;;
        '# branch.ab '*)
          ab=${line#\# branch.ab +}; ahead=${ab%% *}; behind=${ab##*-}
          case "$ahead$behind" in ''|*[!0-9]*) ahead=0; behind=0 ;; esac ;;
        '? '*)
          untracked=$(( untracked + 1 )) ;;
        'u '*)
          conflicts=$(( conflicts + 1 )) ;;
        [12]' '*)
          x="${line:2:1}"; y="${line:3:1}"
          [ "$x" != "." ] && staged=$(( staged + 1 ))
          [ "$y" != "." ] && modified=$(( modified + 1 )) ;;
      esac
    done <<< "$status"
    [ "$branch" = "(detached)" ] && branch=""
  else
    # No work tree (a bare repository, the .git folder itself) or no repository at all.
    git --no-optional-locks -C "$nc_cwd" rev-parse --git-dir >/dev/null 2>&1 || return 0
    branch=$(git --no-optional-locks -C "$nc_cwd" symbolic-ref --short HEAD 2>/dev/null)
  fi
  [ -n "$branch" ] || branch=$(git --no-optional-locks -C "$nc_cwd" rev-parse --short HEAD 2>/dev/null)
  [ -n "$branch" ] || return 0
  # Not `status --show-stash`: porcelain v2 only reports it from git 2.35, past Ubuntu 22.04's
  # 2.34, and is silent rather than failing before that.
  stashes=$(git --no-optional-locks -C "$nc_cwd" rev-list --walk-reflogs --count refs/stash 2>/dev/null)
  case "$stashes" in ''|*[!0-9]*) stashes=0 ;; esac

  nc_fg "$NC_COLOR_GIT_CLEAN"; c_clean=$REPLY
  nc_fg "$NC_COLOR_GIT_CONFLICT"; c_conf=$REPLY
  nc_fg "$NC_COLOR_GIT_STAGED"; c_staged=$REPLY
  nc_fg "$NC_COLOR_GIT_MODIFIED"; c_mod=$REPLY
  nc_fg "$NC_COLOR_GIT_UNTRACKED"; c_new=$REPLY
  nc_fg "$NC_COLOR_GIT_AHEAD"; c_out=$REPLY
  nc_fg "$NC_COLOR_GIT_STASH"; c_stash=$REPLY
  out="${NC_BG}${c_clean} ${ICON_BRANCH} ${ITAL}${branch}${NOITAL}"
  [ "$behind"    -gt 0 ] && out+=" ${c_clean}${ICON_BEHIND} ${behind}"
  [ "$ahead"     -gt 0 ] && out+=" ${c_out}${ICON_AHEAD} ${ahead}"
  [ "$stashes"   -gt 0 ] && out+=" ${c_stash}${ICON_STASH} ${stashes}"
  [ "$conflicts" -gt 0 ] && out+=" ${c_conf}${ICON_CONFLICT} ${conflicts}"
  [ "$staged"    -gt 0 ] && out+=" ${c_staged}${ICON_STAGED} ${staged}"
  [ "$modified"  -gt 0 ] && out+=" ${c_mod}${ICON_MODIFIED} ${modified}"
  [ "$untracked" -gt 0 ] && out+=" ${c_new}${ICON_UNTRACKED} ${untracked}"
  tile_raw 70 left "${out} ${RST}"
  nc_shrinks "$branch"
}
