import atexit, os, shutil, tempfile

# The real runtime locations, noted before anything is overridden: test_isolation compares them
# afterwards, so a leak into the user's session records or swarmdeck ledger fails the suite.
REAL_RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp"
REAL_HOME = os.path.expanduser("~")

for _k in ("NOCAP_CONFIG", "NOCAP_PALETTE", "NOCAP_HOME", "NOCAP_NOW",
           "SWD_PALETTE", "SWD_CONFIG", "CLAUDE_CONFIG_DIR", "CLAUDE_PLUGIN_ROOT",
           "CLAUDE_PLUGIN_DATA", "COLUMNS"):
  os.environ.pop(_k, None)

# Nothing in the suite may touch the real home: HOME and every XDG folder, TMPDIR and the
# swarmdeck state dir point at a temporary root for the whole run (test_isolation pins it).
ROOT = tempfile.mkdtemp(prefix="nocaptest-root")
atexit.register(shutil.rmtree, ROOT, True)
os.environ["HOME"] = os.path.join(ROOT, "home")
os.makedirs(os.environ["HOME"])
for _k, _d in (("XDG_CONFIG_HOME", ".config"), ("XDG_STATE_HOME", ".local/state"),
               ("XDG_DATA_HOME", ".local/share"), ("XDG_CACHE_HOME", ".cache")):
  os.environ[_k] = os.path.join(os.environ["HOME"], _d)
for _k, _d in (("XDG_RUNTIME_DIR", "run"), ("TMPDIR", "tmp"), ("SWD_STATE_DIR", "swd-state")):
  os.environ[_k] = os.path.join(ROOT, _d)
  os.makedirs(os.environ[_k])

# Hang guard: a test that blocks fails after HARD_LIMIT seconds instead of hanging the run.
import signal, unittest
HARD_LIMIT = 60
if hasattr(signal, "SIGALRM") and not getattr(unittest.TestCase, "_nocap_guarded", False):
  _run = unittest.TestCase.run

  def _guarded_run(self, result=None):
    try:
      limit = int(os.environ.get("NOCAP_TEST_LIMIT") or HARD_LIMIT)
    except ValueError:
      limit = HARD_LIMIT

    def _hung(*_):
      raise AssertionError("test exceeded %d s and was stopped (hung?)" % limit)
    old = signal.signal(signal.SIGALRM, _hung)
    signal.alarm(limit)
    try:
      return _run(self, result)
    finally:
      signal.alarm(0)
      signal.signal(signal.SIGALRM, old)

  unittest.TestCase.run = _guarded_run
  unittest.TestCase._nocap_guarded = True
