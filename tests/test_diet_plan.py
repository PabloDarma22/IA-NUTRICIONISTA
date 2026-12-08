"""Valida o plano mais recente em um banco temporário."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))

from tinydb import TinyDB
from database.engine import Engine
from repositories.diet_plan import DietPlanRepository
from repositories.user import UserRepository
from tools.diet_plan_tool import DietPlanTool


class DietPlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = TinyDB(Path(temp.name) / "db.json")
        self.addCleanup(self.db.close)
        patcher = patch.object(Engine, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = DietPlanRepository()

    def test_save_two_plans_and_query_latest_through_tool(self):
        UserRepository().create_user(900000099, "Perfil Fictício", "feminino", 30, "165", "68", "não", "Teste")
        tool = DietPlanTool()
        dates = [datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2026, 12, 2, tzinfo=timezone.utc)]
        with patch("models.diet_plan.datetime", wraps=datetime) as clock:
            clock.now.side_effect = dates
            for details in ["Plano inicial", "Plano atualizado"]:
                result = tool.invoke({"telegram_id": 900000099, "plan_details": details})
                self.assertIn("criado com sucesso", result)
        self.assertEqual(dates, [datetime.fromisoformat(r["created_at"]) for r in self.db.table("diet_plans").all()])
        # Um plano ainda mais recente de outro usuário não deve interferir.
        self.repo.create_diet_plan(900000098, "Plano de outro usuário")
        result = tool.invoke({"telegram_id": 900000099})
        self.assertIn("Plano atualizado", result)
        self.assertNotIn("Plano inicial", result)
        self.assertNotIn("Plano de outro usuário", result)

    def test_orders_by_creation_instant_not_insertion_or_iso_text(self):
        # 10h UTC é posterior a 11h no fuso +02:00 (9h UTC).
        for details, created_at in [
            ("Mais recente", "2026-12-02T10:00:00+00:00"),
            ("Mais antigo", "2026-12-02T11:00:00+02:00"),
        ]:
            self.db.table("diet_plans").insert(dict(user_id=900000099, details=details, created_at=created_at))
        latest = self.repo.get_latest_diet_plan_for_user(900000099)
        self.assertEqual("Mais recente", latest.details)

    def test_user_without_plan_returns_none(self):
        self.repo.create_diet_plan(900000098, "Outro usuário")
        self.assertIsNone(self.repo.get_latest_diet_plan_for_user(900000099))


def tearDownModule():
    Engine.db.close()


if __name__ == "__main__":
    unittest.main()
