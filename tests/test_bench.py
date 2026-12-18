import os
import statistics
import sys
import unittest

from tests import bench


@unittest.skipIf(os.environ.get("NOCAP_SKIP_BENCH"), "NOCAP_SKIP_BENCH is set")
class BenchTest(unittest.TestCase):
  def test_median_render_with_a_10_mb_transcript_is_under_200_ms(self):
    times = bench.measure()
    median = statistics.median(times)
    print("bench: median %.0f ms over %d renders (min %.0f, max %.0f)"
          % (median, len(times), min(times), max(times)), file=sys.stderr)
    if sys.platform == "darwin":
      self.assertLess(median, bench.BUDGET_MS)
    else:
      # Other runners are too varied for the 200 ms budget; this only catches a blow-up.
      self.assertLess(median, 5 * bench.BUDGET_MS)


if __name__ == "__main__":
  unittest.main()
