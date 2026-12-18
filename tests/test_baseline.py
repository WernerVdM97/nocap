import os
import unittest

from tests import golden
from tests.fixtures import cases as fx

HAVE = bool(golden.BASELINE) and os.path.isfile(golden.BASELINE or "")


def _make(case):
  def test(self):
    for cols in fx.WIDTHS:
      with self.subTest(case=case, cols=cols):
        with open(golden.golden_path(case, cols), "rb") as f:
          expected = f.read()
        self.assertEqual(golden.render(case, cols, "base"), expected)
  return test


@unittest.skipUnless(HAVE, "NOCAP_BASELINE_SCRIPT is not set or not a file")
class BaselineTest(unittest.TestCase):
  """The committed goldens are what the reference script prints, byte for byte."""


for _case in sorted(fx.CASES):
  setattr(BaselineTest, "test_" + _case, _make(_case))


if __name__ == "__main__":
  unittest.main()
