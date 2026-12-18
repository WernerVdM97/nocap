import os
import subprocess
import unittest

from tests import golden
from tests import harness as h
from tests.helpers import payload, plain, world

BRANCH = chr(0xF126)


def bar(home, extra, cwd):
  p = payload(cwd=cwd, workspace={"current_dir": cwd, "project_dir": cwd})
  rc, out, err = h.run([], stdin=p, extra=dict(extra, COLUMNS="160"))
  assert rc == 0 and err == "", (rc, err)
  return plain(out)


def git(home, cwd, *args):
  return golden._git(home, cwd, *args)


class GitSegmentTest(unittest.TestCase):
  def test_a_detached_head_shows_the_short_hash(self):
    home, extra = world()
    golden.build_git(home, "clean")
    repo = home + "/code/demo"
    git(home, repo, "checkout", "-q", "--detach")
    short = git(home, repo, "rev-parse", "--short", "HEAD").strip()
    self.assertIn(BRANCH + " " + short, bar(home, extra, repo))

  def test_an_unborn_branch_still_shows_its_name(self):
    home, extra = world()
    repo = home + "/code/new"
    os.makedirs(repo)
    git(home, repo, "init", "-q")
    git(home, repo, "symbolic-ref", "HEAD", "refs/heads/trunk")
    self.assertIn(BRANCH + " trunk", bar(home, extra, repo))

  def test_a_bare_repository_names_its_branch_with_no_counters(self):
    home, extra = world()
    repo = home + "/code/bare.git"
    os.makedirs(repo)
    subprocess.run(["git", "init", "-q", "--bare", repo], env={"PATH": "/usr/bin:/bin"}, check=True)
    subprocess.run(["git", "-C", repo, "symbolic-ref", "HEAD", "refs/heads/trunk"],
                   env={"PATH": "/usr/bin:/bin"}, check=True)
    self.assertIn(BRANCH + " trunk", bar(home, extra, repo))

  def test_a_directory_outside_any_repository_has_no_branch(self):
    home, extra = world()
    plain_dir = home + "/code/plain"
    os.makedirs(plain_dir)
    self.assertNotIn(BRANCH, bar(home, extra, plain_dir))

  def test_a_subdirectory_of_a_repository_still_shows_the_branch(self):
    home, extra = world()
    golden.build_git(home, "dirty")
    sub = home + "/code/demo/sub"
    os.makedirs(sub)
    out = bar(home, extra, sub)
    self.assertIn(BRANCH + " main", out)

  def test_stash_staged_modified_and_untracked_are_counted(self):
    home, extra = world()
    golden.build_git(home, "dirty")
    out = bar(home, extra, home + "/code/demo")
    for glyph in (0xF51E, 0xF055, 0xF06A, 0xF059):
      self.assertIn(chr(glyph) + " 1", out)


if __name__ == "__main__":
  unittest.main()
