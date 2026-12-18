import os
import unittest

from tests import harness as h


class SmokeTest(unittest.TestCase):
  def test_version_matches_the_version_file(self):
    with open(os.path.join(h.ROOT, "VERSION")) as f:
      version = f.read().strip()
    rc, out, _ = h.run(["--version"])
    self.assertEqual((rc, out), (0, "nocap %s\n" % version))

  def test_short_version_flag(self):
    rc, out, _ = h.run(["-V"])
    self.assertEqual(rc, 0)
    self.assertTrue(out.startswith("nocap "))

  def test_help_names_the_usage(self):
    rc, out, _ = h.run(["--help"])
    self.assertEqual(rc, 0)
    self.assertIn("usage: nocap", out)

  def test_unknown_argument_fails_with_usage(self):
    rc, out, err = h.run(["bogus"])
    self.assertEqual(rc, 2)
    self.assertIn("unknown argument: bogus", err)
    self.assertIn("usage: nocap", err)

  def test_the_payload_is_read_from_stdin_without_error(self):
    rc, _, err = h.run([], stdin='{"model":{"display_name":"x"}}')
    self.assertEqual((rc, err), (0, ""))

  def test_runs_through_a_symlink(self):
    link = os.path.join(h.suite.ROOT, "nocap-link")
    os.symlink(h.NOCAP, link)
    rc, out, _ = h.run(["--version"], script=link)
    self.assertEqual(rc, 0)
    self.assertTrue(out.startswith("nocap "))

  def test_scripts_are_executable_and_tab_free(self):
    self.assertTrue(os.access(h.NOCAP, os.X_OK))
    for rel in ("bin/nocap", "lib/core.sh"):
      with open(os.path.join(h.ROOT, rel)) as f:
        self.assertNotIn("\t", f.read(), rel)


if __name__ == "__main__":
  unittest.main()
