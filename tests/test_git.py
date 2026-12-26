import os
import subprocess
import unittest

from tests import golden
from tests import harness as h
from tests.helpers import merge_conflict, payload, plain, world, write

BRANCH = chr(0xF126)
CONFLICT, STAGED, MODIFIED = chr(0xF071), chr(0xF055), chr(0xF06A)
ROLES = "ok=#000001\nwarn=#000002\nerror=#000003\n"


def raw_bar(home, extra, cwd):
  p = payload(cwd=cwd, workspace={"current_dir": cwd, "project_dir": cwd})
  rc, out, err = h.run([], stdin=p, extra=dict(extra, COLUMNS="160"))
  assert rc == 0 and err == "", (rc, err)
  return out


def bar(home, extra, cwd):
  return plain(raw_bar(home, extra, cwd))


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

  def test_a_conflicted_file_counts_only_as_a_conflict(self):
    home, extra = world()
    out = bar(home, extra, merge_conflict(home))
    self.assertIn(CONFLICT + " 1", out)
    self.assertNotIn(STAGED, out)
    self.assertNotIn(MODIFIED, out)

  def test_the_conflict_has_a_plain_icon(self):
    home, extra = world()
    repo = merge_conflict(home)
    conf = write(home + "/plain.conf", "icons=plain\n")
    self.assertIn(" ~ 1", bar(home, dict(extra, NOCAP_CONFIG=conf), repo))

  def test_a_type_change_counts_as_edited(self):
    home, extra = world()
    golden.build_git(home, "clean")
    repo = home + "/code/demo"
    os.remove(repo + "/a.txt")
    os.symlink("d.txt", repo + "/a.txt")
    out = bar(home, extra, repo)
    self.assertIn(MODIFIED + " 1", out)
    self.assertNotIn(STAGED, out)

  def test_an_intent_to_add_file_counts_as_edited(self):
    home, extra = world()
    golden.build_git(home, "clean")
    repo = home + "/code/demo"
    write(repo + "/new.txt", "new\n")
    git(home, repo, "add", "-N", "new.txt")
    out = bar(home, extra, repo)
    self.assertIn(MODIFIED + " 1", out)
    self.assertNotIn(STAGED, out)

  def test_a_file_staged_and_edited_again_counts_in_both(self):
    home, extra = world()
    golden.build_git(home, "clean")
    repo = home + "/code/demo"
    write(repo + "/a.txt", "two\n")
    git(home, repo, "add", "a.txt")
    write(repo + "/a.txt", "three\n")
    out = bar(home, extra, repo)
    self.assertIn(STAGED + " 1 " + MODIFIED + " 1", out)

  def test_conflict_staged_and_edited_are_drawn_in_that_order_in_their_own_colours(self):
    home, extra = world()
    repo = merge_conflict(home)
    write(repo + "/b.txt", "new\n")
    git(home, repo, "add", "b.txt")
    write(repo + "/d.txt", "two\n")
    out = raw_bar(home, dict(extra, NOCAP_PALETTE=write(home + "/roles.env", ROLES)), repo)
    self.assertIn(CONFLICT + " 1 " + STAGED + " 1 " + MODIFIED + " 1", plain(out))
    for n, glyph in ((3, CONFLICT), (1, STAGED), (2, MODIFIED)):
      self.assertIn("38;2;0;0;%dm%s 1" % (n, glyph), out)


if __name__ == "__main__":
  unittest.main()
