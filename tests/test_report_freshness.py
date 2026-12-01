import unittest
from datetime import datetime, timedelta, timezone

from scripts.report_freshness import should_sync


class ReportFreshnessTest(unittest.TestCase):
    def test_skips_recent_report(self) -> None:
        now = datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)
        self.assertFalse(should_sync(now - timedelta(minutes=89), now))

    def test_runs_after_ninety_minutes(self) -> None:
        now = datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)
        self.assertTrue(should_sync(now - timedelta(minutes=90), now))

    def test_runs_when_report_is_missing(self) -> None:
        self.assertTrue(should_sync(None, datetime.now(timezone.utc)))


if __name__ == "__main__":
    unittest.main()
