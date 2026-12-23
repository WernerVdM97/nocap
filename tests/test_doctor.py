"""nocap doctor: each line it can print, and that it only reads."""
import json
import os
import unittest

from tests import harness as h
from tests.helpers import world, write

COLOUR = "CLAUDE_CODE_TMUX_TRUECOLOR"


class DoctorTest(unittest.TestCase):
  def setUp(self):
    self.home, self.extra = world()
    self.settings = self.home + "/.claude/settings.json"

  def doctor(self, **env):
    rc, out, err = h.run(["doctor"], extra=dict(self.extra, **env))
    self.assertEqual(err, "")
    return rc, out

  def row(self, out, name):
    return next((" ".join(l.split()) for l in out.splitlines() if l.startswith(name + " ")), None)

  def wire(self, **settings):
    rc, out, err = h.run(["setup", "--yes"], extra=self.extra)
    self.assertEqual(rc, 0, err)
    if settings:
      with open(self.settings) as f:
        data = json.load(f)
      data.update(settings)
      write(self.settings, json.dumps(data))

  def tmux(self, features):
    """A PATH with a tmux that reports `features` for the client."""
    path = write(self.home + "/bin/tmux", "#!/bin/sh\ncase \"$*\" in *termname*) echo xterm-x ;; "
                 "*termfeatures*) echo '%s' ;; esac\n" % features)
    os.chmod(path, 0o755)
    return {"PATH": self.home + "/bin:" + h.env()["PATH"], "TMUX": "/x,1,0"}

  def test_all_is_well_after_setup(self):
    self.wire()
    rc, out = self.doctor(**self.tmux("256,RGB,title"))
    self.assertEqual(rc, 0, out)
    self.assertIn("settings.json", self.row(out, "colour"))
    self.assertIn("tmux ok", self.row(out, "tmux"))
    self.assertNotIn("run:", out)

  def test_a_missing_statusline_and_a_foreign_one(self):
    rc, out = self.doctor()
    self.assertEqual(rc, 1)
    self.assertIn("statusline missing", self.row(out, "statusline"))
    self.assertIn("run: nocap setup", out)
    write(self.settings, json.dumps({"statusLine": {"type": "command", "command": "mine"}}))
    self.assertIn("statusline other", self.row(self.doctor()[1], "statusline"))

  def test_a_missing_shim(self):
    self.wire()
    os.remove(self.home + "/.local/share/nocap/statusline")
    rc, out = self.doctor()
    self.assertEqual(rc, 1)
    self.assertIn("shim missing", self.row(out, "shim"))

  def test_reduced_colour_is_reported_only_where_there_is_a_tmux(self):
    self.wire(env={})
    rc, out = self.doctor(**self.tmux("RGB"))
    self.assertEqual(rc, 1)
    self.assertIn("colour reduced", self.row(out, "colour"))
    self.assertIn(COLOUR, out)

  def test_the_variable_in_the_environment_counts(self):
    self.wire(env={})
    rc, out = self.doctor(**dict(self.tmux("RGB"), **{COLOUR: "1"}))
    self.assertEqual(rc, 0, out)
    self.assertIn("in the environment", self.row(out, "colour"))

  def test_a_tmux_that_cuts_colour_itself(self):
    self.wire()
    rc, out = self.doctor(**self.tmux("256,title"))
    self.assertEqual(rc, 1)
    self.assertIn("tmux reduced", self.row(out, "tmux"))
    self.assertIn("terminal-features ',xterm-x:RGB'", out)
    self.assertIsNone(self.row(self.doctor(**self.tmux(""))[1], "tmux"))   # an old tmux says nothing

  def test_broken_settings_and_an_unreadable_palette(self):
    write(self.settings, "{nope")
    rc, out = self.doctor(NOCAP_PALETTE=self.home + "/none.env")
    self.assertEqual(rc, 1)
    self.assertIn("settings broken", self.row(out, "settings"))
    self.assertIn("palette missing", self.row(out, "palette"))

  def test_a_palette_that_is_read_with_the_names_it_does_not_know(self):
    self.wire()
    pal = write(self.home + "/p.env", "purple=#010203\nbar=#040506\ntext=#070809\n")
    rc, out = self.doctor(NOCAP_PALETTE=pal)
    self.assertEqual((rc, self.row(out, "palette")), (0, "palette ok %s (unknown names: bar text)" % pal))

  def test_a_catppuccin_palette_points_to_huemax(self):
    self.wire()
    pal = write(self.home + "/p.env", "base=#1e1e2e\ntext=#cdd6f4\nmauve=#cba6f7\n")
    rc, out = self.doctor(NOCAP_PALETTE=pal)
    self.assertEqual(rc, 1)
    self.assertIn("palette foreign %s has Catppuccin's colour names" % pal, self.row(out, "palette"))
    self.assertIn("hue-maxxing", out)

  def test_it_writes_nothing(self):
    tree = lambda: sorted(os.path.join(d, f) for d, _, fs in os.walk(self.home) for f in fs)
    before = tree()
    self.doctor()
    self.assertEqual(tree(), before)


if __name__ == "__main__":
  unittest.main()
