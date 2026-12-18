import os
import re
import subprocess
import unittest

from tests import harness as h
from tests.helpers import payload, plain, world, write

DOCS = [os.path.join(h.ROOT, "README.md")] + [
  os.path.join(h.ROOT, "docs", n) for n in sorted(os.listdir(os.path.join(h.ROOT, "docs"))) if n.endswith(".md")]
LINK = re.compile(r"\]\(([^)\s]+)\)")


class LinkTest(unittest.TestCase):
  def test_every_relative_link_resolves(self):
    for doc in DOCS:
      with open(doc) as f:
        text = f.read()
      for target in LINK.findall(text):
        if re.match(r"[a-z]+://|#|mailto:", target):
          continue
        path = os.path.normpath(os.path.join(os.path.dirname(doc), target.split("#")[0]))
        with self.subTest(doc=os.path.basename(doc), link=target):
          self.assertTrue(os.path.exists(path), path)

  def test_the_readme_links_the_three_docs(self):
    with open(DOCS[0]) as f:
      text = f.read()
    for name in ("install", "configuration", "segments"):
      self.assertIn("docs/%s.md" % name, text)


class ExampleTest(unittest.TestCase):
  """The segments printed in docs/segments.md work as written."""

  def blocks(self):
    with open(os.path.join(h.ROOT, "docs", "segments.md")) as f:
      text = f.read()
    return re.findall(r"```sh\n(seg_[a-z]+\(\).*?\n)```", text, re.S)

  def test_examples_render(self):
    blocks = self.blocks()
    self.assertEqual(len(blocks), 2)
    home, extra = world()
    for n, block in enumerate(blocks):
      name = re.match(r"seg_([a-z]+)", block).group(1)
      write("%s/.config/nocap/segments/%s.sh" % (home, name), block)
    write(home + "/test.conf", "left=vim dir git host\nright=tag ctx model\n")
    e = dict(extra, COLUMNS="160", NOCAP_CONFIG=home + "/test.conf")
    rc, out, err = h.run([], stdin=payload(), extra=e)
    self.assertEqual((rc, err), (0, ""))
    text = plain(out)
    host = subprocess.check_output(["hostname", "-s"], universal_newlines=True).strip()
    self.assertIn(" " + host + " ", text)
    self.assertIn(" on Opus 4.5 ", text)


if __name__ == "__main__":
  unittest.main()
