"""install.sh against a local tarball and a temporary HOME: install, upgrade, uninstall."""
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest

import tests as suite
from tests import harness as h

INSTALL = os.path.join(h.ROOT, "install.sh")
SKIP = {".git", "__pycache__"}
_work = {}


def build_tar(dest, version=None):
  """The repo as a release tarball (one top folder), optionally with another VERSION."""
  def keep(info):
    return None if any(p in SKIP for p in info.name.split("/")) else info
  with tarfile.open(dest, "w:gz") as t:
    t.add(h.ROOT, arcname="nocap-test", filter=keep)
    if version:
      data = (version + "\n").encode()
      info = tarfile.TarInfo("nocap-test/VERSION")
      info.size = len(data)
      info.mode = 0o644
      t.addfile(info, io.BytesIO(data))


def setUpModule():
  _work["dir"] = tempfile.mkdtemp(prefix="nocaptest-inst", dir=suite.ROOT)
  _work["tar"] = os.path.join(_work["dir"], "nocap.tar.gz")
  _work["tar2"] = os.path.join(_work["dir"], "nocap2.tar.gz")
  build_tar(_work["tar"])
  build_tar(_work["tar2"], "9.9.9")
  with open(os.path.join(h.ROOT, "VERSION")) as f:
    _work["version"] = f.read().strip()


def tearDownModule():
  shutil.rmtree(_work["dir"], True)


def entries(root):
  """Every file and link under root, relative, sorted: directories do not count."""
  out = []
  for base, dirs, files in os.walk(root):
    for n in files + [d for d in dirs if os.path.islink(os.path.join(base, d))]:
      out.append(os.path.relpath(os.path.join(base, n), root))
  return sorted(out)


class InstallCase(unittest.TestCase):
  bash = shutil.which("bash")

  def setUp(self):
    self.home = os.path.realpath(tempfile.mkdtemp(prefix="home-", dir=suite.ROOT))
    self.data = self.home + "/.local/share/nocap"
    self.bin = self.home + "/.local/bin"
    self.before = entries(self.home)

  def run_(self, *args, tar=None, path=None, **extra):
    env = h.env(dict({"HOME": self.home, "TMPDIR": self.home, "NOCAP_TARBALL": tar or _work["tar"],
                      "XDG_DATA_HOME": ""}, **extra))
    if not env["XDG_DATA_HOME"]:
      del env["XDG_DATA_HOME"]
    if path:
      env["PATH"] = path
    p = subprocess.run([self.bash, INSTALL] + list(args), env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    return p.returncode, p.stdout, p.stderr


class InstallTest(InstallCase):
  def test_install_lays_out_the_tree(self):
    rc, out, err = self.run_()
    self.assertEqual(rc, 0)
    self.assertNotIn("not a nocap", err)
    v = _work["version"]
    self.assertTrue(os.access(self.data + "/%s/bin/nocap" % v, os.X_OK))
    self.assertEqual(os.readlink(self.data + "/current"), v)
    self.assertEqual(os.readlink(self.bin + "/nocap"), self.data + "/current/bin/nocap")
    self.assertTrue(os.access(self.data + "/statusline", os.X_OK))
    with open(self.data + "/statusline") as a, open(os.path.join(h.ROOT, "scripts", "statusline-shim.sh")) as b:
      self.assertEqual(a.read(), b.read())
    self.assertFalse(os.path.exists(self.home + "/.claude"))

  def test_the_installed_command_and_shim_run(self):
    self.run_()
    rc, out, err = h.run(["--version"], extra={"HOME": self.home}, script=self.bin + "/nocap")
    self.assertEqual(out.strip(), "nocap " + _work["version"])
    rc, out, err = h.run([], stdin="{}", extra={"HOME": self.home, "XDG_DATA_HOME": self.home + "/.local/share",
                                                 "COLUMNS": "100"}, script=self.data + "/statusline")
    self.assertEqual(rc, 0)
    self.assertNotIn("not installed", out)

  def test_it_prints_the_statusline_json_and_edits_no_settings(self):
    rc, out, err = self.run_()
    start = out.index("{")
    self.assertEqual(json.loads(out[start:])["statusLine"],
                     {"type": "command", "command": self.data + "/statusline"})
    self.assertEqual(json.loads(out[start:])["env"], {"CLAUDE_CODE_TMUX_TRUECOLOR": "1"})
    self.assertIn("scripts/setup.sh", out)
    self.assertIn("nocap doctor", out)
    self.assertEqual([e for e in entries(self.home) if e.startswith(".claude/")], [])

  def test_reinstalling_is_clean(self):
    self.run_()
    rc, out, err = self.run_()
    self.assertEqual(rc, 0)
    self.assertEqual(len([n for n in os.listdir(self.data) if os.path.isdir(self.data + "/" + n)
                          and not os.path.islink(self.data + "/" + n)]), 1)

  def test_upgrade_swaps_the_version_and_keeps_provider_segments(self):
    self.run_()
    os.makedirs(self.data + "/segments")
    with open(self.data + "/segments/swd.sh", "w") as f:
      f.write("seg_swd() { :; }\n")
    rc, out, err = self.run_(tar=_work["tar2"])
    self.assertEqual(rc, 0)
    self.assertEqual(os.readlink(self.data + "/current"), "9.9.9")
    self.assertFalse(os.path.exists(self.data + "/" + _work["version"]))
    self.assertTrue(os.path.isfile(self.data + "/segments/swd.sh"))
    rc, out, err = h.run(["--version"], extra={"HOME": self.home}, script=self.bin + "/nocap")
    self.assertEqual(out.strip(), "nocap 9.9.9")

  def test_a_foreign_nocap_command_is_not_overwritten(self):
    os.makedirs(self.bin)
    with open(self.bin + "/nocap", "w") as f:
      f.write("mine\n")
    rc, out, err = self.run_()
    self.assertEqual(rc, 1)
    self.assertIn("not a link", err)
    self.assertFalse(os.path.exists(self.data))
    with open(self.bin + "/nocap") as f:
      self.assertEqual(f.read(), "mine\n")

  def test_a_failed_or_interrupted_run_keeps_the_version_that_worked(self):
    self.assertEqual(self.run_()[0], 0)
    stubs = self.home + "/stubs"
    os.makedirs(stubs)
    for stub in ("exit 1", 'case "$1" in */x) kill -INT $PPID; sleep 1; exit 1;; esac; exec /bin/mv "$@"',
                 'case "$1" in */.new.*) exit 1;; esac; exec /bin/mv "$@"'):
      with open(stubs + "/mv", "w") as f:
        f.write("#!/bin/sh\n" + stub + "\n")
      os.chmod(stubs + "/mv", 0o755)
      self.assertNotEqual(self.run_(path=stubs + ":" + os.environ["PATH"])[0], 0, stub)
      rc, out, err = h.run(["--version"], extra={"HOME": self.home}, script=self.bin + "/nocap")
      self.assertEqual(out.strip(), "nocap " + _work["version"], stub)
      self.assertEqual([n for n in os.listdir(self.data) if n.startswith((".new", ".old"))], [], stub)
    self.assertEqual(self.run_()[0], 0)

  def test_a_link_to_something_else_is_left_alone(self):
    os.makedirs(self.bin)
    for target in ("/opt/pipx/venvs/nocap/bin/nocap", "/code/nocap/main/bin/nocap"):
      os.symlink(target, self.bin + "/nocap")
      self.assertEqual(self.run_()[0], 1)
      self.assertFalse(os.path.exists(self.data))
      self.run_("--uninstall")
      self.assertEqual(os.readlink(self.bin + "/nocap"), target)
      os.remove(self.bin + "/nocap")

  def test_odd_refs_and_a_relative_data_home(self):
    for ref in ("current", "..", ".x", "-x"):
      self.assertEqual(self.run_("--ref=" + ref)[0], 1, ref)
    self.assertEqual(self.run_(XDG_DATA_HOME="rel")[0], 0)
    self.assertEqual(os.readlink(self.bin + "/nocap"), self.data + "/current/bin/nocap")

  def test_a_tarball_that_is_not_nocap_is_refused(self):
    bad = _work["dir"] + "/bad.tar.gz"
    with tarfile.open(bad, "w:gz") as t:
      info = tarfile.TarInfo("x/readme")
      info.size = 0
      t.addfile(info, io.BytesIO(b""))
    rc, out, err = self.run_(tar=bad)
    self.assertEqual(rc, 1)
    self.assertIn("does not look like", err)
    self.assertFalse(os.path.exists(self.data))

  def test_jq_is_required(self):
    tools = self.home + "/tools"
    os.makedirs(tools)
    for name in ("tar", "mktemp", "mkdir", "head", "tr", "sed", "rm", "ln", "mv", "cp", "chmod", "basename",
                 "grep", "rmdir", "readlink", "cat", "dirname", "uname"):
      src = shutil.which(name, path="/usr/bin:/bin")
      if src:
        os.symlink(src, tools + "/" + name)
    rc, out, err = self.run_(path=tools)
    self.assertEqual(rc, 1)
    self.assertIn("jq is required", err)
    self.assertFalse(os.path.exists(self.data))

  def test_options(self):
    rc, out, err = self.run_("--help")
    self.assertEqual(rc, 0)
    self.assertIn("--uninstall", out)
    rc, out, err = self.run_("--bogus")
    self.assertEqual(rc, 1)
    self.assertIn("unknown option", err)

  def test_install_never_touches_the_real_home(self):
    self.assertNotEqual(self.home, os.path.realpath(suite.REAL_HOME))
    self.assertTrue(self.home.startswith(os.path.realpath(suite.ROOT)))


class UninstallTest(InstallCase):
  def test_uninstall_leaves_nothing(self):
    self.run_()
    rc, out, err = self.run_("--uninstall")
    self.assertEqual((rc, err), (0, ""))
    self.assertEqual(entries(self.home), self.before)
    self.assertFalse(os.path.exists(self.bin))
    self.assertFalse(os.path.exists(self.data))

  def test_uninstall_after_an_upgrade_leaves_nothing(self):
    self.run_()
    self.run_(tar=_work["tar2"])
    self.run_("--uninstall")
    self.assertEqual(entries(self.home), self.before)

  def test_uninstall_keeps_a_bin_dir_that_was_there_and_other_tools_files(self):
    os.makedirs(self.bin)
    with open(self.bin + "/other", "w") as f:
      f.write("x")
    self.run_()
    os.makedirs(self.data + "/segments")
    with open(self.data + "/segments/swd.sh", "w") as f:
      f.write("x")
    rc, out, err = self.run_("--uninstall")
    self.assertEqual(rc, 0)
    self.assertIn("kept", out)
    self.assertTrue(os.path.isfile(self.bin + "/other"))
    self.assertTrue(os.path.isfile(self.data + "/segments/swd.sh"))
    self.assertFalse(os.path.lexists(self.bin + "/nocap"))
    self.assertEqual(sorted(os.listdir(self.data)), ["segments"])

  def test_uninstall_when_nothing_is_installed(self):
    rc, out, err = self.run_("--uninstall")
    self.assertEqual(rc, 0)
    self.assertIn("nothing to remove", out)
    self.assertEqual(entries(self.home), self.before)

  def test_uninstall_leaves_a_foreign_link_alone(self):
    os.makedirs(self.bin)
    os.symlink("/usr/bin/true", self.bin + "/nocap")
    self.run_("--uninstall")
    self.assertEqual(os.readlink(self.bin + "/nocap"), "/usr/bin/true")

  def test_uninstall_warns_but_does_not_edit_settings(self):
    self.run_()
    text = json.dumps({"statusLine": {"type": "command", "command": self.data + "/statusline"}})
    os.makedirs(self.home + "/.claude")
    with open(self.home + "/.claude/settings.json", "w") as f:
      f.write(text)
    rc, out, err = self.run_("--uninstall")
    self.assertEqual(rc, 0)
    self.assertIn("setup.sh --remove", err)
    with open(self.home + "/.claude/settings.json") as f:
      self.assertEqual(f.read(), text)


if __name__ == "__main__":
  unittest.main()
