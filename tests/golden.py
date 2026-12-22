"""Render fixture cases through a statusline script under full isolation.

A case's world (home folder, git repository, ~/.claude.json, facts, transcript) is built once
per kind and reused for every width. Each render gets its own runtime and temp dirs, so session
latches never leak between renders; a case with `prior` payloads renders them first in the same
runtime dir. Output is raw bytes.

The baseline kind runs a reference script (NOCAP_BASELINE_SCRIPT, a path outside the repo) that
the goldens were generated from. A copy of it is made with its mode pill taken out, because the
pill is a user segment and not part of nocap, and it gets a `date` stub that answers NOCAP_NOW.
"""
import json
import os
import shutil
import subprocess
import tempfile

import tests as suite
from tests import harness as h
from tests.fixtures import cases as fx
from tests.fixtures import transcripts as tr

FIXTURES = os.path.join(h.ROOT, "tests", "fixtures")
PAYLOADS = os.path.join(FIXTURES, "payloads")
GOLDEN = os.path.join(FIXTURES, "golden")
BASELINE = os.environ.get("NOCAP_BASELINE_SCRIPT") or None
PALETTE = os.path.join(FIXTURES, "palette", "mocha.env")
PLAIN_CONF = os.path.join(FIXTURES, "config", "plain.conf")
P10K_CONF = os.path.join(FIXTURES, "config", "p10k.conf")
PLAIN_ONLY_CONF = os.path.join(FIXTURES, "config", "plain-only.conf")
GOLDEN_DEFAULT = os.path.join(FIXTURES, "golden-default")
# (case, cols) where nocap is right and the reference script prints a row that is too wide.
BASELINE_OVERFLOWS = {("dir_anchor", 100), ("git_long_branch", 62)}
DEFAULT_CASES = ("mid", "git_dirty", "git_ahead", "limits_hot", "cache_cold", "vim_normal")
DEFAULT_WIDTHS = (160, 62)

_homes = {}


def locale():
  """A UTF-8 locale this machine has; the baseline script counts width with wc -m."""
  out = subprocess.run(["locale", "-a"], stdout=subprocess.PIPE, universal_newlines=True).stdout
  have = out.split()
  for name in ("en_US.UTF-8", "C.UTF-8", "en_US.utf8", "C.utf8"):
    if name in have:
      return name
  return "C.UTF-8"


def golden_path(case, cols, icons="nerd"):
  return os.path.join(GOLDEN, "%s.%d.%s.txt" % (case, cols, icons))


def read_payload(name, home):
  with open(os.path.join(PAYLOADS, name + ".json")) as f:
    return f.read().replace("@HOME@", home).replace("@TRANSCRIPT@", transcript_path(home))


def transcript_path(home):
  return os.path.join(home, ".claude", "projects", "synthetic", "session.jsonl")


def _git(home, repo, *args, **kw):
  env = {"HOME": home, "PATH": h.STUBS + ":/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1",
         "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
         "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
         "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}
  p = subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                      "-c", "protocol.file.allow=always", "-C", repo] + list(args), env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  if p.returncode and not kw.get("check") is False:
    raise RuntimeError("git %s: %s" % (" ".join(args), p.stderr))
  return p.stdout


def _write(path, text):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, "w") as f:
    f.write(text)


def build_git(home, state):
  repo = os.path.join(home, "code", "demo")
  os.makedirs(repo, exist_ok=True)
  g = lambda *a, **k: _git(home, repo, *a, **k)
  g("init", "-q")
  branch = "feature/very-long-branch-name-for-width-testing" if state == "long_branch" else "main"
  g("symbolic-ref", "HEAD", "refs/heads/" + branch)
  _write(os.path.join(repo, "a.txt"), "one\n")
  _write(os.path.join(repo, "d.txt"), "one\n")
  g("add", "-A")
  g("commit", "-q", "-m", "first")
  if state == "dirty":
    _write(os.path.join(repo, "d.txt"), "two\n")
    g("stash", "-q")
    _write(os.path.join(repo, "a.txt"), "two\n")
    _write(os.path.join(repo, "b.txt"), "new\n")
    g("add", "b.txt")
    _write(os.path.join(repo, "c.txt"), "untracked\n")
  elif state in ("ahead", "behind"):
    remote = os.path.join(home, "remote-demo.git")
    subprocess.run(["git", "init", "-q", "--bare", remote], env={"PATH": "/usr/bin:/bin"},
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    g("remote", "add", "origin", remote)
    g("push", "-q", "-u", "origin", branch)
    if state == "ahead":
      for n in range(2):
        _write(os.path.join(repo, "a.txt"), "ahead %d\n" % n)
        g("commit", "-q", "-am", "ahead %d" % n)
    else:
      other = os.path.join(home, "other")
      _git(home, home, "clone", "-q", "-b", branch, remote, other)
      _write(os.path.join(other, "a.txt"), "behind\n")
      _git(home, other, "commit", "-q", "-am", "behind")
      _git(home, other, "push", "-q", "origin", branch)
      g("fetch", "-q")


def materialise(name, kind):
  """Build (once) the world for case `name`; returns (home, extra_env)."""
  key = (name, kind)
  if key in _homes:
    return _homes[key]
  opts = fx.CASES[name]
  base = tempfile.mkdtemp(prefix="case-", dir=suite.ROOT)
  home = os.path.realpath(os.path.join(base, "home"))
  os.makedirs(home)
  extra = {"HOME": home, "XDG_CONFIG_HOME": home + "/.config", "XDG_STATE_HOME": home + "/.local/state",
           "XDG_DATA_HOME": home + "/.local/share", "XDG_CACHE_HOME": home + "/.cache"}
  unset = []
  swd_state = home + "/.local/state/swarmdeck"
  extra["SWD_STATE_DIR"] = swd_state
  if kind == "base":
    themes = os.path.join(home, ".config", "themes")
    os.makedirs(themes)
    root = os.path.dirname(os.path.dirname(BASELINE))
    for n in ("palette.sh", "catppuccin-mocha.env"):
      shutil.copy(os.path.join(root, ".config", "themes", n), themes)
  payload = json.loads(read_payload(name, home))
  cwd = payload.get("cwd")
  if cwd and cwd.startswith(home) and not opts.get("git") and cwd != home:
    os.makedirs(cwd, exist_ok=True)
  for d in opts.get("dirs", []):
    os.makedirs(os.path.join(home, d), exist_ok=True)
  for f in opts.get("files", []):
    _write(os.path.join(home, f), "")
  if opts.get("git"):
    build_git(home, opts["git"])
  if opts.get("claude_json") is not None:
    _write(os.path.join(home, ".claude.json"),
           json.dumps(opts["claude_json"]).replace("@HOME@", home))
  if opts.get("facts"):
    where, content = opts["facts"]
    text = content if isinstance(content, str) else json.dumps(content)
    if where == "new":
      _write(os.path.join(swd_state, "facts.json"), text)
    else:
      _write(os.path.join(home, ".local", "state", "swd", "facts.json"), text)
      unset.append("SWD_STATE_DIR")
      del extra["SWD_STATE_DIR"]
  if payload.get("transcript_path") == transcript_path(home) and opts.get("transcript") is not False:
    os.makedirs(os.path.dirname(transcript_path(home)), exist_ok=True)
    tr.write(transcript_path(home), opts.get("transcript") or fx.DEFAULT_TRANSCRIPT)
  _homes[key] = (home, extra, unset)
  return _homes[key]


_date_stubs = {}


def date_stub_dir():
  if "dir" not in _date_stubs:
    d = os.path.join(suite.ROOT, "date-stub")
    os.makedirs(d)
    p = os.path.join(d, "date")
    _write(p, '#!/bin/sh\nif [ "$1" = "+%s" ]; then echo "$NOCAP_NOW"; else exec /bin/date "$@"; fi\n')
    os.chmod(p, 0o755)
    _date_stubs["dir"] = d
  return _date_stubs["dir"]


def baseline_script():
  """A copy of the baseline script without its mode pill, made once."""
  if "script" not in _date_stubs:
    with open(BASELINE) as f:
      text = f.read()
    old = '"$vim_seg" "$dev_seg" "$dir_seg"'
    if text.count(old) != 1:
      raise RuntimeError("baseline script no longer has the expected left-group line")
    d = os.path.join(suite.ROOT, "baseline")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "statusline.sh")
    _write(path, text.replace(old, '"$vim_seg" "" "$dir_seg"'))
    os.chmod(path, 0o755)
    _date_stubs["script"] = path
  return _date_stubs["script"]


def render_payload(script, text, home, extra, unset, cols, runtime, kind, bash=None, env_extra=None):
  tmp = os.path.join(runtime, "tmp")
  run = os.path.join(runtime, "run")
  os.makedirs(tmp, exist_ok=True)
  os.makedirs(run, exist_ok=True)
  env = h.env(dict(extra, XDG_RUNTIME_DIR=run, TMPDIR=tmp, COLUMNS=str(cols),
                   NOCAP_NOW=str(fx.NOW), LC_ALL=locale()))
  if kind == "base":
    env["PATH"] = date_stub_dir() + ":" + env["PATH"]
  else:
    env["NOCAP_PALETTE"] = PALETTE
  env.update(env_extra or {})
  for k in unset:
    env.pop(k, None)
  cmd = [script]
  bash = bash or os.environ.get("NOCAP_BASH")
  if bash:
    cmd = [bash] + cmd
  p = subprocess.run(cmd, input=text.encode(), env=env, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, timeout=60)
  return p.stdout, p.stderr


def default_path(case, cols, icons):
  return os.path.join(GOLDEN_DEFAULT, "%s.%d.%s.txt" % (case, cols, icons))


def render_default(case, cols, icons="nerd"):
  """nocap with no palette file and no config at all (plain-only for icons=plain): the default look."""
  return render(case, cols, "nocap", icons, env_extra={
    "NOCAP_PALETTE": "", "NOCAP_CONFIG": PLAIN_ONLY_CONF if icons == "plain" else "/nonexistent/nocap.conf"})


def render(case, cols, kind="nocap", icons="nerd", env_extra=None):
  """Raw output of `case` at width `cols`: kind "base" runs the baseline script, "nocap" bin/nocap."""
  home, extra, unset = materialise(case, kind)
  script = baseline_script() if kind == "base" else h.NOCAP
  if kind == "nocap":
    # The goldens keep the look of the reference bar, so their config sets the six prompt hexes.
    env_extra = dict({"NOCAP_CONFIG": PLAIN_CONF if icons == "plain" else P10K_CONF}, **(env_extra or {}))
  runtime = tempfile.mkdtemp(prefix="run-", dir=suite.ROOT)
  try:
    for prior in fx.CASES[case].get("prior", []):
      render_payload(script, read_payload(prior, home), home, extra, unset, cols, runtime, kind,
                     env_extra=env_extra)
    out, err = render_payload(script, read_payload(case, home), home, extra, unset, cols,
                              runtime, kind, env_extra=env_extra)
  finally:
    shutil.rmtree(runtime, True)
  return out
