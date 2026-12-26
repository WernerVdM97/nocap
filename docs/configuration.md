# Configuration

nocap reads `~/.config/nocap/nocap.conf` (`$XDG_CONFIG_HOME/nocap/nocap.conf`), or the file named by `NOCAP_CONFIG`. With no file it renders with the defaults below.

The file is parsed, never run. One `KEY=value` per line. `#` starts a comment only at the start of a line, so a value can hold one. Keys are case-insensitive, the last duplicate wins, a line that is not `KEY=value` is skipped, unknown keys are ignored and a value that does not fit its key falls back to the default.

## Keys

| Key | Values | Default | Meaning |
| --- | --- | --- | --- |
| `left` | segment names | `vim dir git` | segments on the left, in order |
| `right` | segment names | `mcp ctx model cache tokens cost 5h 7d` | segments on the right, in order |
| `wrap` | `stack`, `shed`, `truncate` | `stack` | what a narrow terminal does, see below |
| `narrow_cols` | number | `80` | below this width `wrap=stack` uses two rows |
| `icons` | `nerd`, `plain` | `nerd` | Nerd Font glyphs, or ordinary Unicode |
| `palette` | path | huemax's current theme | palette file, see below; `NOCAP_PALETTE` wins |
| `transcript` | `on`, `off` | `on` | read session totals and the ultracode marker from the transcript; `off` uses the payload's figures |
| `anchor_files` | file names | `.git .ruby-version .shorten_folder_marker package.json` | a directory holding one of these is never shortened |
| `color_bar` | colour | `on_accent` | the bar's background, and the text on filled blocks; inside tmux Claude Code cuts colours down to 256, so a dark blue-grey can turn navy: `on_accent` does not |
| `color_dir_short` | colour | `fg_mute` | the shortened part of a directory |
| `color_git_clean` | colour | `ok` | branch name and commits behind |
| `color_git_conflict` | colour | `error` | conflicted files |
| `color_git_staged` | colour | `ok` | staged files |
| `color_git_modified` | colour | `warn` | edited files |
| `color_git_untracked` | colour | `info` | untracked files |
| `color_git_ahead` | colour | `orange` | commits ahead |
| `color_git_stash` | colour | `blue` | stashes |

Segment names are letters, digits and underscores. Listing `left` or `right` takes exactly what you list, so a segment you leave out is not drawn. With neither key set, segments from the user and provider folders also run, after the bundled ones ([segments.md](segments.md)).

A colour is a hue name (`red`, `coral`, `orange`, `amber`, `yellow`, `lime`, `green`, `teal`, `cyan`, `sky`, `blue`, `indigo`, `purple`, `magenta`, `pink`, `rose`), a role name (`bg_sunk`, `bg`, `surface_1` to `surface_3`, `border`, `fg`, `fg_dim`, `fg_mute`, `fg_faint`, `on_accent`, `accent`, `ok`, `warn`, `error`, `info`, `muted`) or `#rrggbb`. Anything else is ignored and the default stays.

The defaults follow meaning: a shortened directory prefix is de-emphasised text (`fg_mute`), clean and staged map to `ok`, edited and untracked to `warn` and `info`, a conflict is an `error`, ahead (waiting to be pushed) is the orange of "act on this", and a stash is set aside at the blue of the wheel.

## Wrapping

- `stack`: below `narrow_cols` the left group gets a row and the right group the row below it. Either way the right group sheds its lowest ranks until it fits. A left group that is still too wide shortens the branch, then the directory, with `…`, and only then sheds by rank ([segments.md](segments.md)).
- `shed`: always one row; the right group sheds its lowest ranks until it fits beside the left group.
- `truncate`: always one row and nothing is dropped; Claude Code cuts what does not fit.

Model and context never drop.

## Palette

Without a `palette` key or `NOCAP_PALETTE`, nocap reads the current [huemax](https://github.com/WernerVdM97/hue-maxxing) theme, `${XDG_STATE_HOME:-~/.local/state}/huemax/current/palette.env`, so `huemax set <name>` recolours the statusline on its next render. Without huemax it uses Catppuccin Mocha. A palette file holds `name=#rrggbb` lines (also `name = "#rrggbb"`), `#` comments and an optional `mode=dark|light`. It takes the hue and role names above; `nocap doctor` lists the ones it does not know. A missing name keeps its Catppuccin Mocha value, but a role follows its hue when the file has that: `accent` is `orange`, `ok` `green`, `warn` `yellow`, `error` `red`, `info` `cyan`, `muted` `fg_mute` and `on_accent` `bg_sunk`.

Palettes with other names, such as Catppuccin's (`mauve`, `surface0`), Omarchy's or base16, are [huemax's to translate](https://github.com/WernerVdM97/hue-maxxing/blob/main/docs/themes.md#palettes-from-elsewhere): save the file as `~/.config/huemax/themes/<name>/colors.toml` (`base16.yaml` for a base16 scheme), run `huemax set <name>` and remove `palette`. nocap used to read Catppuccin's names itself, and a `bar` colour. It now leaves a file with both `base` and `text` alone and uses its own colours, and `nocap doctor` says so. For the bar use `color_bar`.

## Environment

| Variable | Meaning |
| --- | --- |
| `NOCAP_CONFIG` | config file to use instead of the default path |
| `NOCAP_PALETTE` | palette file; wins over the `palette` key |
| `NOCAP_NOW` | clock override in epoch seconds, for tests |
| `SWD_STATE_DIR` | where swarmdeck keeps `facts.json` (limits and cache); default `${XDG_STATE_HOME:-~/.local/state}/swarmdeck`, falling back to the old `~/.local/state/swd` when unset |
| `XDG_RUNTIME_DIR` | session records live in `nocap-sessions` here (else `$TMPDIR`, else `/tmp`) |
