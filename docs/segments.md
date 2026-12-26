# Segments

Every pill in the bar is a segment: a bash function `seg_<name>` that registers one or more tiles. The bundled ones live in `segments/`. Yours go in `~/.config/nocap/segments/<name>.sh`.

## Where segments load from

1. Bundled: `segments/*.sh` in the nocap folder.
2. Provider segments, installed by other tools: `${XDG_DATA_HOME:-~/.local/share}/nocap/segments/*.sh`.
3. User segments: `${XDG_CONFIG_HOME:-~/.config}/nocap/segments/*.sh`.

Later files win: a user file that defines `seg_git` replaces the bundled one. The file name decides the segment name (`my-host.sh` is `my_host`; letters, digits and underscores only), and the file must define `seg_<name>`. A provider or user file is first sourced in a subshell: one that does not parse, exits non-zero when sourced, or defines no `seg_<name>` is skipped and never breaks the bar. A file should therefore only define functions and print nothing.

A segment runs when its name is in `left` or `right` ([configuration.md](configuration.md)). With neither key set, provider and user segments that are not listed run after the listed ones; set a list and it is taken exactly.

[swarmdeck](https://github.com/WernerVdM97/swarmdeck) ships one: `swd integration nocap > ~/.local/share/nocap/segments/swd.sh` adds a `swd` pill with the state and counts of your other agents.

## The tile functions

```sh
tile      RANK SIDE COLOR ICON TEXT [bold]   # coloured text on the bar
tile_fill RANK SIDE COLOR TEXT               # a block: COLOR is the fill, the bar colour is the text (bold)
tile_raw  RANK SIDE STRING                   # a finished string, for mixed styles
```

- `SIDE` is `left` or `right`. Tiles appear in the order the segments run.
- `COLOR` is a hue or role name, see below.
- `ICON` may be empty. Use the `ICON_*` variables for the bundled glyphs so `icons=plain` works; for your own, branch on `$NC_ICONS` (`nerd` or `plain`).
- `tile` draws one space of padding each end: `" ICON TEXT "`. `tile_raw` draws exactly what you give it, so add your own padding and finish with `${RST}`.
- Inside strings, escapes stay literal text (`\033[...m`), interpreted once by the final `printf %b`. Use the variables `RST`, `BOLD`, `NOBOLD`, `ITAL`, `NOITAL`, and `nc_fg NAME` / `nc_bg NAME`, which set `REPLY` to the foreground or background escape. `NC_BG` is the bar's own background escape.
- `nc_shrinks NAME`, called right after a left tile, lets a row that is too wide shorten `NAME` (text in that tile) with `…` before a left pill drops. It keeps the start, at least 12 cells of it; the lowest rank is shortened first.
- Two plain pills side by side (both starting with `NC_BG`) are joined with one space instead of two. A fill keeps its padding.

### Ranks

On the right, a narrow terminal drops the lowest rank first. A rank of 90 or more never drops. The bundled right side:

| Segment | Rank | Drops |
| --- | --- | --- |
| `mcp` | 20 | first |
| `cache` | 45 | |
| `cost` | 60 | |
| `tokens` | 70 | |
| `5h` | 80 | |
| `7d` | 85 | |
| `ctx` | 90 | never |
| `model` | 90 | never |

Tiles on the left drop only when the left group is still too wide after its names are shortened: `vim` (60) goes first, then `git` (70); `dir` (90) stays. On a single row that starts once the right group is down to the pills that never drop.

`wrap=stack` and `wrap=shed` drop by rank; `wrap=truncate` drops nothing ([configuration.md](configuration.md)).

### Colours

A hue: `red`, `coral`, `orange`, `amber`, `yellow`, `lime`, `green`, `teal`, `cyan`, `sky`, `blue`, `indigo`, `purple`, `magenta`, `pink`, `rose`. A role: `bg_sunk`, `bg`, `surface_1` to `surface_3`, `border`, `fg`, `fg_dim`, `fg_mute`, `fg_faint`, `on_accent`, `accent`, `ok`, `warn`, `error`, `info`, `muted`. Names resolve through the palette, so a theme recolours your segment for free. An unknown name gets the terminal's default colour.

`nc_fg` and `nc_bg` also take `#rrggbb`. Use it in your own segments when you need an exact colour; prefer names in anything you share.

## The data a segment can read

All of these are set before any segment runs. Every one can be empty: check before you use it.

| Variable | Holds |
| --- | --- |
| `nc_cwd`, `nc_projdir` | current and project directory |
| `nc_model` | model display name |
| `nc_effort` | effort level (`ultracode` when the transcript says so) |
| `nc_thinking` | `on` or `off` |
| `nc_used_pct` | context used, percent |
| `nc_five_pct`, `nc_week_pct` | 5-hour and 7-day window used, percent (payload, else swarmdeck's facts) |
| `nc_five_reset`, `nc_week_at` | when the 5-hour and 7-day windows reset, epoch seconds (the latter as the payload gave it) |
| `nc_cache_hit`, `nc_cache_exp`, `nc_cache_warm`, `nc_cache_obs` | prompt-cache hit ratio, expiry (epoch), warm and observed flags |
| `nc_cost` | session cost, USD |
| `nc_tok_in`, `nc_tok_out` | session token totals (transcript, else payload) |
| `nc_session`, `nc_transcript` | session id, transcript path |
| `nc_vim` | vim mode (empty unless vim mode is on) |
| `nc_f_ctx`, `nc_f_5h`, `nc_f_7d` | whole percent, ready to print |
| `nc_f_hit`, `nc_f_cost` | cache hit percent; cost with two decimals |
| `nc_f_in`, `nc_f_out` | tokens as `3.1k`, `32k`, `1.2M` |
| `nc_f_cache_left`, `nc_f_5h_left` | time until the cache goes cold or the window resets (`<1m`, `45m`, `1.5h`, `4d`) |
| `NC_NOW` | the clock, epoch seconds (override with `NOCAP_NOW`) |
| `NC_ICONS` | `nerd` or `plain` |
| `NC_INPUT` | the raw payload JSON, if you need a field nocap does not read |

Two reads are lazy, so a segment that does not need them does not pay for them: call `nc_billing` and then read `nc_on_demand` (non-empty when usage is billed per request), and call `nc_mcp_load` and then read `nc_mcp_count`.

## Bundled segments

`vim` (left, rank 60) is the extra one: it shows only while vim mode is on, as a fill coloured by mode (`NORMAL` green, `INSERT` orange, `VISUAL` purple, anything else red; `VISUAL LINE` shows as `V-LINE`). Claude Code sends the mode only then, and nocap's pill replaces its own indicator (set `statusLine.hideVimModeIndicator` if you want it gone).

`dir` shortens the path to the shortest unique prefix, keeping the last folder in full, and never shortens a folder that holds one of the `anchor_files` (default `.git .ruby-version .shorten_folder_marker package.json`). The dimmed part takes `color_dir_short`. `git` shows branch, behind, ahead, stashes, conflicts, staged, edited and untracked, in the `color_git_*` colours. A branch too long for the row keeps its start and ends in `…` (`feature/very-lo…`); if that is not enough, the path loses its first folders (`…/api/src`) and then the end of its last one. The rest are `mcp`, `ctx`, `model`, `cache`, `tokens`, `cost` (only when billed per request), `5h` and `7d`.

## An example

A hostname pill on the left, after the directory. Save as `~/.config/nocap/segments/host.sh`:

```sh
seg_host() {
  tile 5 left cyan "" "$(hostname -s)"
}
```

and list it: `left=vim dir git host`. A pill with two colours uses `tile_raw`; list it as `right=tag ctx model`:

```sh
seg_tag() {
  local dim hot
  nc_fg fg_mute; dim=$REPLY
  nc_fg orange; hot=$REPLY
  tile_raw 30 right "${NC_BG}${dim} on ${hot}${BOLD}${nc_model}${NOBOLD} ${RST}"
}
```

Keep a segment fast: it runs on every render, and Claude Code cancels a render that takes longer than 300 ms. Write for bash 3.2 (no associative arrays, no `mapfile`).
