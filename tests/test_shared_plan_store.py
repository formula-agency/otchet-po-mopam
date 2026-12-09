from __future__ import annotations

import json
import unittest
import sys
from datetime import date
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from import_megafon_calls import empty_metric_row  # noqa: E402
from shared_plan_store import (  # noqa: E402
    build_shared_plan_rows,
    merge_shared_daily_plan_rows,
    merge_shared_plan_rows,
    plan_warnings_for_month,
)


class SharedPlanMergeTest(unittest.TestCase):
    def test_december_plan_is_set_for_active_scoreboard_mops(self) -> None:
        store_path = Path(__file__).resolve().parents[1] / "manual-data" / "shared-plans.json"
        store = json.loads(store_path.read_text(encoding="utf-8"))
        plans = store["months"]["2026-12"]["plans"]
        november_air_plans = {
            plan["mopName"]: plan["airTimePlanSeconds"]
            for plan in store["months"]["2026-11"]["plans"]
        }
        self.assertEqual(len(plans), 15)
        self.assertNotIn("Войнов Данил", {plan["mopName"] for plan in plans})
        for plan in plans:
            self.assertEqual(plan["airTimePlanSeconds"], november_air_plans[plan["mopName"]])
            self.assertEqual(
                (
                    plan["meetingsPlan"],
                    plan["reservationsPlan"],
                    plan["approvedMortgagesPlan"],
                    plan["salesPlan"],
                ),
                (16, 16, 8, 2),
            )
        rows = [
            row for row in build_shared_plan_rows(store)
            if row["weekStart"].startswith("2026-12")
        ]
        self.assertEqual(len(rows), 60)
        self.assertEqual(sum(row["meetingsPlan"] for row in rows), 240)
        self.assertEqual(sum(row["airTimePlanSeconds"] for row in rows), 4400 * 60)
        self.assertEqual(
            sum(row["targetMinutesAfterMeetingPlanSeconds"] for row in rows),
            1540 * 60,
        )

    def test_keeps_plan_error_when_current_month_has_no_shared_plan(self) -> None:
        warning = "Планы не загружены: доступ запрещен"
        self.assertEqual(
            plan_warnings_for_month([warning], {"2026-11": {}}, "2026-12"),
            [warning],
        )
        self.assertEqual(
            plan_warnings_for_month([warning], {"2026-12": {}}, "2026-12"),
            [],
        )

    def test_merges_duplicate_mop_rows_before_applying_plan(self) -> None:
        fact_by_id = empty_metric_row(
            date(2026, 10, 1),
            mop_name="Жуков Лев",
            mop_id="194",
            manual_aggregate=False,
        )
        fact_by_id.update({"meetingsFact": 2, "airTimeFactSeconds": 120})
        fact_by_name = empty_metric_row(
            date(2026, 10, 1),
            mop_name="Жуков Лев",
            mop_id="",
            manual_aggregate=False,
        )
        fact_by_name.update({"reservationsFact": 1, "airTimeFactSeconds": 60})
        shared_plan = empty_metric_row(
            date(2026, 10, 1),
            mop_name="Жуков Лев",
            mop_id="194",
            manual_aggregate=False,
        )
        shared_plan.update({
            "salesPlan": 1,
            "meetingsPlan": 3,
            "reservationsPlan": 2,
            "approvedMortgagesPlan": 1,
            "airTimePlanSeconds": 6000,
            "planSource": "shared_upload",
            "sharedPlanOnlyRow": True,
        })
        payload = {"baseRows": [fact_by_id, fact_by_name]}

        rows = merge_shared_plan_rows(payload, [shared_plan])

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["mopId"], "194")
        self.assertEqual(rows[0]["meetingsFact"], 2)
        self.assertEqual(rows[0]["reservationsFact"], 1)
        self.assertEqual(rows[0]["airTimeFactSeconds"], 180)
        self.assertEqual(rows[0]["meetingsPlan"], 3)
        self.assertEqual(rows[0]["airTimePlanSeconds"], 6000)

    def test_merges_duplicate_daily_fact_rows(self) -> None:
        first = empty_metric_row(
            date(2026, 10, 1),
            mop_name="Жуков Лев",
            mop_id="194",
            manual_aggregate=False,
        )
        first.update({"date": "2026-10-01", "meetingsFact": 1})
        second = empty_metric_row(
            date(2026, 10, 1),
            mop_name="Жуков Лев",
            mop_id="",
            manual_aggregate=False,
        )
        second.update({"date": "2026-10-01", "meetingsFact": 2})
        payload = {"baseRows": [], "dailyRows": [first, second]}

        rows = merge_shared_daily_plan_rows(payload)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["meetingsFact"], 3)


if __name__ == "__main__":
    unittest.main()
