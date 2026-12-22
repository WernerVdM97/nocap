---
description: Wire the nocap statusline into your Claude Code settings, with full colour inside tmux, or take it out with --remove
argument-hint: "[--remove]"
allowed-tools: Bash(bash:*)
---

Set up the nocap statusline. Run the plan first, show the user what it says, and ask whether to go ahead. Only after they say yes, run the same command again with `--yes` added. Do not edit any settings file yourself.

Plan (changes nothing):

!`bash "${CLAUDE_PLUGIN_ROOT}/scripts/setup.sh" --plan $ARGUMENTS`

If the plan reports an error, or says there is nothing to do, show it and stop. Otherwise ask the user to confirm. On yes, run:

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/setup.sh" --yes $ARGUMENTS`

Then tell the user what changed, including the backup path, and that the new statusline appears on the next Claude Code session or after a restart.
