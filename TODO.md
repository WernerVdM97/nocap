# TODO

Tick items rather than renumbering.

## Bugs

- [x] nocap does not re-render for subagents (the bar stays on the parent's numbers while a subagent works). Find which statusline events fire for subagents and whether nocap's cache hides the change. Finding (22 Dec 2026, Claude Code 2.1.355): a Claude Code limit, not nocap's cache, because nocap has none and recomputes on every run. (1) No update trigger fires for subagents: the [statusline docs](https://code.claude.com/docs/en/statusline#when-the-status-line-updates) list none, say the triggers "can go quiet" while a coordinator waits on background subagents, and offer only `refreshInterval`. Watched live for 4.5 minutes with three subagents working: the bar ran only on the 60 s `refreshInterval` ticks. (2) A tick shows the parent's numbers anyway: `prompt_cache` and `effort` are documented as main conversation only, no field describes a running subagent, and subagent usage goes to `<session>/subagents/*.jsonl`, not the `transcript_path` that `tokens` sums. (3) `subagentStatusLine` only styled the rows of the agent panel, and the changelog lists it as removed in 2.1.323. Decided 22 Dec 2026: parent only, so the bar keeps the parent's own numbers and this is closed
- [x] The last pill is cut by one cell at some widths (`37% ` shows as `37…` on the 7d pill). On a single row, when the right group exactly fills the space left, `nc_print` works out `pad` as 0 and then forces it to 1 (`lib/core.sh:566`), so the row is one cell wider than `cols - 4` and Claude Code cuts it. Reproduce: the `mid` and `limits_hot` cases at `COLUMNS=81` and `85`. Fix: take the one-cell gap off `budget` when not stacked, so a pill is shed instead. Test: `test_goldens_end_in_one_newline_per_row_and_fit_the_width` only counts rows, so assert the printed width too, across a range of widths. Fixed 22 Dec 2026: the gap now comes off `budget`, and `WidthTest` (`tests/test_core.py`) checks every width from 50 to 120. The `dir_anchor` goldens at 100 had the extra cell frozen in, so they were regenerated and are listed in `BASELINE_OVERFLOWS` as a known difference from the reference script
- [x] On two stacked rows, a very long branch name still overflows the width (found 22 Dec 2026, older than the pill fix). Fixed 22 Dec 2026: the left group was never measured against its row. Now the branch, then the directory, is shortened with `…`, and only then do left pills drop by rank (`nc_fit_left` in `lib/core.sh`); wide characters count as two cells. A single row does the same once the right group is down to the pills that never drop

## Features

- [ ] Invert the colour styles of the tokens sent and received (`segments/tokens.sh`)
- [ ] Compaction details in the Claude bar (the pi half is tracked elsewhere). Scope: show that a compaction happened or is running, and its effect on context (`segments/ctx.sh`); decide what to show before building
- [ ] Cost bar and `/usage` update. The scope is not clear from the note: check whether it means `segments/cost.sh`, `5h.sh` and `7d.sh`, or a doc, then split or drop

## Follow-ups from the extract review

- [x] NF1: swarmdeck's Nerd glyph (U+F0BC9) is also nocap's model glyph (`segments/model.sh`), so the optional swd segment looks like a second model pill. Needs a glyph choice from you; the swd side is in swarmdeck's TODO.md. Decided 22 Dec 2026: keep both glyphs
- [ ] NF3: no plugin icon, `claude plugin validate` warns `ICON_MISSING`
- [ ] Recolour from the 16 hues plus roles where nocap still uses its own names (phase 5)

## Release

- [ ] Re-run the macOS CI job (one run never got a runner), then fast-forward `main` from `dev` and release `v0.1.0`+ with a GitHub release. Your push and your call.

## Left behind on purpose

Config in the dotfiles, not nocap code, so they are tracked there: point nocap at the shared theme (`palette=` in `nocap.conf`), add the optional swd pill to `left` or `right`, switch `NOCAP_REF` to `main` or a tag, and the pi status bar.
