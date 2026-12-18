"""The golden cases: which payload, and the world around it (directories, git, MCP, facts)."""
from tests.fixtures import transcripts as tr

NOW = 1800000000  # the fixed clock (NOCAP_NOW) of every golden render
HOUR = 3600
WIDTHS = (160, 100, 79, 62)

DEFAULT_TRANSCRIPT = {}  # transcripts.lines defaults


def _facts(h5=None, wk=None):
  limits = {}
  if h5:
    limits["h5"] = {"pct": h5[0], "resets_at": h5[1]}
  if wk:
    limits["wk"] = {"pct": wk[0], "resets_at": wk[1]}
  return {"v": 1, "limits": limits}


FACTS_LIVE = _facts((22, NOW + 3 * HOUR), (41, NOW + 3 * 86400))
FACTS_ELAPSED = _facts((90, NOW - 600), (95, NOW - 600))

MCP_MANY = {"claudeAiMcpEverConnected": ["claude.ai Alpha", "claude.ai Beta", "claude.ai Gamma"],
            "projects": {"@HOME@/code/demo": {"disabledMcpServers": ["claude.ai Beta"],
                                              "mcpServers": {"local-a": {}, "local-b": {}}}}}
MCP_NONE = {"claudeAiMcpEverConnected": [], "projects": {"@HOME@/code/demo": {}}}

# name -> options. Missing options mean: payload of the same name, default transcript.
#   transcript  dict for transcripts.lines, or False for no transcript file
#   dirs        directories to create under HOME
#   files       files to touch under HOME
#   git         state of the repository at ~/code/demo
#   claude_json dict written to ~/.claude.json
#   facts       (where, content): "new" is $SWD_STATE_DIR, "old" is ~/.local/state/swd
#   prior       payloads rendered first in the same runtime dir (session latches)
CASES = {
  "fresh": {},
  "mid": {},
  "window_elapsed": {},
  "limits_hot": {},
  "limits_cool": {},
  "limits_mid": {},
  "limits_five_only": {},
  "limits_week_only": {},
  "limits_bogus_reset": {},
  "limits_ctx_full": {},
  "ctx_60": {},
  "ctx_85": {},
  "cache_cold": {},
  "cache_no_ratio": {},
  "cache_off": {},
  "cache_unreported": {},
  "cache_hit_low": {},
  "cache_hit_mid": {},
  "billed": {},
  "billed_zero": {},
  "billed_no_cost": {},
  "billed_latched": {"prior": ["billed_latched_prior"]},
  "effort_low": {},
  "effort_medium": {},
  "effort_high": {},
  "effort_xhigh": {},
  "effort_max": {},
  "effort_unknown": {},
  "effort_none": {},
  "thinking_off": {},
  "ultracode": {"transcript": {"ultra": "enter"}},
  "ultra_exit": {"transcript": {"ultra": "enter_exit"}},
  "ultra_not_xhigh": {"transcript": {"ultra": "enter"}},
  "model_prefixed": {},
  "vim_normal": {},
  "vim_insert": {},
  "vim_visual": {},
  "vim_visual_line": {},
  "vim_other": {},
  "mcp_many": {"claude_json": MCP_MANY},
  "mcp_none": {"claude_json": MCP_NONE},
  "missing_all": {},
  "missing_model_only": {},
  "missing_cwd": {},
  "missing_context": {},
  "no_transcript_file": {},
  "only_cwd": {},
  "dir_home": {},
  "dir_long": {"dirs": ["work/clients/acme-industries/platform/services/billing-api/src",
                        "work/clients/acme-industries/platform/services/billing-web",
                        "work/clients/acme-industries/platform/tools",
                        "work/clients/acme-industries/archive",
                        "work/clients/acme-labs", "work/clients/beta-corp", "work/personal"]},
  "dir_unique": {"dirs": ["work/clients/acme-labs/gateway", "work/clients/acme-industries",
                          "work/clients/beta-corp", "work/shared"]},
  "dir_anchor": {"dirs": ["work/clients/zephyr-works/monorepo/packages/ui",
                          "work/clients/zephyr-labs"],
                 "files": ["work/clients/zephyr-works/monorepo/package.json"]},
  "dir_outside": {},
  "dir_dot": {"dirs": [".config/example/sub", ".config/other", ".cache"]},
  "git_clean": {"git": "clean"},
  "git_dirty": {"git": "dirty"},
  "git_ahead": {"git": "ahead"},
  "git_behind": {"git": "behind"},
  "git_long_branch": {"git": "long_branch"},
  "facts_new": {"facts": ("new", FACTS_LIVE)},
  "facts_old": {"facts": ("old", FACTS_LIVE)},
  "facts_fresher": {"facts": ("new", FACTS_LIVE)},
  "facts_stale": {"facts": ("new", FACTS_LIVE)},
  "facts_elapsed": {"facts": ("new", FACTS_ELAPSED)},
  "facts_bad_json": {"facts": ("new", "not json at all")},
  "tokens_big": {"transcript": {"messages": [(300000, 200000, 2400000, 60000),
                                             (310000, 0, 2300000, 63456)]}},
  "tokens_boundary": {"transcript": {"messages": [(999499, 0, 0, 9960)], "dup": False}},
  "tokens_payload_only": {},
}
