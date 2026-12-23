# TODO

Tick items rather than renumbering.

## Bugs

None open.

## Features

- [ ] Invert the colour styles of the tokens sent and received (`segments/tokens.sh`)
- [ ] Compaction details in the Claude bar (the pi half is tracked elsewhere). Scope: show that a compaction happened or is running, and its effect on context (`segments/ctx.sh`); decide what to show before building
- [ ] Cost bar and `/usage` update. The scope is not clear from the note: check whether it means `segments/cost.sh`, `5h.sh` and `7d.sh`, or a doc, then split or drop

## Follow-ups from the extract review

- [ ] NF3: no plugin icon, `claude plugin validate` warns `ICON_MISSING`
- [x] Recolour from the 16 hues plus roles where nocap still uses its own names (phase 5). `lib/palette.sh` and the bar were the last ones

## Release

- [x] Re-run the macOS CI job (one run never got a runner), then fast-forward `main` from `dev` and release `v0.1.0`+ with a GitHub release. Your push and your call.

## Left behind on purpose

Config in the dotfiles, not nocap code, so they are tracked there: point nocap at the shared theme (`palette=` in `nocap.conf`), add the optional swd pill to `left` or `right`, switch `NOCAP_REF` to `main` or a tag, and the pi status bar.
