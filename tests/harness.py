"""Run nocap (or any script) under full isolation.

`env()` gives HOME, XDG_*, TMPDIR and SWD_STATE_DIR inside the suite's temporary root and a
PATH of one stub folder plus /usr/bin:/bin. The stub folder holds links to jq and git and a
logging `swd`, so the user's installed swd can never see a payload. `NOCAP_BASH` picks the
interpreter; by default the script's own shebang resolves bash through that PATH.
"""
import os
import shutil
import subprocess

import tests as suite

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOCAP = os.path.join(ROOT, "bin", "nocap")
STUBS = os.path.join(suite.ROOT, "stubs")
SWD_LOG = os.path.join(suite.ROOT, "swd.log")

_SWD_STUB = """#!/bin/sh
# Logs its arguments and stdin; never talks to a real swarmdeck.
{ printf 'argv:'; for a in "$@"; do printf ' %%s' "$a"; done; printf '\\n'; cat; } >> "${SWD_STUB_LOG:-%s}"
exit 0
""" % SWD_LOG


def _link(name):
  src = shutil.which(name)
  if src is None:
    raise RuntimeError("%s is required to run the suite" % name)
  dst = os.path.join(STUBS, name)
  if not os.path.lexists(dst):
    os.symlink(src, dst)


def setup_stubs():
  os.makedirs(STUBS, exist_ok=True)
  for name in ("jq", "git"):
    _link(name)
  path = os.path.join(STUBS, "swd")
  with open(path, "w") as f:
    f.write(_SWD_STUB)
  os.chmod(path, 0o755)


def swd_log(path=None):
  """The stub's log: the shared one, or the file a test pointed SWD_STUB_LOG at."""
  try:
    with open(path or SWD_LOG) as f:
      return f.read()
  except OSError:
    return ""


def env(extra=None):
  """The isolated environment for one run, plus any overrides in `extra`."""
  setup_stubs()
  keep = ("SWD_STUB_LOG", "HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME",
          "XDG_RUNTIME_DIR", "TMPDIR", "SWD_STATE_DIR", "LANG", "LC_ALL")
  out = {k: os.environ[k] for k in keep if k in os.environ}
  out["PATH"] = STUBS + ":/usr/bin:/bin"
  out.update(extra or {})
  return out


def run(args=(), stdin="", extra=None, script=NOCAP, timeout=30):
  """Run `script` and return (returncode, stdout, stderr)."""
  cmd = [script] + list(args)
  bash = os.environ.get("NOCAP_BASH")
  if bash:
    cmd = [bash] + cmd
  p = subprocess.run(cmd, input=stdin, env=env(extra), stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, universal_newlines=True, timeout=timeout)
  return p.returncode, p.stdout, p.stderr
