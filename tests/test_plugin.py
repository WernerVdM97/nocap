"""The plugin manifests, the statusline shim (every branch) and /nocap:setup's script."""
import json
import os
import shutil
import stat
import subprocess
import unittest

import tests as suite
from tests import harness as h
from tests.helpers import payload, plain, world, write

SHIM_SRC = os.path.join(h.ROOT, "scripts", "statusline-shim.sh")
SETUP = os.path.join(h.ROOT, "scripts", "setup.sh")
COLOUR = "CLAUDE_CODE_TMUX_TRUECOLOR"


def fake_nocap(root, label):
  """A stand-in bin/nocap under `root` that prints its label and the payload's first bytes."""
  path = write(os.path.join(root, "bin", "nocap"), "#!/bin/sh\nprintf 'fake:%s:' '" + label + "'; head -c 4\n")
  os.chmod(path, 0o755)
  return root


def install_shim(home):
  dest = os.path.join(home, ".local", "share", "nocap", "statusline")
  os.makedirs(os.path.dirname(dest))
  shutil.copy(SHIM_SRC, dest)
  os.chmod(dest, 0o755)
  return dest


def run_shim(home, extra, stdin="DATA"):
  shim = os.path.join(home, ".local", "share", "nocap", "statusline")
  rc, out, err = h.run([], stdin=stdin, extra=extra, script=shim)
  return out.strip()


def plugins_file(home, entries):
  write(home + "/.claude/plugins/installed_plugins.json",
        json.dumps({"version": 2, "plugins": entries}))


class ManifestTest(unittest.TestCase):
  def test_manifests_parse_and_agree(self):
    with open(os.path.join(h.ROOT, ".claude-plugin", "plugin.json")) as f:
      plugin = json.load(f)
    with open(os.path.join(h.ROOT, ".claude-plugin", "marketplace.json")) as f:
      market = json.load(f)
    with open(os.path.join(h.ROOT, "VERSION")) as f:
      version = f.read().strip()
    self.assertEqual(plugin["name"], "nocap")
    self.assertEqual(plugin["version"], version)
    entry = market["plugins"][0]
    self.assertEqual((entry["name"], entry["source"], entry["version"]), ("nocap", "./", version))

  def test_the_setup_command_calls_the_script(self):
    with open(os.path.join(h.ROOT, "commands", "setup.md")) as f:
      text = f.read()
    self.assertTrue(text.startswith("---\n"))
    self.assertIn("${CLAUDE_PLUGIN_ROOT}/scripts/setup.sh", text)
    self.assertIn("--yes", text)
    self.assertTrue(os.access(SETUP, os.X_OK) and os.access(SHIM_SRC, os.X_OK))


class ShimTest(unittest.TestCase):
  def setUp(self):
    self.home, self.extra = world()
    self.shim = install_shim(self.home)
    self.cache = self.home + "/.claude/plugins/cache"

  def run_(self, **env):
    return run_shim(self.home, dict(self.extra, **env))

  def test_nothing_installed_says_so(self):
    self.assertEqual(self.run_(), "nocap: not installed")

  def test_branch_1_nocap_home_wins_over_everything(self):
    fake_nocap(self.home + "/elsewhere", "home")
    fake_nocap(self.home + "/.local/share/nocap/current", "current")
    plugins_file(self.home, {"nocap@x": [{"scope": "user", "installPath": fake_nocap(self.home + "/p", "plugin")}]})
    self.assertEqual(self.run_(NOCAP_HOME=self.home + "/elsewhere"), "fake:home:DATA")

  def test_a_nocap_home_without_a_binary_falls_through(self):
    fake_nocap(self.home + "/.local/share/nocap/current", "current")
    self.assertEqual(self.run_(NOCAP_HOME=self.home + "/missing"), "fake:current:DATA")

  def test_branch_2_the_user_scope_install_path(self):
    plugins_file(self.home, {
      "other@m": [{"scope": "user", "installPath": fake_nocap(self.home + "/o", "other")}],
      "nocap@m": [{"scope": "project", "installPath": fake_nocap(self.home + "/proj", "project")},
                  {"scope": "user", "installPath": fake_nocap(self.home + "/user", "user")}]})
    fake_nocap(self.cache + "/m/nocap/9.9.9", "cache")
    self.assertEqual(self.run_(), "fake:user:DATA")

  def test_a_broken_installed_plugins_file_falls_through(self):
    fake_nocap(self.cache + "/m/nocap/0.1.0", "cache")
    for text in ("not json", "{}", '{"plugins": []}', '{"plugins": {"nocap@m": "x"}}',
                 json.dumps({"plugins": {"nocap@m": [{"scope": "user", "installPath": self.home + "/gone"}]}})):
      with self.subTest(text=text):
        write(self.home + "/.claude/plugins/installed_plugins.json", text)
        self.assertEqual(self.run_(), "fake:cache:DATA")

  def test_branch_3_the_newest_cached_version_by_number(self):
    for v in ("0.9.0", "0.10.0", "0.2.1"):
      fake_nocap("%s/m/nocap/%s" % (self.cache, v), v)
    self.assertEqual(self.run_(), "fake:0.10.0:DATA")

  def test_branch_3_skips_orphaned_versions(self):
    fake_nocap(self.cache + "/m/nocap/0.1.0", "old")
    fake_nocap(self.cache + "/m/nocap/0.2.0", "new")
    write(self.cache + "/m/nocap/0.2.0/.orphaned_at", "1")
    self.assertEqual(self.run_(), "fake:old:DATA")

  def test_branch_3_ignores_other_plugins_and_empty_folders(self):
    fake_nocap(self.cache + "/m/other/9.0.0", "other")
    os.makedirs(self.cache + "/m/nocap/9.9.9")
    self.assertEqual(self.run_(), "nocap: not installed")

  def test_branch_4_the_curl_install(self):
    fake_nocap(self.home + "/.local/share/nocap/0.1.0", "curl")
    os.symlink(self.home + "/.local/share/nocap/0.1.0", self.home + "/.local/share/nocap/current")
    self.assertEqual(self.run_(), "fake:curl:DATA")

  def test_the_plugin_outranks_the_curl_install(self):
    fake_nocap(self.cache + "/m/nocap/0.1.0", "cache")
    fake_nocap(self.home + "/.local/share/nocap/current", "curl")
    self.assertEqual(self.run_(), "fake:cache:DATA")

  def test_claude_config_dir_moves_the_plugin_lookup(self):
    fake_nocap(self.home + "/alt/plugins/cache/m/nocap/0.1.0", "alt")
    self.assertEqual(self.run_(CLAUDE_CONFIG_DIR=self.home + "/alt"), "fake:alt:DATA")

  def test_the_real_binary_renders_through_the_shim(self):
    out = self.run_(NOCAP_HOME=h.ROOT, COLUMNS="100")
    rc, direct, err = h.run([], stdin=payload(), extra=dict(self.extra, COLUMNS="100"))
    rc, via, err = h.run([], stdin=payload(), extra=dict(self.extra, COLUMNS="100", NOCAP_HOME=h.ROOT),
                         script=self.shim)
    self.assertEqual(direct, via)
    self.assertIn("Opus 4.5", plain(via))


class SetupTest(unittest.TestCase):
  def setUp(self):
    self.home, self.extra = world()
    self.settings = self.home + "/.claude/settings.json"
    self.shim = self.home + "/.local/share/nocap/statusline"

  def setup(self, *args, stdin=""):
    return h.run(list(args), stdin=stdin, extra=self.extra, script=SETUP)

  def read(self, path=None):
    with open(path or self.settings) as f:
      return json.load(f)

  def backups(self):
    return sorted(n for n in os.listdir(self.home + "/.claude") if n.endswith(".bak"))

  def test_plan_changes_nothing(self):
    write(self.settings, '{"a": 1}\n')
    rc, out, err = self.setup("--plan")
    self.assertEqual(rc, 0)
    self.assertIn(self.shim, out)
    self.assertEqual(self.read(), {"a": 1})
    self.assertFalse(os.path.exists(self.shim))
    self.assertEqual(self.backups(), [])

  def test_without_yes_a_pipe_is_refused(self):
    write(self.settings, '{"a": 1}\n')
    rc, out, err = self.setup()
    self.assertEqual(rc, 1)
    self.assertIn("--yes", err)
    self.assertEqual(self.read(), {"a": 1})
    self.assertEqual(self.backups(), [])

  def test_setup_writes_statusline_shim_backup_and_keeps_the_rest(self):
    write(self.settings, json.dumps({"theme": "dark", "hooks": {"Stop": []}}))
    rc, out, err = self.setup("--yes")
    self.assertEqual((rc, err), (0, ""))
    data = self.read()
    self.assertEqual(data["statusLine"], {"type": "command", "command": self.shim})
    self.assertEqual((data["theme"], data["hooks"]), ("dark", {"Stop": []}))
    self.assertTrue(os.access(self.shim, os.X_OK))
    with open(SHIM_SRC) as a, open(self.shim) as b:
      self.assertEqual(a.read(), b.read())
    (backup,) = self.backups()
    self.assertIn(".nocap-", backup)
    self.assertEqual(self.read(self.home + "/.claude/" + backup), {"theme": "dark", "hooks": {"Stop": []}})
    self.assertIn("backup:", out)

  def test_setup_creates_settings_when_there_are_none(self):
    rc, out, err = self.setup("--yes")
    self.assertEqual(rc, 0)
    self.assertEqual(self.read()["statusLine"]["command"], self.shim)
    self.assertEqual(self.backups(), [])

  def test_refresh_interval_is_kept(self):
    write(self.settings, json.dumps({"statusLine": {"type": "command", "command": "old", "refreshInterval": 5,
                                                    "padding": 2}}))
    self.setup("--yes")
    self.assertEqual(self.read()["statusLine"],
                     {"type": "command", "command": self.shim, "refreshInterval": 5})

  def test_running_twice_does_not_lose_the_previous_statusline(self):
    prev = {"type": "command", "command": "old"}
    write(self.settings, json.dumps({"statusLine": prev}))
    self.setup("--yes")
    rc, out, err = self.setup("--yes")
    self.assertIn("already set up", out)
    self.assertEqual(len(self.backups()), 1)
    self.setup("--remove", "--yes")
    self.assertEqual(self.read()["statusLine"], prev)

  def test_remove_restores_the_previous_statusline(self):
    prev = {"type": "command", "command": "old", "refreshInterval": 9, "padding": 1}
    write(self.settings, json.dumps({"statusLine": prev, "theme": "dark"}))
    self.setup("--yes")
    rc, out, err = self.setup("--remove", "--yes")
    self.assertEqual((rc, err), (0, ""))
    self.assertEqual(self.read(), {"statusLine": prev, "theme": "dark"})
    self.assertFalse(os.path.exists(self.shim))
    self.assertFalse(os.path.exists(os.path.dirname(self.shim)))

  def test_remove_deletes_the_key_when_there_was_none(self):
    write(self.settings, json.dumps({"theme": "dark"}))
    self.setup("--yes")
    self.setup("--remove", "--yes")
    self.assertEqual(self.read(), {"theme": "dark"})
    self.assertFalse(os.path.exists(self.shim))

  def test_remove_leaves_a_foreign_statusline_alone_but_drops_the_shim(self):
    write(self.settings, json.dumps({"statusLine": {"type": "command", "command": "mine"}}))
    os.makedirs(os.path.dirname(self.shim))
    write(self.shim, "x")
    rc, out, err = self.setup("--remove", "--yes")
    self.assertEqual(rc, 0)
    self.assertEqual(self.read()["statusLine"]["command"], "mine")
    self.assertEqual(self.backups(), [])
    self.assertFalse(os.path.exists(self.shim))

  def test_invalid_settings_are_refused_untouched(self):
    for text in ("{not json", "[1, 2]", '"s"'):
      with self.subTest(text=text):
        write(self.settings, text)
        rc, out, err = self.setup("--yes")
        self.assertEqual(rc, 1)
        self.assertIn("nothing was changed", err)
        with open(self.settings) as f:
          self.assertEqual(f.read(), text)
        self.assertEqual(self.backups(), [])
        self.assertFalse(os.path.exists(self.shim))

  def test_a_symlinked_settings_file_stays_a_symlink(self):
    write(self.home + "/vault/settings.json", '{"theme": "dark"}')
    os.makedirs(self.home + "/.claude")
    os.symlink(self.home + "/vault/settings.json", self.settings)
    os.chmod(self.home + "/vault/settings.json", 0o640)
    self.setup("--yes")
    self.assertTrue(os.path.islink(self.settings))
    self.assertEqual(self.read(self.home + "/vault/settings.json")["statusLine"]["command"], self.shim)
    self.assertEqual(stat.S_IMODE(os.stat(self.home + "/vault/settings.json").st_mode), 0o640)
    self.assertEqual([n for n in os.listdir(self.home + "/vault") if n.startswith(".settings")], [])

  def test_claude_config_dir_is_honoured(self):
    self.extra["CLAUDE_CONFIG_DIR"] = self.home + "/alt"
    self.setup("--yes")
    self.assertEqual(self.read(self.home + "/alt/settings.json")["statusLine"]["command"], self.shim)
    self.assertFalse(os.path.exists(self.settings))

  def test_the_written_shim_runs_end_to_end(self):
    self.setup("--yes")
    rc, out, err = h.run([], stdin=payload(), extra=dict(self.extra, NOCAP_HOME=h.ROOT, COLUMNS="100"),
                         script=self.shim)
    self.assertEqual(rc, 0)
    self.assertIn("Opus 4.5", plain(out))

  def test_setup_turns_on_full_colour_inside_tmux_and_remove_takes_it_out(self):
    before = {"env": {"A": "b"}, "theme": "dark"}
    write(self.settings, json.dumps(before))
    rc, out, err = self.setup("--yes")
    self.assertIn(COLOUR + "=1", out)
    self.assertEqual(self.read()["env"], {"A": "b", COLOUR: "1"})
    self.setup("--remove", "--yes")
    self.assertEqual(self.read(), before)

  def test_a_colour_setting_that_is_there_is_kept_through_setup_and_remove(self):
    write(self.settings, json.dumps({"env": {COLOUR: "yes"}}))
    rc, out, err = self.setup("--yes")
    self.assertNotIn(COLOUR, out)
    self.assertEqual(self.read()["env"], {COLOUR: "yes"})
    self.setup("--remove", "--yes")
    self.assertEqual(self.read(), {"env": {COLOUR: "yes"}})

  def test_an_older_setup_only_gains_the_colour(self):
    old = {"type": "command", "command": "old"}
    write(self.settings, json.dumps({"statusLine": old}))
    self.setup("--yes")
    data = self.read()
    del data["env"]
    write(self.settings, json.dumps(data))
    write(os.path.dirname(self.shim) + "/previous-statusline.json", json.dumps({"previous": old}))
    self.setup("--yes")
    self.assertEqual(self.read(), dict(data, env={COLOUR: "1"}))
    self.setup("--remove", "--yes")
    self.assertEqual(self.read(), {"statusLine": old})

  def test_a_hand_written_statusline_that_runs_the_shim_is_kept_as_it_is(self):
    for cmd in ("bash $HOME/.local/share/nocap/statusline", "~/.local/share/nocap/statusline",
                'bash "${HOME}/.local/share/nocap/statusline"', "bash " + self.shim):
      with self.subTest(cmd=cmd):
        line = {"type": "command", "command": cmd, "refreshInterval": 60, "padding": 1}
        write(self.settings, json.dumps({"statusLine": line}))
        rc, out, err = self.setup("--yes")
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(self.read(), {"statusLine": line, "env": {COLOUR: "1"}})

  def test_an_env_that_is_not_an_object_changes_nothing(self):
    write(self.settings, json.dumps({"env": "x"}))
    rc, out, err = self.setup("--yes")
    self.assertEqual(rc, 1)
    self.assertIn("nothing was changed", err)
    self.assertEqual(self.read(), {"env": "x"})

  def test_the_command_runs_the_script(self):
    rc, out, err = h.run(["setup", "--plan"], extra=self.extra)
    self.assertEqual((rc, err), (0, ""))
    self.assertIn("statusLine new:", out)
    self.assertFalse(os.path.exists(self.settings))

  def test_the_real_settings_file_is_never_touched(self):
    real = os.path.join(suite.REAL_HOME, ".claude", "settings.json")
    self.assertNotEqual(os.path.realpath(self.settings), os.path.realpath(real))
    self.assertTrue(self.settings.startswith(os.path.realpath(suite.ROOT)))


if __name__ == "__main__":
  unittest.main()
