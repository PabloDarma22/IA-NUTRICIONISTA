"""Datas novas por registro, serialização ISO e preservação do legado."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "nutritionist"))
sys.path.insert(0, str(ROOT))
from tinydb import TinyDB
from database.engine import Engine
from models import MealEntry, WeightHistory, DietPlan, Report
from repositories.meal_entry import MealEntryRepository
from repositories.weight_history import WeightHistoryRepository
from repositories.diet_plan import DietPlanRepository
from repositories.report import ReportRepository
from scripts.audit_legacy_dates import audit

CASES = [
    ("meal_entry", MealEntry, "timestamp", {"meal_description": "Teste"}, "meal_entries", lambda: MealEntryRepository().create_meal_entry(1, "Teste")),
    ("weight_history", WeightHistory, "date", {"weight_kg": "68"}, "weight_history", lambda: WeightHistoryRepository().add_weight_entry(1, "68")),
    ("diet_plan", DietPlan, "created_at", {"details": "Teste"}, "diet_plans", lambda: DietPlanRepository().create_diet_plan(1, "Teste")),
    ("report", Report, "date", {"content": "Teste"}, "reports", lambda: ReportRepository().create_report(1, "Teste")),
]


class RecordDateTests(unittest.TestCase):
    def test_each_creation_has_current_date_and_consistent_persisted_iso(self):
        dates = [datetime(2026, 12, 1, 12, tzinfo=timezone.utc), datetime(2026, 12, 2, 12, tzinfo=timezone.utc)]
        with tempfile.TemporaryDirectory() as temp, TinyDB(Path(temp) / "db.json") as db, patch.object(Engine, "db", db):
            for module, model, field, payload, table, create in CASES:
                with self.subTest(model=module), patch(f"models.{module}.datetime", wraps=datetime) as clock:
                    clock.now.side_effect = dates
                    created = [create(), create()]
                    self.assertEqual(dates, [getattr(record, field) for record in created])
                    self.assertEqual(["2026-12-01T12:00:00Z", "2026-12-02T12:00:00Z"], [r[field] for r in db.table(table).all()])
                    self.assertEqual(dates, [getattr(model(**r), field) for r in db.table(table).all()])
            reports = ReportRepository().get_reports_by_user_and_date(1, dates[1])
            self.assertEqual([dates[1]], [r.date for r in reports])

    def test_explicit_existing_dates_are_preserved(self):
        stored = "2020-04-05T12:34:56.123456-03:00"
        for module, model, field, payload, table, create in CASES:
            with self.subTest(model=module), patch(f"models.{module}.datetime", wraps=datetime) as clock:
                record = model(user_id=1, **payload, **{field: stored})
                self.assertEqual(datetime.fromisoformat(stored), getattr(record, field))
                clock.now.assert_not_called()

    def test_legacy_audit_identifies_uncertainty_without_changing_data(self):
        import copy
        data = {"reports": {
            "1": {"date": "2020-04-05T12:00:00+00:00"},
            "2": {"date": "2020-04-05T12:00:00+00:00"},
            "3": {}, "4": {"date": "inválida"},
            "5": {"date": "2020-04-05T12:00:00"},
        }}
        original = copy.deepcopy(data)
        result = audit(data)
        self.assertEqual(original, data)
        self.assertEqual(5, len(result))
        self.assertTrue(all(r["real_creation_time"] == "unknown" for r in result))
        self.assertIn("repetida", " ".join(result[0]["reasons"]))
        self.assertIn("inválida", " ".join(result[2]["reasons"]))
        self.assertIn("Fuso", " ".join(result[4]["reasons"]))


def tearDownModule():
    Engine.db.close()
