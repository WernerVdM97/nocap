import json
import os
import re
import unittest

from tests import golden
from tests import harness as h
from tests.fixtures import cases as fx
from tests.helpers import plain

# The scrub terms of the extraction spec, spelled in pieces so this file does not match itself.
TERMS = "|".join(["wer" + "ner", "agri" + "gate", "ns" + "pack", "jas" + "per", "dot" + "vault",
                  "/Us" + "ers/", "RP" + r"-[0-9]", "OD" + r"-[0-9]", "plox" + "box"])
SCRUB = re.compile(TERMS, re.I)
HANDLE = "Wer" + "nerVdM97"


class FixtureTest(unittest.TestCase):
  def payload_names(self):
    return sorted(n[:-5] for n in os.listdir(golden.PAYLOADS) if n.endswith(".json"))

  def test_every_case_has_a_payload_and_every_payload_a_case_or_prior(self):
    priors = {p for c in fx.CASES.values() for p in c.get("prior", [])}
    self.assertEqual(set(self.payload_names()), set(fx.CASES) | priors)

  def test_payloads_are_json_with_a_synthetic_session_id(self):
    for name in self.payload_names():
      with open(os.path.join(golden.PAYLOADS, name + ".json")) as f:
        data = json.load(f)
      if "session_id" in data:
        self.assertRegex(data["session_id"], r"^00000000-0000-4000-8000-\d{12}$", name)

  def test_every_case_has_goldens_at_every_width_and_no_strays(self):
    want = {os.path.basename(golden.golden_path(c, w, icons)) for c in fx.CASES for w in fx.WIDTHS
            for icons in ("nerd", "plain")}
    self.assertEqual(set(os.listdir(golden.GOLDEN)), want)

  def test_goldens_end_in_one_newline_per_row_and_fit_the_width(self):
    for case in fx.CASES:
      for cols in fx.WIDTHS:
        for icons in ("nerd", "plain"):
          with open(golden.golden_path(case, cols, icons), "rb") as f:
            rows = plain(f.read().decode()).rstrip("\n").split("\n")
          self.assertEqual(len(rows), 2 if cols < 80 else 1, (case, cols))
          # The left group is never shed, so a branch name wider than its row still overflows.
          if case == "git_long_branch" and cols < 80:
            rows = rows[1:]
          for row in rows:
            self.assertEqual(len(row), cols - 4, (case, cols, icons))

  def test_goldens_name_no_temporary_or_real_path(self):
    for name in os.listdir(golden.GOLDEN):
      with open(os.path.join(golden.GOLDEN, name), "rb") as f:
        text = f.read().decode()
      self.assertNotIn("nocaptest", text, name)
      self.assertFalse(SCRUB.search(text), name)

  def test_a_new_session_in_the_state_dir_is_the_default_for_a_case(self):
    home, extra, unset = golden.materialise("facts_new", "nocap")
    self.assertTrue(extra["SWD_STATE_DIR"].startswith(home))
    self.assertEqual(unset, [])
    home, extra, unset = golden.materialise("facts_old", "nocap")
    self.assertEqual(unset, ["SWD_STATE_DIR"])

  def test_the_repo_holds_no_personal_or_employer_data(self):
    bad = []
    for base, dirs, files in os.walk(h.ROOT):
      dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
      for name in files:
        path = os.path.join(base, name)
        with open(path, "rb") as f:
          text = f.read().decode("utf-8", "replace").replace(HANDLE, "")
        if SCRUB.search(text):
          bad.append(os.path.relpath(path, h.ROOT))
    self.assertEqual(bad, [])


if __name__ == "__main__":
  unittest.main()
