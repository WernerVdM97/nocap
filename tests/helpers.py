"""Small helpers shared by the behaviour tests: a fresh isolated home and a minimal payload."""
import json
import os
import re
import tempfile
import unicodedata

import tests as suite
from tests import golden
from tests.fixtures import cases as fx

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(out):
  return ANSI.sub("", out)


def cells(text):
  """Terminal cells `text` takes: two for a wide character, none for a combining mark."""
  return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
             for c in text)


def world():
  """A fresh isolated home; returns (home, env overrides)."""
  home = os.path.realpath(tempfile.mkdtemp(prefix="core-", dir=suite.ROOT))
  extra = {"HOME": home, "XDG_CONFIG_HOME": home + "/.config", "XDG_STATE_HOME": home + "/.local/state",
           "XDG_DATA_HOME": home + "/.local/share", "XDG_RUNTIME_DIR": home + "/run",
           "TMPDIR": home + "/tmp", "SWD_STATE_DIR": home + "/swd-state", "COLUMNS": "160",
           "NOCAP_NOW": str(fx.NOW), "NOCAP_PALETTE": golden.PALETTE}
  os.makedirs(home + "/run")
  os.makedirs(home + "/tmp")
  return home, extra


def merge_conflict(home):
  """The clean demo repo, stopped in a merge with a.txt conflicted."""
  golden.build_git(home, "clean")
  repo = home + "/code/demo"
  g = lambda *a, **k: golden._git(home, repo, *a, **k)
  g("checkout", "-q", "-b", "other")
  write(repo + "/a.txt", "theirs\n")
  g("commit", "-q", "-am", "theirs")
  g("checkout", "-q", "main")
  write(repo + "/a.txt", "ours\n")
  g("commit", "-q", "-am", "ours")
  g("merge", "-q", "other", check=False)
  return repo


def payload(**over):
  d = {"session_id": "00000000-0000-4000-8000-000000009001", "cwd": "/opt/x",
       "workspace": {"current_dir": "/opt/x"}, "model": {"display_name": "Opus 4.5"},
       "context_window": {"used_percentage": 10}}
  d.update(over)
  return json.dumps(d)


def write(path, text):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, "w") as f:
    f.write(text)
  return path


# Nerd Font code point -> the plain glyph used by icons=plain (as strings, never raw glyphs).
NERD_TO_PLAIN = [(0xF024B, "\u25a3"), (0xF126, "\u2387"), (0xF01A, "\u2193"), (0xF0EE, "\u2191"),
                 (0xF51E, "\u2261"), (0xF071, "~"), (0xF055, "+"), (0xF06A, "!"), (0xF059, "?"),
                 (0xF06A5, "\u25c8"), (0xF01BC, "\u25a4"), (0xF0BC9, "\u25c9"), (0xF017, "\u25f7"),
                 (0xF073, "\u25a6"), (0xF0737, "\u25b2"), (0xF072E, "\u25bc"), (0xF140B, "\u03df"),
                 (0xF0717, "*")]


def to_plain(text):
  """`text` with every Nerd Font glyph swapped for its plain counterpart."""
  for code, repl in NERD_TO_PLAIN:
    text = text.replace(chr(code), repl)
  return text
