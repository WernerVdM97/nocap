import json
import os
import re
import shutil
import tempfile
import time
import unittest

import tests as suite
from tests import golden
from tests import harness as h
from tests.fixtures import cases as fx
from tests.helpers import cells, payload, plain, world, write


class RenderTest(unittest.TestCase):
  def test_empty_stdin_still_prints_a_bar(self):
    home, extra = world()
    rc, out, err = h.run([], stdin="", extra=extra)
    self.assertEqual((rc, err), (0, ""))
    self.assertTrue(out.endswith("\n"))

  def test_invalid_json_prints_a_bar_and_exits_zero(self):
    home, extra = world()
    rc, out, err = h.run([], stdin="{not json", extra=extra)
    self.assertEqual((rc, err), (0, ""))
    self.assertIn("--%", plain(out))

  def test_the_clock_is_overridable(self):
    home, extra = world()
    p = payload(prompt_cache={"caching_observed": True, "warm": True, "hit_ratio": 0.95,
                              "expires_at": fx.NOW + 1800})
    now = plain(h.run([], stdin=p, extra=extra)[1])
    later = plain(h.run([], stdin=p, extra=dict(extra, NOCAP_NOW=str(fx.NOW + 600)))[1])
    self.assertIn("30m", now)
    self.assertIn("20m", later)

  def test_a_bad_clock_falls_back_to_the_real_one(self):
    home, extra = world()
    p = payload(rate_limits={"five_hour": {"used_percentage": 5,
                                           "resets_at": int(time.time()) + 3 * 3600}})
    rc, out, _ = h.run([], stdin=p, extra=dict(extra, NOCAP_NOW="soon"))
    self.assertEqual(rc, 0)
    self.assertRegex(plain(out), r"5%\s+(2\.9|3)h")

  def test_every_default_segment_is_drawn(self):
    home, extra = world()
    out = plain(h.run([], stdin=payload(vim={"mode": "NORMAL"}), extra=extra)[1])
    for glyph in ("\U000f06a5", "\U000f01bc", "\U000f0bc9"):
      self.assertIn(glyph, out)
    self.assertIn("NORMAL", out)


class WidthTest(unittest.TestCase):
  """Claude Code cuts a row wider than COLUMNS - 4, so every row is exactly that wide."""

  def check(self, case, widths):
    for cols in widths:
      with self.subTest(case=case, cols=cols):
        rows = plain(golden.render(case, cols).decode()).rstrip("\n").split("\n")
        self.assertEqual([len(r) for r in rows], [cols - 4] * (2 if cols < 80 else 1))

  def test_a_single_row_fits_at_every_width(self):
    self.check("mid", range(80, 121))
    self.check("limits_hot", range(80, 121))

  def test_a_single_row_with_a_long_left_group_fits_at_every_width(self):
    self.check("git_dirty", range(80, 121))

  def test_stacked_rows_fit_at_every_width(self):
    self.check("mid", range(50, 80))

  def test_wide_characters_take_two_cells_on_a_single_row(self):
    home, extra = world()
    cwd = "/opt/" + "\u5206\u652f" * 4
    out = h.run([], stdin=payload(cwd=cwd, workspace={"current_dir": cwd}), extra=extra)[1]
    self.assertEqual(cells(plain(out).rstrip("\n")), 156)


class StackedNameTest(unittest.TestCase):
  """Stacked, a long branch or directory is shortened, and only then are left pills shed."""

  ACCENTS = "re\u0301sume\u0301-"  # decomposed: a letter, then a combining mark
  WIDE = "\u5206\u652f"

  @classmethod
  def setUpClass(cls):
    cls.home, cls.extra = world()
    golden.build_git(cls.home, "dirty")
    cls.repo = cls.home + "/code/demo"

  def branch(self, name):
    golden._git(self.home, self.repo, "branch", "-m", name)

  def rows(self, cols, cwd=None, conf="", **over):
    cwd = cwd or self.repo
    conf = write(self.home + "/test.conf", conf)
    p = payload(cwd=cwd, workspace={"current_dir": cwd, "project_dir": cwd}, **over)
    rc, out, err = h.run([], stdin=p, extra=dict(self.extra, COLUMNS=str(cols), NOCAP_CONFIG=conf))
    self.assertEqual((rc, err), (0, ""))
    return plain(out).rstrip("\n").split("\n")

  def check(self, widths, **kw):
    for cols in widths:
      with self.subTest(cols=cols, **kw):
        rows = self.rows(cols, **kw)
        self.assertEqual([cells(r) for r in rows], [cols - 4] * 2, rows)

  def test_both_rows_fit_for_every_branch_length_and_width(self):
    for length in (12, 13, 20, 33, 60, 150):
      self.branch(("feature/" + "x-" * 100)[:length - 1] + "z")
      self.check(range(24, 80, 5))

  def test_both_rows_fit_with_wide_and_multi_byte_branches(self):
    for name in (self.WIDE * 20, "fix/" + self.WIDE * 9 + "x", "\ud55c\uae00" * 12,
                 "\u0432\u0435\u0442\u043a\u0430-" * 9, "fix/" + "\U0001f680" * 20, "\uff21" * 25):
      self.branch(name)
      self.check((24, 41, 50, 51, 52, 53, 79))

  def test_combining_marks_never_make_a_row_too_wide(self):
    # nc_width counts a mark as a cell, so such a row may be narrower. A directory, because git
    # composes branch names on macOS.
    for cols in (24, 41, 50, 60, 79):
      left, right = self.rows(cols, cwd="/opt/" + self.ACCENTS * 12)
      self.assertLessEqual(cells(left), cols - 4, left)
      self.assertIn("re\u0301sume\u0301-", left)
      self.assertEqual(cells(right), cols - 4)

  def test_both_rows_fit_with_a_long_or_deep_directory(self):
    self.branch("feature/" + "y" * 60)
    top = "/opt/one/two/three/four/five/six/"
    for cwd in (top + "src", top + "n" * 80, top + self.WIDE * 20, "/" + "t" * 70, "/opt"):
      self.check((24, 25, 30, 41, 60, 79), cwd=cwd)
    deep = self.repo + "/packages/" + "service-" * 9
    os.makedirs(deep, exist_ok=True)
    self.check(range(24, 80, 6), cwd=deep, vim={"mode": "NORMAL"})

  def test_the_branch_keeps_its_start_and_every_pill_stays(self):
    self.branch("feature/" + "x" * 60)
    left = self.rows(62, vim={"mode": "NORMAL"})[0]
    self.assertRegex(left, r"^ NORMAL  .* ~/c/demo . feature/xx+\u2026 . 1 . 1 . 1 . 1 $")

  def test_the_branch_gives_way_before_the_directory(self):
    self.branch("feature/" + "x" * 60)
    deep = self.repo + "/" + "d" * 30
    os.makedirs(deep, exist_ok=True)
    left = self.rows(79, cwd=deep)[0]
    self.assertIn("/" + "d" * 30 + " ", left)
    self.assertRegex(left, r" feature/x+\u2026 ")
    left = self.rows(62, cwd=deep)[0]
    self.assertIn(" feature/xxx\u2026 ", left)
    self.assertRegex(left, r"/d{11,}\u2026 ")

  def test_a_deep_path_keeps_its_last_folder(self):
    left = self.rows(30, cwd="/opt/one/two/three/four/five/six/src")[0]
    self.assertIn(" \u2026/four/five/six/src ", left)

  def test_left_pills_drop_by_rank_once_the_names_are_short(self):
    self.branch("feature/" + "x" * 60)
    vim = {"mode": "NORMAL"}
    for cols, want in ((62, (True, True)), (46, (False, True)), (30, (False, False))):
      left = self.rows(cols, vim=vim)[0]
      self.assertEqual(("NORMAL" in left, " feature/" in left), want, (cols, left))
      self.assertRegex(left, r" (~/c|\u2026)/demo ")

  def test_a_name_that_fits_is_never_shortened(self):
    self.branch("feature/" + "x" * 19)
    self.assertIn(" feature/" + "x" * 19 + " ", self.rows(62)[0])
    self.assertIn(" feature/" + "x" * 17 + "\u2026 ", self.rows(61)[0])

  def test_a_single_row_fits_once_the_right_side_is_down_to_its_fixed_pills(self):
    for conf, widths in (("", (80, 81, 100, 119)), ("wrap=shed\n", (50, 62, 100))):
      for length in (30, 60, 150):
        self.branch(("feature/" + "x-" * 100)[:length - 1] + "z")
        for cols in widths:
          with self.subTest(conf=conf, length=length, cols=cols):
            rows = self.rows(cols, conf=conf, vim={"mode": "NORMAL"})
            self.assertEqual([cells(r) for r in rows], [cols - 4], rows)
    self.branch("feature/" + "x" * 60)
    self.assertRegex(self.rows(100)[0], r" feature/x+\u2026 ")

  def test_truncate_shortens_nothing(self):
    self.branch("feature/" + "x" * 60)
    self.assertIn("x" * 60, self.rows(62, conf="wrap=truncate\n")[0])


class SessionRecordTest(unittest.TestCase):
  def test_the_latch_is_written_under_nocap_sessions_only(self):
    home, extra = world()
    p = payload(rate_limits={"five_hour": {"used_percentage": 5, "resets_at": fx.NOW + 3600}})
    h.run([], stdin=p, extra=extra)
    run = extra["XDG_RUNTIME_DIR"]
    self.assertEqual(os.listdir(run), ["nocap-sessions"])
    self.assertEqual(os.listdir(run + "/nocap-sessions"),
                     ["00000000-0000-4000-8000-000000009001.sub"])

  def test_no_session_id_means_no_record(self):
    home, extra = world()
    p = json.loads(payload(rate_limits={"five_hour": {"used_percentage": 5}}))
    del p["session_id"]
    h.run([], stdin=json.dumps(p), extra=extra)
    self.assertEqual(os.listdir(extra["XDG_RUNTIME_DIR"]), [])

  def test_a_billed_session_leaves_no_record(self):
    home, extra = world()
    h.run([], stdin=payload(cost={"total_cost_usd": 1.2}), extra=extra)
    self.assertEqual(os.listdir(extra["XDG_RUNTIME_DIR"]), [])

  def test_latch_hides_the_price_once_a_window_was_seen(self):
    home, extra = world()
    h.run([], stdin=payload(rate_limits={"seven_day": {"used_percentage": 5}}), extra=extra)
    out = plain(h.run([], stdin=payload(cost={"total_cost_usd": 1.2}), extra=extra)[1])
    self.assertNotIn("$1.20", out)
    other = payload(cost={"total_cost_usd": 1.2}, session_id="00000000-0000-4000-8000-000000009002")
    self.assertIn("$1.20", plain(h.run([], stdin=other, extra=extra)[1]))


class FactsPathTest(unittest.TestCase):
  FACTS = {"v": 1, "limits": {"h5": {"pct": 22, "resets_at": fx.NOW + 3 * 3600},
                              "wk": {"pct": 41, "resets_at": fx.NOW + 3 * 86400}}}

  def put(self, home, rel, pct):
    d = json.loads(json.dumps(self.FACTS))
    d["limits"]["h5"]["pct"] = pct
    path = os.path.join(home, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
      json.dump(d, f)

  def bar(self, extra):
    return plain(h.run([], stdin=payload(), extra=extra)[1])

  def test_the_state_dir_override_is_read(self):
    home, extra = world()
    self.put(home, "swd-state/facts.json", 33)
    self.assertIn("33%", self.bar(extra))

  def test_the_default_new_path_is_read_with_no_override(self):
    home, extra = world()
    del extra["SWD_STATE_DIR"]
    self.put(home, ".local/state/swarmdeck/facts.json", 44)
    self.assertIn("44%", self.bar(dict(extra, SWD_STATE_DIR="")))

  def test_the_old_path_is_the_fallback(self):
    home, extra = world()
    extra["SWD_STATE_DIR"] = ""
    self.put(home, ".local/state/swd/facts.json", 55)
    self.assertIn("55%", self.bar(extra))

  def test_the_new_path_wins_over_the_old_one(self):
    home, extra = world()
    extra["SWD_STATE_DIR"] = ""
    self.put(home, ".local/state/swd/facts.json", 55)
    self.put(home, ".local/state/swarmdeck/facts.json", 66)
    self.assertIn("66%", self.bar(extra))

  def test_an_explicit_state_dir_never_falls_back_to_the_old_path(self):
    home, extra = world()
    self.put(home, ".local/state/swd/facts.json", 77)
    self.assertNotIn("77%", self.bar(extra))


class SwdFeedTest(unittest.TestCase):
  def log(self, home):
    return home + "/swd-stub.log"

  def wait_for(self, path, text):
    """The log once it holds text: the stub runs in the background and writes it in steps."""
    for _ in range(100):
      got = h.swd_log(path)
      if text in got:
        break
      time.sleep(0.05)
    return got

  def test_the_payload_and_mcp_count_reach_swd(self):
    home, extra = world()
    extra["SWD_STUB_LOG"] = self.log(home)
    with open(home + "/.claude.json", "w") as f:
      json.dump({"claudeAiMcpEverConnected": ["a", "b"], "projects": {}}, f)
    p = payload(workspace={"current_dir": "/opt/x", "project_dir": "/opt/x"},
                session_id="00000000-0000-4000-8000-000000009003")
    h.run([], stdin=p, extra=extra)
    got = self.wait_for(self.log(home), "00000000-0000-4000-8000-000000009003")
    self.assertIn("argv: statusline --mcp 2", got)
    self.assertIn("00000000-0000-4000-8000-000000009003", got)

  def test_without_swd_on_the_path_nothing_is_fed(self):
    home, extra = world()
    extra["SWD_STUB_LOG"] = self.log(home)
    bare = os.path.join(suite.ROOT, "bare-stubs")
    os.makedirs(bare, exist_ok=True)
    for name in ("jq", "git"):
      if not os.path.lexists(os.path.join(bare, name)):
        os.symlink(shutil.which(name), os.path.join(bare, name))
    rc, out, err = h.run([], stdin=payload(), extra=dict(extra, PATH=bare + ":/usr/bin:/bin"))
    time.sleep(0.3)
    self.assertEqual((rc, err), (0, ""))
    self.assertEqual(h.swd_log(self.log(home)), "")


if __name__ == "__main__":
  unittest.main()
