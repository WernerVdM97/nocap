"""Regenerate the goldens.

  NOCAP_BASELINE_SCRIPT=/path/to/statusline-command.sh python3 -m tests.regen   # nerd, from the reference script
  python3 -m tests.regen --plain                                                 # plain, from nocap

The reference script has no plain icon set, so the plain goldens come from nocap itself;
test_goldens checks they differ from the nerd ones only in the glyphs.
"""
import os
import sys

from tests import golden
from tests.fixtures import cases as fx


def plain():
  for case in sorted(fx.CASES):
    for cols in fx.WIDTHS:
      out = golden.render(case, cols, "nocap", icons="plain")
      with open(golden.golden_path(case, cols, "plain"), "wb") as f:
        f.write(out)
  print("wrote %d plain goldens" % (len(fx.CASES) * len(fx.WIDTHS)))


def default():
  os.makedirs(golden.GOLDEN_DEFAULT, exist_ok=True)
  n = 0
  for case in golden.DEFAULT_CASES:
    for cols in golden.DEFAULT_WIDTHS:
      for icons in ("nerd", "plain"):
        with open(golden.default_path(case, cols, icons), "wb") as f:
          f.write(golden.render_default(case, cols, icons))
        n += 1
  print("wrote %d default goldens" % n)


def main():
  if "--plain" in sys.argv[1:]:
    return plain()
  if "--default" in sys.argv[1:]:
    return default()
  if not golden.BASELINE or not os.path.isfile(golden.BASELINE):
    sys.exit("set NOCAP_BASELINE_SCRIPT to the reference statusline script")
  os.makedirs(golden.GOLDEN, exist_ok=True)
  for case in sorted(fx.CASES):
    for cols in fx.WIDTHS:
      kind = "nocap" if (case, cols) in golden.BASELINE_OVERFLOWS else "base"
      out = golden.render(case, cols, kind)
      with open(golden.golden_path(case, cols), "wb") as f:
        f.write(out)
  print("wrote %d goldens" % (len(fx.CASES) * len(fx.WIDTHS)))


if __name__ == "__main__":
  main()
