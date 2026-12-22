<div align="center">

<h1>🧢<br>nocap</h1>

**A Claude Code statusline that tells it straight.**

What this session is, what it has spent, and how far you are from your cap.<br>
No cap.

<img alt="bash 3.2 or later" src="https://img.shields.io/badge/bash-3.2%2B-89b4fa?style=flat-square&labelColor=1e1e2e">
<img alt="Needs jq" src="https://img.shields.io/badge/needs-jq-a6e3a1?style=flat-square&labelColor=1e1e2e">
<img alt="Runs on macOS and Linux" src="https://img.shields.io/badge/runs%20on-macOS%20%C2%B7%20Linux-cba6f7?style=flat-square&labelColor=1e1e2e">
<a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-fab387?style=flat-square&labelColor=1e1e2e"></a>

[Install](#install) · [Make it yours](#make-it-yours) · [Works with](#works-with) · [Docs](#docs)

<img src="docs/assets/hero.png" alt="Five nocap statuslines: a new session, a busy one, one close to its limits, one whose cache went cold, and one that pays per request" width="100%">

<sub>On the right: MCP servers, context, model and effort, cache hits and time left, tokens up and down, 5-hour limit, 7-day limit.</sub>

</div>

## Why

<table>
<tr>
<td width="33%" valign="top">

### 🌡️ How close is the wall

Context and both limit windows, warmer as they fill.

</td>
<td width="33%" valign="top">

### 🧊 Cache countdown

The hit rate, and the minutes left until your prompt cache goes cold.

</td>
<td width="33%" valign="top">

### 🧮 Real totals

Tokens for the whole session, summed from the transcript.

</td>
</tr>
<tr>
<td valign="top">

### 💸 A price when it counts

Only shown when you pay per request.

</td>
<td valign="top">

### 📐 Fits anywhere

Narrow terminal? The least useful pills go first. Model and context never do.

</td>
<td valign="top">

### 🧩 Your own pills

One bash function in one file, and it is on the bar.

</td>
</tr>
</table>

## Install

In Claude Code:

```
/plugin marketplace add WernerVdM97/nocap
/plugin install nocap@nocap
/nocap:setup
```

Or from a terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/nocap/main/install.sh | bash
nocap setup
nocap doctor
```

Setup shows what it will change, asks, and backs up your settings first. Updating, removing and the dev channel: [docs/install.md](docs/install.md).

## Make it yours

`~/.config/nocap/nocap.conf` picks the pills and their order:

```ini
left=dir git host
right=ctx model cache 5h 7d
icons=plain
```

`host` is not built in. This makes it, in `~/.config/nocap/segments/host.sh`:

```sh
seg_host() {
  tile 5 left cyan "" "$(hostname -s)"
}
```

<p align="center">
<img src="docs/assets/widths.png" alt="The same session at 126, 100, 64 and 44 columns, and with plain icons" width="100%">
<br>
<sub>One session, five ways. <code>icons=plain</code> needs no Nerd Font.</sub>
</p>

## Works with

| | |
| --- | --- |
| 👾 [swarmdeck](https://github.com/WernerVdM97/swarmdeck) | the dashboard for all your agents; limits are right from the first second of a new session |
| 💍 [tmux-onebar](https://github.com/WernerVdM97/tmux-onebar) | the tmux bar, in the same colours |
| 🎨 [hue-maxxing](https://github.com/WernerVdM97/hue-maxxing) | one theme for all of it; `huemax set nord` and nocap follows |

<p align="center">
<img src="docs/assets/themes.png" alt="The statusline in Catppuccin Mocha, Nord and Gruvbox" width="100%">
</p>

## Docs

| | |
| --- | --- |
| [Install](docs/install.md) | plugin, terminal, full colour in tmux, uninstall |
| [Configuration](docs/configuration.md) | every key, wrapping, palette |
| [Segments](docs/segments.md) | the built-in pills, and writing your own |

## Credits

Layout inspired by [powerlevel10k](https://github.com/romkatv/powerlevel10k).

## Licence

[MIT](LICENSE)
