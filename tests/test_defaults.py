import os
import unittest

from tests import golden
from tests.fixtures import cases as fx


class DefaultLookTest(unittest.TestCase):
  """No config and no palette file: the look a new user gets, pinned."""

  def test_default_goldens(self):
    for case in golden.DEFAULT_CASES:
      for cols in golden.DEFAULT_WIDTHS:
        for icons in ("nerd", "plain"):
          with open(golden.default_path(case, cols, icons), "rb") as f:
            expected = f.read()
          with self.subTest(case=case, cols=cols, icons=icons):
            self.assertEqual(golden.render_default(case, cols, icons), expected)

  def test_no_stray_default_goldens(self):
    want = {os.path.basename(golden.default_path(c, w, i)) for c in golden.DEFAULT_CASES
            for w in golden.DEFAULT_WIDTHS for i in ("nerd", "plain")}
    self.assertEqual(set(os.listdir(golden.GOLDEN_DEFAULT)), want)
    self.assertTrue(set(golden.DEFAULT_CASES) <= set(fx.CASES))

  def test_the_default_look_has_no_literal_rgb_but_the_palette_ones(self):
    # every colour in a default render is a Catppuccin Mocha value (the built-in table)
    import re
    mocha = {"245;224;220", "242;205;205", "245;194;231", "203;166;247", "243;139;168", "235;160;172",
             "250;179;135", "249;226;175", "166;227;161", "148;226;213", "137;220;235", "116;199;236",
             "137;180;250", "180;190;254", "205;214;244", "186;194;222", "166;173;200", "147;153;178",
             "127;132;156", "108;112;134", "88;91;112", "69;71;90", "49;50;68", "30;30;46",
             "24;24;37", "17;17;27"}
    for name in os.listdir(golden.GOLDEN_DEFAULT):
      with open(os.path.join(golden.GOLDEN_DEFAULT, name), "rb") as f:
        text = f.read().decode()
      for rgb in re.findall(r"\x1b\[[34]8;2;(\d+;\d+;\d+)m", text):
        self.assertIn(rgb, mocha, name)


if __name__ == "__main__":
  unittest.main()
