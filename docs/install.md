# Install

nocap needs bash 3.2 or newer (macOS ships it) and `jq`. A Nerd Font is recommended; `icons=plain` works without one. Git is optional: without it the git pill is simply absent.

## As a Claude Code plugin

```
/plugin marketplace add WernerVdM97/nocap
/plugin install nocap@nocap
/nocap:setup
```

`/nocap:setup` shows what it would change, asks, backs up `~/.claude/settings.json` to `settings.json.nocap-<timestamp>.bak`, and writes `statusLine`. The bar appears in your next session. `/nocap:setup --remove` puts back the `statusLine` you had (or removes the key if you had none, keeping a `refreshInterval` if you set one).

## From a terminal

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/nocap/main/install.sh | bash
```

It unpacks a release under `~/.local/share/nocap/<version>`, points `current` at it, links `nocap` into `~/.local/bin` and writes the statusline shim. It never edits Claude Code's settings: it prints the `statusLine` to paste, or you run the setup script it installed:

```sh
nocap setup           # asks, backs up, writes
nocap setup --remove  # undoes it
nocap doctor          # checks the wiring, the colours and the palette
```

Options: `--ref REF` installs a branch or tag instead of the latest release, `--uninstall` removes everything the installer wrote (config in `~/.config/nocap` stays). Run `nocap setup --remove` first if you used it, or `statusLine` is left pointing at nothing.

## Colours inside tmux

Inside tmux Claude Code cuts every colour down to 256, whatever the terminal can do, so a theme's dark blue-greys can turn navy. `nocap setup` therefore also sets [`CLAUDE_CODE_TMUX_TRUECOLOR`](https://code.claude.com/docs/en/env-vars) to `1` under `env` in `settings.json`, unless it is there already. That changes all of Claude Code, not only the statusline. A terminal without 24-bit colour is safe: tmux converts for it. `nocap doctor` says whether it is set, and whether tmux passes full colour on.

## Stable and dev

`main` is stable, and the installer's default is the latest release made from it. `dev` is the cutting edge and may break. To follow it, use `/plugin marketplace add WernerVdM97/nocap#dev` for the plugin, or:

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/nocap/dev/install.sh | bash -s -- --ref dev
```

Run that again to pick up new commits; run the plain installer to go back to stable.

## The shim

`statusLine.command` points at `~/.local/share/nocap/statusline`, a small script that finds the real `bin/nocap` and runs it. It exists so the setting survives plugin updates, whose install folder changes with each version. It looks, in order, at:

1. `NOCAP_HOME`, if set (a checkout of nocap, say).
2. The user-scope `nocap` entry in `~/.claude/plugins/installed_plugins.json`.
3. The newest `~/.claude/plugins/cache/*/nocap/<version>/` that is not marked orphaned.
4. `~/.local/share/nocap/current`, the curl install.

(`CLAUDE_CONFIG_DIR` and `XDG_DATA_HOME` are honoured.) If none is found the bar says `nocap: not installed` rather than going blank. The shim adds about 6 ms to a render. Both `/nocap:setup` and `install.sh` write it; `--remove` and `--uninstall` delete it.

## Updating

Plugin: `/plugin update nocap@nocap`. Terminal: run the installer again; the old version folder is replaced and `current` moves.

## Check it

```sh
echo '{"model":{"display_name":"Opus 4.5"},"context_window":{"used_percentage":12}}' | COLUMNS=100 nocap
```

## Run the tests

`python3 -m unittest discover -s tests -t .` runs the suite, as CI does. `python3 tests/run.py` runs the same tests in a fraction of the time: one process per test file, several at once. Add names to run only the files, classes or tests that contain them. A check that compares the end of the suite with its start sees only its own file here; `discover` covers the whole run.

| Setting | Meaning | Default |
| --- | --- | --- |
| `-j N` or `TEST_JOBS` | test files at once, never more than there are slots | one per core, at most 6 |
| `TEST_SLOTS=N` or `auto` | share N slots with every other run of yours on the machine; `auto` is one per core, at most 6 | off |
| `TEST_SLOTS_DIR` | the folder with the slots | `/tmp/test-slots-<uid>` |

`TEST_SLOTS` helps when several test runs go on at once, in this project or in others: together they never run more test files than there are slots, and they take turns. Use the same number everywhere, as `auto` does: a run with fewer slots can hold up one with more. Any tool can join, the rules are at the top of `tests/run.py`.
