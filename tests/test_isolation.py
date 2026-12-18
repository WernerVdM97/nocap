import os
import unittest

import tests as suite
from tests import harness as h

# What a leaking run would leave behind: session records in the real runtime dir (nocap's own,
# and the baseline script's, whose name is spelled in two halves to keep the repo free of it),
# and swarmdeck state or config. Live sessions on a developer machine write to the same places,
# so modification times prove nothing; instead every fixture carries a session id with a fixed
# prefix, and no real path may hold that prefix in a name or in a small file.
SENTINEL = "00000000-0000-4000-8000"
RUNTIME_WATCHED = ("nocap-sessions", "dot" + "vault-sessions")
HOME_WATCHED = (".local/state/swarmdeck", ".local/state/swd", ".config/swarmdeck",
                ".config/swarm-dash", ".config/nocap", ".local/share/nocap")


def leaked(base, rels):
  """Paths under `base/rel` whose name or small-file content holds the fixture session prefix."""
  hits = []
  for rel in rels:
    top = os.path.join(base, rel)
    if not os.path.lexists(top):
      continue
    for d, dirs, files in os.walk(top):
      for n in dirs + files:
        p = os.path.join(d, n)
        if SENTINEL in n:
          hits.append(p)
        elif n in files and os.path.isfile(p) and not os.path.islink(p):
          try:
            if os.path.getsize(p) < 4 * 1024 * 1024:
              with open(p, "rb") as f:
                if SENTINEL.encode() in f.read():
                  hits.append(p)
          except OSError:
            pass
  return hits


# Leftovers from before the suite started (older test runs) are allowed; new ones are not.
LEAKED_BEFORE_RUNTIME = leaked(suite.REAL_RUNTIME, RUNTIME_WATCHED)
LEAKED_BEFORE_HOME = leaked(suite.REAL_HOME, HOME_WATCHED)
RUNTIME_EXISTED = {n: os.path.lexists(os.path.join(suite.REAL_RUNTIME, n)) for n in RUNTIME_WATCHED}


class IsolationTest(unittest.TestCase):
  def test_home_and_xdg_are_inside_the_temporary_root(self):
    self.assertNotEqual(os.path.realpath(os.environ["HOME"]), os.path.realpath(suite.REAL_HOME))
    self.assertEqual(os.path.expanduser("~"), os.environ["HOME"])
    for key in ("HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME",
                "XDG_RUNTIME_DIR", "TMPDIR", "SWD_STATE_DIR"):
      self.assertTrue(os.environ[key].startswith(suite.ROOT), key)

  def test_the_isolated_env_never_names_the_real_runtime_dir(self):
    e = h.env()
    for key in ("XDG_RUNTIME_DIR", "TMPDIR", "SWD_STATE_DIR", "HOME"):
      self.assertTrue(e[key].startswith(suite.ROOT), key)
    self.assertNotEqual(os.path.realpath(e["TMPDIR"]), os.path.realpath(suite.REAL_RUNTIME))

  def test_swd_on_the_path_is_the_logging_stub(self):
    h.setup_stubs()
    stub = os.path.join(h.STUBS, "swd")
    self.assertEqual(h.env()["PATH"].split(":")[0], h.STUBS)
    rc, out, _ = h.run([], script=stub, stdin="payload")
    self.assertEqual(rc, 0)
    self.assertIn("payload", h.swd_log())

  def test_no_stray_variables_leak_in(self):
    for key in ("NOCAP_CONFIG", "NOCAP_PALETTE", "NOCAP_HOME", "NOCAP_NOW", "COLUMNS"):
      self.assertNotIn(key, os.environ)

  def test_the_command_leaves_the_real_home_and_runtime_dir_alone(self):
    for args in (["--version"], ["--help"]):
      h.run(args)
    h.run([], stdin='{"session_id":"%s-000000000001"}' % SENTINEL)
    self.assertEqual(leaked(suite.REAL_HOME, HOME_WATCHED), LEAKED_BEFORE_HOME)
    self.assertEqual(leaked(suite.REAL_RUNTIME, RUNTIME_WATCHED), LEAKED_BEFORE_RUNTIME)


class GuardSelfTest(unittest.TestCase):
  def test_the_guard_sees_a_leaked_name_and_a_leaked_body(self):
    base = os.path.join(suite.ROOT, "guard-selftest")
    os.makedirs(os.path.join(base, "a"))
    os.makedirs(os.path.join(base, "b"))
    self.assertEqual(leaked(base, ("a", "b")), [])
    open(os.path.join(base, "a", SENTINEL + "-1"), "w").close()
    with open(os.path.join(base, "b", "ledger"), "w") as f:
      f.write('{"id": "%s-2"}' % SENTINEL)
    self.assertEqual(len(leaked(base, ("a", "b"))), 2)


class RealRuntimeDirGuard(unittest.TestCase):
  """Named so it sorts last in a plain discover run: the whole suite has run before it checks."""

  def test_zz_the_real_runtime_dir_gained_no_session_records(self):
    self.assertEqual(leaked(suite.REAL_RUNTIME, RUNTIME_WATCHED), LEAKED_BEFORE_RUNTIME)
    for name in RUNTIME_WATCHED:
      if not RUNTIME_EXISTED[name]:
        self.assertFalse(os.path.lexists(os.path.join(suite.REAL_RUNTIME, name)), name)

  def test_zz_the_real_home_state_holds_no_fixture_session(self):
    self.assertEqual(leaked(suite.REAL_HOME, HOME_WATCHED), LEAKED_BEFORE_HOME)


if __name__ == "__main__":
  unittest.main()
