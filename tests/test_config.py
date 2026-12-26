import os
import unittest

import tests as suite
from tests import golden
from tests import harness as h
from tests.helpers import merge_conflict, payload, plain, to_plain, world, write

NERD_MCP = chr(0xF06A5)
PLAIN_MCP = chr(0x25C8)


def render(home, extra, conf=None, p=None, cols=160, env=None):
  """Run nocap in `home` with a config file holding `conf`; returns the raw output."""
  e = dict(extra, COLUMNS=str(cols))
  if conf is not None:
    e["NOCAP_CONFIG"] = write(os.path.join(home, "test.conf"), conf)
  e.update(env or {})
  rc, out, err = h.run([], stdin=p or payload(), extra=e)
  assert rc == 0 and err == "", (rc, err)
  return out


class ParseTest(unittest.TestCase):
  def test_the_default_config_path_is_read(self):
    home, extra = world()
    write(home + "/.config/nocap/nocap.conf", "icons=plain\n")
    self.assertIn(PLAIN_MCP, plain(render(home, extra)))

  def test_nocap_config_overrides_the_default_path(self):
    home, extra = world()
    write(home + "/.config/nocap/nocap.conf", "icons=plain\n")
    out = plain(render(home, extra, conf="icons=nerd\n"))
    self.assertIn(NERD_MCP, out)
    self.assertNotIn(PLAIN_MCP, out)

  def test_a_missing_or_unreadable_file_means_defaults(self):
    home, extra = world()
    out = plain(render(home, extra, env={"NOCAP_CONFIG": home + "/absent.conf"}))
    self.assertIn(NERD_MCP, out)
    out = plain(render(home, extra, env={"NOCAP_CONFIG": home}))
    self.assertIn(NERD_MCP, out)

  def test_comments_spacing_case_crlf_bom_and_bad_lines(self):
    home, extra = world()
    conf = "\ufeff# a comment\r\n   ICONS = plain \r\nnot a pair\r\n=nokey\r\nbad key=1\r\nunknown=1\r\n"
    out = plain(render(home, extra, conf=conf))
    self.assertIn(PLAIN_MCP, out)

  def test_the_last_duplicate_wins(self):
    home, extra = world()
    out = plain(render(home, extra, conf="icons=plain\nicons=nerd\n"))
    self.assertIn(NERD_MCP, out)

  def test_a_value_keeps_a_hash_and_everything_after_the_first_equals(self):
    home, extra = world()
    pal = write(home + "/p#1=.env", "purple=#010203\n")
    out = render(home, extra, conf="palette=%s\n" % pal, env={"NOCAP_PALETTE": ""})
    self.assertIn("38;2;1;2;3m", out)

  def test_the_file_is_parsed_never_sourced(self):
    home, extra = world()
    marker = home + "/marker"
    conf = ("icons=plain\nleft=$(touch %s)\nright=ctx;touch %s\nwrap=`touch %s`\n"
            % (marker, marker, marker))
    render(home, extra, conf=conf)
    self.assertFalse(os.path.exists(marker))

  def test_invalid_values_fall_back_to_the_defaults(self):
    home, extra = world()
    conf = "wrap=sideways\nnarrow_cols=wide\nicons=emoji\ntranscript=maybe\n"
    out = render(home, extra, conf=conf)
    self.assertEqual(out, render(home, extra, conf=""))
    self.assertIn(NERD_MCP, plain(out))


class LayoutKeysTest(unittest.TestCase):
  def setUp(self):
    self.home, self.extra = world()
    golden.build_git(self.home, "clean")
    cwd = self.home + "/code/demo"
    self.p = payload(cwd=cwd, workspace={"current_dir": cwd, "project_dir": cwd},
                     rate_limits={"five_hour": {"used_percentage": 10, "resets_at": 1800003600},
                                  "seven_day": {"used_percentage": 20, "resets_at": 1800300000}},
                     prompt_cache={"caching_observed": True, "warm": True, "hit_ratio": 0.9,
                                   "expires_at": 1800000600})

  def bar(self, conf, cols=160):
    return plain(render(self.home, self.extra, conf=conf, p=self.p, cols=cols))

  def test_left_orders_and_filters(self):
    both = self.bar("")
    self.assertIn("main", both)
    self.assertLess(both.index("~/c/demo"), both.index("main"))
    swapped = self.bar("left=git dir\n")
    self.assertLess(swapped.index("main"), swapped.index("~/c/demo"))
    only_dir = self.bar("left=dir\n")
    self.assertNotIn("main", only_dir)
    self.assertIn("~/c/demo", only_dir)

  def test_right_orders_and_filters_and_commas_work(self):
    out = self.bar("right=model,ctx\n")
    self.assertNotIn(NERD_MCP, out)
    self.assertLess(out.index("Opus"), out.index("10%"))
    self.assertNotIn(chr(0xF140B), out)

  def test_unknown_and_unsafe_names_are_skipped(self):
    marker = self.home + "/marker"
    out = self.bar("right=ctx bogus $(touch %s) model ../x\n" % marker)
    self.assertFalse(os.path.exists(marker))
    self.assertIn("10%", out)
    self.assertIn("Opus", out)

  def test_an_empty_list_draws_nothing_on_that_side(self):
    out = self.bar("left=\nright=\n")
    self.assertEqual(out.strip(), "")

  def test_wrap_stack_is_the_default_and_stacks_when_narrow(self):
    self.assertEqual(len(self.bar("", 62).rstrip("\n").split("\n")), 2)
    self.assertEqual(len(self.bar("wrap=stack\n", 62).rstrip("\n").split("\n")), 2)
    self.assertEqual(len(self.bar("", 160).rstrip("\n").split("\n")), 1)

  def test_wrap_shed_keeps_one_row_and_drops_the_low_ranks(self):
    out = self.bar("wrap=shed\n", 62)
    self.assertEqual(len(out.rstrip("\n").split("\n")), 1)
    self.assertIn("Opus", out)
    self.assertIn("10%", out)
    self.assertNotIn(chr(0xF06A5), out)

  def test_wrap_truncate_keeps_one_row_and_drops_nothing(self):
    out = self.bar("wrap=truncate\n", 62)
    self.assertEqual(len(out.rstrip("\n").split("\n")), 1)
    for glyph in [chr(c) for c in (0xF06A5, 0xF01BC, 0xF0BC9, 0xF140B, 0xF0737, 0xF017, 0xF073)]:
      self.assertIn(glyph, out)

  def test_narrow_cols_moves_the_stacking_threshold(self):
    self.assertEqual(len(self.bar("narrow_cols=100\n", 90).rstrip("\n").split("\n")), 2)
    self.assertEqual(len(self.bar("narrow_cols=50\n", 62).rstrip("\n").split("\n")), 1)
    self.assertEqual(len(self.bar("narrow_cols=abc\n", 62).rstrip("\n").split("\n")), 2)

  def test_model_and_context_never_drop(self):
    for conf in ("", "wrap=shed\n"):
      out = self.bar(conf, 30)
      self.assertIn("Opus", out)
      self.assertIn("10%", out)


class IconsTest(unittest.TestCase):
  def test_plain_swaps_the_glyphs_and_nothing_else(self):
    home, extra = world()
    nerd = plain(render(home, extra, conf="icons=nerd\n"))
    out = plain(render(home, extra, conf="icons=plain\n"))
    self.assertEqual(out, to_plain(nerd))


class PlainGoldenTest(unittest.TestCase):
  def test_plain_goldens_equal_the_nerd_goldens_with_the_glyphs_swapped(self):
    from tests.fixtures import cases as fx
    for case in fx.CASES:
      for cols in fx.WIDTHS:
        with open(golden.golden_path(case, cols), "rb") as f:
          nerd = f.read().decode()
        with open(golden.golden_path(case, cols, "plain"), "rb") as f:
          plain_text = f.read().decode()
        with self.subTest(case=case, cols=cols):
          self.assertEqual(plain_text, to_plain(nerd))

  def test_nocap_prints_the_plain_goldens(self):
    from tests.fixtures import cases as fx
    for case in ("mid", "git_dirty", "cache_cold", "billed", "limits_hot", "vim_normal"):
      for cols in fx.WIDTHS:
        with open(golden.golden_path(case, cols, "plain"), "rb") as f:
          expected = f.read()
        with self.subTest(case=case, cols=cols):
          self.assertEqual(golden.render(case, cols, "nocap", icons="plain"), expected)


class PaletteTest(unittest.TestCase):
  def test_the_built_in_palette_renders_with_no_file(self):
    home, extra = world()
    out = render(home, extra, env={"NOCAP_PALETTE": ""})
    self.assertIn("38;2;203;166;247m", out)  # purple
    self.assertIn("48;2;17;17;27m", out)     # on_accent
    self.assertNotIn("48;2;24;24;37m", out)

  def test_a_palette_key_overrides_the_built_in(self):
    home, extra = world()
    pal = write(home + "/my.env", "# mine\npurple = \"#0a0b0c\"\non_accent=#101010\nnonsense=#ffffff\nred=nope\n")
    out = render(home, extra, conf="palette=%s\n" % pal, env={"NOCAP_PALETTE": ""})
    self.assertIn("38;2;10;11;12m", out)
    self.assertIn("48;2;16;16;16m", out)

  def test_the_env_var_wins_over_the_key(self):
    home, extra = world()
    a = write(home + "/a.env", "purple=#010101\n")
    b = write(home + "/b.env", "purple=#020202\n")
    out = render(home, extra, conf="palette=%s\n" % a, env={"NOCAP_PALETTE": b})
    self.assertIn("38;2;2;2;2m", out)
    self.assertNotIn("38;2;1;1;1m", out)

  def test_an_unreadable_palette_file_falls_back_to_the_built_in(self):
    home, extra = world()
    out = render(home, extra, conf="palette=%s/none.env\n" % home, env={"NOCAP_PALETTE": ""})
    self.assertIn("38;2;203;166;247m", out)

  def huemax(self, home, text):
    """A current huemax theme, laid out as huemax set leaves it."""
    write(home + "/.local/state/huemax/themes/t/palette.env", text)
    os.symlink("themes/t", home + "/.local/state/huemax/current")

  def test_the_current_huemax_theme_is_the_default(self):
    home, extra = world()
    self.huemax(home, "mode=dark\npurple=#030303\non_accent=#040404\n")
    out = render(home, extra, env={"NOCAP_PALETTE": ""})
    self.assertIn("38;2;3;3;3m", out)
    self.assertIn("48;2;4;4;4m", out)

  def test_a_relative_xdg_state_home_still_finds_huemax(self):
    home, extra = world()
    self.huemax(home, "purple=#030303\n")
    out = render(home, extra, env={"NOCAP_PALETTE": "", "XDG_STATE_HOME": "relative"})
    self.assertIn("38;2;3;3;3m", out)

  def test_the_key_and_the_env_var_win_over_huemax(self):
    home, extra = world()
    self.huemax(home, "purple=#030303\n")
    mine = write(home + "/mine.env", "purple=#050505\n")
    for kw in ({"conf": "palette=%s\n" % mine, "env": {"NOCAP_PALETTE": ""}}, {"env": {"NOCAP_PALETTE": mine}}):
      with self.subTest(**{k: str(v) for k, v in kw.items()}):
        out = render(home, extra, **kw)
        self.assertIn("38;2;5;5;5m", out)
        self.assertNotIn("38;2;3;3;3m", out)

  def test_a_catppuccin_file_is_left_alone(self):
    home, extra = world()
    built_in = render(home, extra, env={"NOCAP_PALETTE": ""})
    pal = write(home + "/c.env", "base=#111111\ntext=#555555\npurple=#222222\nsky=#333333\ngreen=#444444\n")
    self.assertEqual(render(home, extra, env={"NOCAP_PALETTE": pal}), built_in)

  def test_catppuccin_names_in_a_partial_file_leave_the_rest_working(self):
    home, extra = world()
    ours = write(home + "/o.env", "purple=#222222\ngreen=#444444\n")
    want = render(home, extra, env={"NOCAP_PALETTE": ours})
    self.assertIn("38;2;34;34;34m", want)
    for stray in ("text=#111111\n", "base=#111111\n", "mauve=#111111\npeach=#111111\n"):
      pal = write(home + "/c.env", stray + "purple=#222222\ngreen=#444444\n")
      with self.subTest(stray=stray):
        self.assertEqual(render(home, extra, env={"NOCAP_PALETTE": pal}), want)

  def test_a_role_the_file_leaves_out_follows_its_hue(self):
    home, extra = world()
    pal = write(home + "/h.env", "bg_sunk=#010203\n")
    self.assertIn("48;2;1;2;3m", render(home, extra, env={"NOCAP_PALETTE": pal}))  # the bar is on_accent


class ColourKeyTest(unittest.TestCase):
  KEYS = {"color_dir_short": "~/c/", "color_git_clean": "main", "color_git_staged": "staged",
          "color_git_modified": "modified", "color_git_untracked": "untracked", "color_git_ahead": "ahead",
          "color_git_stash": "stash"}

  def setUp(self):
    self.home, self.extra = world()
    golden.build_git(self.home, "ahead")
    repo = self.home + "/code/demo"
    g = lambda *a: golden._git(self.home, repo, *a)
    write(repo + "/d.txt", "two\n")
    g("stash", "-q")
    write(repo + "/a.txt", "three\n")
    write(repo + "/b.txt", "new\n")
    g("add", "b.txt")
    write(repo + "/c.txt", "untracked\n")
    self.p = payload(cwd=repo, workspace={"current_dir": repo, "project_dir": repo})

  def raw(self, conf):
    return render(self.home, self.extra, conf=conf, p=self.p, env={"NOCAP_PALETTE": ""})

  def test_a_hex_sets_the_colour_and_a_name_resolves_through_the_palette(self):
    out = self.raw("color_git_clean=#010203\ncolor_git_stash = indigo\ncolor_git_modified=#0a0b0c\n")
    self.assertIn("38;2;1;2;3m", out)
    self.assertIn("38;2;180;190;254m", out) 
    self.assertIn("38;2;10;11;12m", out)

  def test_every_key_changes_something(self):
    base = self.raw("")
    for key in self.KEYS:
      with self.subTest(key=key):
        self.assertNotEqual(self.raw("%s=#123456\n" % key), base)
        self.assertIn("38;2;18;52;86m", self.raw("%s=#123456\n" % key))

  def test_the_conflict_key(self):
    home, extra = world()
    repo = merge_conflict(home)
    p = payload(cwd=repo, workspace={"current_dir": repo, "project_dir": repo})
    base = render(home, extra, p=p)
    out = render(home, extra, conf="color_git_conflict=#123456\n", p=p)
    self.assertNotIn("38;2;18;52;86m", base)
    self.assertIn("38;2;18;52;86m", out)

  def test_the_bar_colour(self):
    self.assertIn("48;2;17;17;27m", self.raw(""))
    out = self.raw("color_bar=surface_1\n")
    self.assertIn("48;2;49;50;68m", out)
    self.assertNotIn("48;2;17;17;27m", out)
    self.assertIn("48;2;1;2;3m", self.raw("color_bar=#010203\n"))
    self.assertEqual(self.raw("color_bar=nonsense\n"), self.raw(""))

  def test_bad_values_keep_the_default(self):
    base = self.raw("")
    for val in ("mauve", "#12345", "#12345g", "nonsense", "red;touch x", ""):
      with self.subTest(val=val):
        self.assertEqual(self.raw("color_git_clean=%s\n" % val), base)

  def test_defaults_are_the_nearest_roles_by_meaning(self):
    pal = write(self.home + "/roles.env", "ok=#000001\nwarn=#000002\ninfo=#000003\norange=#000004\n"
                "blue=#000005\nfg_mute=#000006\n")
    out = render(self.home, self.extra, p=self.p, env={"NOCAP_PALETTE": pal})
    for n in range(1, 7):
      self.assertIn("38;2;0;0;%d" % n, out)


class TranscriptKeyTest(unittest.TestCase):
  def run_case(self, conf):
    home, extra, unset = golden.materialise("mid", "nocap")
    cfg = write(os.path.join(suite.ROOT, "tr-%d.conf" % abs(hash(conf))), conf)
    return plain(golden.render("mid", 160, "nocap", env_extra={"NOCAP_CONFIG": cfg}).decode())

  def test_on_sums_the_transcript(self):
    self.assertIn("239k", self.run_case("transcript=on\n"))
    self.assertIn("239k", self.run_case(""))

  def test_off_falls_back_to_the_payload_figures(self):
    out = self.run_case("transcript=off\n")
    self.assertIn("41k", out)
    self.assertNotIn("239k", out)
    self.assertIn("830", out)

  def test_off_also_skips_the_ultracode_hint(self):
    home, extra, unset = golden.materialise("ultracode", "nocap")
    cfg = write(os.path.join(suite.ROOT, "tr-uc.conf"), "transcript=off\n")
    out = plain(golden.render("ultracode", 160, "nocap", env_extra={"NOCAP_CONFIG": cfg}).decode())
    self.assertIn("xH", out)
    self.assertNotIn("UC", out)


class AnchorKeyTest(unittest.TestCase):
  def test_anchor_files_changes_which_directories_stay_whole(self):
    home, extra, unset = golden.materialise("dir_anchor", "nocap")
    default = plain(golden.render("dir_anchor", 160, "nocap").decode())
    self.assertIn("monorepo", default)
    cfg = write(os.path.join(suite.ROOT, "anchor.conf"), "anchor_files=.git\n")
    out = plain(golden.render("dir_anchor", 160, "nocap", env_extra={"NOCAP_CONFIG": cfg}).decode())
    self.assertNotIn("monorepo", out)
    self.assertIn("~/w/c/zephyr-w/m/p/ui", out)


SEG = "seg_%s() { tile 50 right green '' %s; }\n"


class UserSegmentTest(unittest.TestCase):
  def test_a_user_segment_runs_with_no_list_set(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/hello.sh", SEG % ("hello", "HELLO"))
    self.assertIn("HELLO", plain(render(home, extra)))

  def test_an_explicit_list_is_taken_exactly(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/hello.sh", SEG % ("hello", "HELLO"))
    self.assertNotIn("HELLO", plain(render(home, extra, conf="right=ctx model\n")))
    self.assertIn("HELLO", plain(render(home, extra, conf="right=ctx model hello\n")))

  def test_a_provider_segment_is_found_and_the_user_one_wins_a_clash(self):
    home, extra = world()
    write(home + "/.local/share/nocap/segments/only.sh", SEG % ("only", "PROVIDER"))
    write(home + "/.local/share/nocap/segments/dup.sh", SEG % ("dup", "FROM-PROVIDER"))
    write(home + "/.config/nocap/segments/dup.sh", SEG % ("dup", "FROM-USER"))
    out = plain(render(home, extra))
    self.assertIn("PROVIDER", out)
    self.assertIn("FROM-USER", out)
    self.assertNotIn("FROM-PROVIDER", out)
    self.assertEqual(out.count("FROM-USER"), 1)

  def test_a_user_file_can_replace_a_bundled_segment(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/mcp.sh", SEG % ("mcp", "MY-MCP"))
    out = plain(render(home, extra))
    self.assertIn("MY-MCP", out)
    self.assertNotIn(NERD_MCP, out)

  def test_a_broken_segment_file_is_skipped_and_the_bar_still_prints(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/syntax.sh", "seg_syntax() { tile 50 right red '' SYNTAX\n")
    write(home + "/.config/nocap/segments/exits.sh", "seg_exits() { tile 50 right red '' EXITS; }\nexit 3\n")
    write(home + "/.config/nocap/segments/good.sh", SEG % ("good", "GOOD"))
    out = plain(render(home, extra))
    self.assertIn("GOOD", out)
    self.assertNotIn("SYNTAX", out)
    self.assertNotIn("EXITS", out)
    self.assertIn("10%", out)

  def test_a_segment_that_fails_at_run_time_is_silent(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/boom.sh", "seg_boom() { no_such_command_here; false; }\n")
    rc, out, err = h.run([], stdin=payload(), extra=dict(extra, COLUMNS="160"))
    self.assertEqual((rc, err), (0, ""))
    self.assertIn("10%", plain(out))

  def test_a_bad_colour_name_gets_the_default_colour_and_does_not_crash(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/odd.sh", "seg_odd() { tile 50 right mauve-ish '' ODD; }\n")
    out = render(home, extra)
    self.assertIn("ODD", plain(out))
    self.assertIn("\\033[39m", out.replace("\x1b", "\\033"))

  def test_a_theme_specific_name_is_refused_too(self):
    home, extra = world()
    write(home + "/.config/nocap/segments/odd.sh", "seg_odd() { tile 50 right mauve '' ODD; }\n")
    out = render(home, extra).replace("\x1b", "\\033")
    self.assertIn("ODD", out)
    self.assertIn("\\033[39m", out)


if __name__ == "__main__":
  unittest.main()
