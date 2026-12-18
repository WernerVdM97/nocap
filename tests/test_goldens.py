import os
import unittest

from tests import golden
from tests.fixtures import cases as fx


def _make(case):
  def test(self):
    for cols in fx.WIDTHS:
      with self.subTest(case=case, cols=cols):
        with open(golden.golden_path(case, cols), "rb") as f:
          expected = f.read()
        self.assertEqual(golden.render(case, cols, "nocap"), expected)
  return test


class GoldenTest(unittest.TestCase):
  """bin/nocap prints the committed goldens byte for byte, at every width."""


for _case in sorted(fx.CASES):
  setattr(GoldenTest, "test_" + _case, _make(_case))


class LocaleTest(unittest.TestCase):
  """The width maths must not depend on the locale (wc -m counts bytes in the C locale)."""

  def test_the_c_locale_and_a_comma_locale_print_the_same_bars(self):
    for case in ("mid", "git_dirty", "dir_long", "limits_hot"):
      for cols in (160, 62):
        with open(golden.golden_path(case, cols), "rb") as f:
          expected = f.read()
        for env in ({"LC_ALL": "C"}, {"LC_ALL": "", "LANG": "C"}, {"LC_ALL": "de_DE.UTF-8"}):
          with self.subTest(case=case, cols=cols, env=env):
            self.assertEqual(golden.render(case, cols, "nocap", env_extra=env), expected)


if __name__ == "__main__":
  unittest.main()
