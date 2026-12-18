import os
import shutil
import subprocess
import unittest

from tests import harness as h

WORKFLOW = os.path.join(h.ROOT, ".github", "workflows", "test.yml")


@unittest.skipUnless(shutil.which("ruby"), "ruby is needed for the YAML parse check")
class WorkflowTest(unittest.TestCase):
  def test_the_workflow_parses_and_covers_both_platforms(self):
    code = ('require "yaml"; require "json"; puts JSON.generate(YAML.load_file(ARGV[0]))')
    p = subprocess.run(["ruby", "-e", code, WORKFLOW], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True)
    self.assertEqual(p.returncode, 0, p.stderr)
    import json
    data = json.loads(p.stdout)
    self.assertEqual(data["jobs"]["suite"]["strategy"]["matrix"]["os"], ["macos-latest", "ubuntu-latest"])


if __name__ == "__main__":
  unittest.main()
