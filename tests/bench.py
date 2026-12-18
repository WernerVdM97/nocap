"""Render benchmark: one busy fixture with a generated 10 MB transcript, 20 renders, median.

  python3 -m tests.bench          prints the figures

Claude Code debounces the statusline at 300 ms and cancels slower runs; the budget is 200 ms.
The renders go through the statusline shim, as a real session does.
The world is a git repository with a dirty tree, MCP servers, swarmdeck facts, both limit
windows, a warm cache and the transcript, so every optional read is exercised.
"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

import tests as suite
from tests import golden
from tests import harness as h
from tests.fixtures import cases as fx
from tests.fixtures import transcripts as tr
from tests.helpers import world, write

TRANSCRIPT_BYTES = 10 * 1024 * 1024
RUNS = 20
BUDGET_MS = 200

_cache = {}


def setup():
  """Build the world once; returns (env, stdin text)."""
  if "world" in _cache:
    return _cache["world"]
  home, extra = world()
  golden.build_git(home, "dirty")
  write(home + "/.claude.json", json.dumps(
    {"claudeAiMcpEverConnected": ["a", "b", "c"],
     "projects": {home + "/code/demo": {"mcpServers": {"x": {}, "y": {}}}}}))
  write(home + "/swd-state/facts.json", json.dumps(fx.FACTS_LIVE))
  path = golden.transcript_path(home)
  os.makedirs(os.path.dirname(path), exist_ok=True)
  tr.write_sized(path, TRANSCRIPT_BYTES)
  text = golden.read_payload("git_dirty", home)
  extra = dict(extra, COLUMNS="160")
  _cache["world"] = (extra, text)
  return _cache["world"]


def install_shim(extra):
  """The shim as `/nocap:setup` leaves it, with the plugin recorded under the user scope: the
  slowest lookup, since it needs a jq call to find bin/nocap."""
  home = extra["HOME"]
  dest = os.path.join(home, ".local", "share", "nocap", "statusline")
  os.makedirs(os.path.dirname(dest), exist_ok=True)
  shutil.copy(os.path.join(h.ROOT, "scripts", "statusline-shim.sh"), dest)
  os.chmod(dest, 0o755)
  write(home + "/.claude/plugins/installed_plugins.json", json.dumps(
    {"version": 2, "plugins": {"nocap@nocap": [{"scope": "user", "installPath": h.ROOT}]}}))
  return dest


def measure(runs=RUNS, shim=True):
  """Wall times in milliseconds of `runs` renders (after one warm-up); through the shim unless
  `shim` is false."""
  extra, text = setup()
  env = h.env(extra)
  cmd = [install_shim(extra)] if shim else [h.NOCAP]
  if os.environ.get("NOCAP_BASH"):
    cmd = [os.environ["NOCAP_BASH"]] + cmd
  times = []
  for n in range(runs + 1):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, input=text.encode(), env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=60)
    dt = (time.perf_counter() - t0) * 1000
    if p.returncode or not p.stdout:
      raise RuntimeError("render failed: %r" % p.stderr)
    if n:
      times.append(dt)
  return times


def main():
  size = os.path.getsize(golden.transcript_path(setup()[0]["HOME"])) / 1048576.0
  for label, shim in (("direct", False), ("via the shim", True)):
    times = measure(shim=shim)
    print("transcript %.1f MB, %d renders %s: median %.0f ms, min %.0f, max %.0f (budget %d ms)"
          % (size, len(times), label, statistics.median(times), min(times), max(times), BUDGET_MS))


if __name__ == "__main__":
  main()
