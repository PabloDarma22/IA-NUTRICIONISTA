"""Valida pesagens persistidas e o peso exibido no perfil."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))

from tinydb import TinyDB
from database.engine import Engine
from repositories.user import UserRepository
from repositories.weight_history import WeightHistoryRepository
from tools.user_info_tool import UserInfoTool
from tools.weight_update_tool import WeightUpdateTool


class WeightHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "db.json"
        self.db = TinyDB(self.path)
        self.addCleanup(self.db.close)
        patcher = patch.object(Engine, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        UserRepository().create_user(900000099, "Perfil Fictício", "feminino", 30, "165", "68", "não", "Teste")
        self.repo = WeightHistoryRepository()
        self.info = UserInfoTool()

    def test_profile_uses_registered_weight_without_history(self):
        self.assertEqual([], self.repo.get_weight_history(900000099))
        self.assertIn("Peso: 68\n", self.info.invoke({"telegram_id": 900000099}))

    def test_two_weighings_persist_dates_history_and_latest_profile_weight(self):
        dates = [datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2026, 12, 2, tzinfo=timezone.utc)]
        tool = WeightUpdateTool()
        with patch("models.weight_history.datetime", wraps=datetime) as clock:
            clock.now.side_effect = dates
            for weight in ["67.5", "67"]:
                self.assertIn("Peso atualizado com sucesso", tool.invoke({"telegram_id": 900000099, "weight_kg": weight}))
        with TinyDB(self.path) as reopened:
            records = reopened.table("weight_history").all()
        self.assertEqual(["67.5", "67"], [r["weight_kg"] for r in records])
        self.assertTrue(all(isinstance(r["date"], str) for r in records))
        self.assertEqual(dates, [datetime.fromisoformat(r["date"]) for r in records])
        history = self.repo.get_weight_history(900000099)
        self.assertEqual(["67.5", "67"], [entry.weight_kg for entry in history])
        self.assertEqual(dates, [entry.date for entry in history])
        self.assertIn("Peso: 67\n", self.info.invoke({"telegram_id": 900000099}))
        self.assertEqual("68", UserRepository().get_user_by_telegram_id(900000099).weight_kg)

    def test_latest_weight_by_date_and_user_not_insertion_order(self):
        for user_id, weight, date in [
            (900000099, "66", "2026-12-02T10:00:00+00:00"),
            (900000099, "67", "2026-12-02T11:00:00+02:00"),
            (900000098, "90", "2026-12-03T12:00:00+00:00"),
        ]:
            self.db.table("weight_history").insert(dict(user_id=user_id, weight_kg=weight, date=date))
        self.assertEqual(["67", "66"], [r.weight_kg for r in self.repo.get_weight_history(900000099)])
        self.assertIn("Peso: 66\n", self.info.invoke({"telegram_id": 900000099}))

    def test_unknown_user_does_not_create_weighing(self):
        self.assertIn("Usuário não encontrado", WeightUpdateTool().invoke({"telegram_id": 900000098, "weight_kg": "70"}))
        self.assertEqual([], self.db.table("weight_history").all())


def tearDownModule():
    Engine.db.close()


if __name__ == "__main__":
    unittest.main()
