# nocap

A Claude Code statusline that tells it straight: what this session is, what it has spent, and how far you are from your cap. No cap.

## Features

- Model, effort and thinking at a glance, ultracode included.
- Context fill and both subscription windows, coloured by how close you are to the wall.
- Prompt-cache hit rate with a countdown until it goes cold.
- Real session token totals from the transcript, not just the last response.
- A running price only when you pay per request.
- Narrow terminal? It drops the least useful segments first. Model and context never go.
- Extensible: drop a segment into `~/.config/nocap/segments/`.

## Install

```
/plugin marketplace add WernerVdM97/nocap
/plugin install nocap@nocap
/nocap:setup
```

Or from a terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/nocap/main/install.sh | bash
```

`nocap doctor` checks the setup. Needs bash and jq. A Nerd Font is recommended; `icons=plain` works without one. Details: [docs/install.md](docs/install.md).

## Configuration

`~/.config/nocap/nocap.conf`, one `KEY=value` per line: [docs/configuration.md](docs/configuration.md). Writing segments: [docs/segments.md](docs/segments.md).

## Works with

[swarmdeck](https://github.com/WernerVdM97/swarmdeck): limits stay right from the first second of a new session.

[hue-maxxing](https://github.com/WernerVdM97/hue-maxxing): `huemax set <name>` recolours the statusline, with no config.

## Credits

Layout inspired by [powerlevel10k](https://github.com/romkatv/powerlevel10k).

## License

[MIT](LICENSE)
