"""Dois usuários x dois dias: nenhum registro de outro usuário/dia retorna."""
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))
from tinydb import TinyDB
from database.engine import Engine
from models import MealEntry, Report, WeightHistory
from repositories.meal_entry import MealEntryRepository
from repositories.report import ReportRepository
from repositories.user import UserRepository
from tools.report_tool import ReportTool
from tools.user_scope import bind_user_tool

USERS = (900000091, 900000092)
DAYS = ("2026-12-01", "2026-12-02")


class UserDayFilterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = TinyDB(Path(temp.name) / "db.json")
        self.addCleanup(self.db.close)
        patcher = patch.object(Engine, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        for user in USERS:
            UserRepository().create_user(user, f"Fictício {user}", "feminino", 30, "165", "68", "não", "Teste")
            for day in DAYS:
                # Inclui os limites inicial e final de cada dia.
                for time in ("00:00:00", "23:59:59.999999"):
                    stamp = f"{day}T{time}-03:00"
                    marker = f"{user}/{day}/{time}"
                    self.db.table("meal_entries").insert(MealEntry(user_id=user, timestamp=stamp, meal_description=marker).model_dump(mode="json"))
                    self.db.table("reports").insert(Report(user_id=user, date=stamp, content=marker).model_dump(mode="json"))
                    self.db.table("weight_history").insert(WeightHistory(user_id=user, date=stamp, weight_kg="68").model_dump(mode="json"))

    def test_meals_and_reports_match_only_requested_user_and_day(self):
        for user in USERS:
            for day in DAYS:
                for repo, method, field, content in [
                    (MealEntryRepository(), "get_meal_entries_by_user_and_date", "timestamp", "meal_description"),
                    (ReportRepository(), "get_reports_by_user_and_date", "date", "content"),
                ]:
                    with self.subTest(user=user, day=day, query=method):
                        records = getattr(repo, method)(user, datetime.fromisoformat(day))
                        self.assertEqual(2, len(records))
                        self.assertEqual({f"{user}/{day}/00:00:00", f"{user}/{day}/23:59:59.999999"}, {getattr(r, content) for r in records})
                        self.assertTrue(all(r.user_id == user and getattr(r, field).date().isoformat() == day for r in records))

    def test_report_generation_receives_only_requested_user_and_day(self):
        for user in USERS:
            for day in DAYS:
                with self.subTest(user=user, day=day), patch.object(ReportTool, "_generate_report_content", return_value="Relatório fictício") as generate:
                    result = bind_user_tool(ReportTool(), user).invoke({"report_date": day})
                    self.assertIn("sucesso", result)
                    profile, meals, weights, requested = generate.call_args.args
                    self.assertEqual(user, profile.telegram_id)
                    self.assertEqual(day, requested)
                    self.assertEqual(2, len(meals))
                    self.assertEqual(2, len(weights))
                    self.assertTrue(all(r.user_id == user and r.timestamp.date().isoformat() == day for r in meals))
                    self.assertTrue(all(r.user_id == user and r.date.date().isoformat() == day for r in weights))

    def test_no_matches_returns_empty_list(self):
        for repo, method in [(MealEntryRepository(), "get_meal_entries_by_user_and_date"), (ReportRepository(), "get_reports_by_user_and_date")]:
            with self.subTest(query=method):
                self.assertEqual([], getattr(repo, method)(USERS[0], datetime(2026, 12, 3)))
                self.assertEqual([], getattr(repo, method)(999999999, datetime.fromisoformat(DAYS[0])))


def tearDownModule():
    Engine.db.close()
