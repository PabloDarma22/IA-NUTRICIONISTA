"""Fluxo de perfil com TinyDB temporário, sem Telegram ou OpenAI."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))

from tinydb import TinyDB
from database.engine import Engine
from repositories.user import UserRepository
from tools.user_registration_tool import UserRegistrationTool
from tools.user_info_tool import UserInfoTool


class ProfileUpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = TinyDB(Path(self.temp.name) / "db.json")
        self.addCleanup(self.db.close)
        patcher = patch.object(Engine, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.registration = UserRegistrationTool()
        self.info = UserInfoTool()
        self.profile = dict(
            telegram_id=900000099, name="Perfil Fictício", sex="feminino",
            age=30, height_cm="165", weight_kg="68", has_diabetes="não",
            goal="Melhorar hábitos alimentares",
        )

    def test_register_change_goal_and_query_persisted_profile(self):
        self.assertIn("registrado com sucesso", self.registration.invoke(self.profile))
        other = dict(self.profile, telegram_id=900000098, name="Outro Perfil")
        self.registration.invoke(other)
        self.assertIn(self.profile["goal"], self.info.invoke({"telegram_id": self.profile["telegram_id"]}))
        changed = dict(self.profile, goal="Ganhar massa muscular")
        self.assertEqual("Informações atualizadas com sucesso.", self.registration.invoke(changed))
        result = self.info.invoke({"telegram_id": self.profile["telegram_id"]})
        self.assertIn("Objetivo: Ganhar massa muscular", result)
        self.assertNotIn(self.profile["goal"], result)
        with TinyDB(Path(self.temp.name) / "db.json") as reopened:
            records = reopened.table("users").all()
        self.assertEqual(2, len(records))
        self.assertEqual(changed, next(r for r in records if r["telegram_id"] == changed["telegram_id"]))
        self.assertEqual(other, next(r for r in records if r["telegram_id"] == other["telegram_id"]))

    def test_missing_profile_returns_false_without_creating_record(self):
        self.assertFalse(UserRepository().update_user(**self.profile))
        self.assertEqual([], self.db.table("users").all())

    def test_identical_profile_does_not_report_update_success(self):
        self.registration.invoke(self.profile)
        self.assertFalse(UserRepository().update_user(**self.profile))
        self.assertEqual("Nenhuma informação foi alterada no perfil.", self.registration.invoke(self.profile))

    def test_tool_does_not_report_success_when_update_fails(self):
        self.registration.invoke(self.profile)
        with patch.object(UserRepository, "update_user", return_value=False):
            result = self.registration.invoke(dict(self.profile, goal="Novo objetivo"))
        self.assertNotIn("sucesso", result)
        self.assertIn(self.profile["goal"], self.info.invoke({"telegram_id": self.profile["telegram_id"]}))


def tearDownModule():
    Engine.db.close()


if __name__ == "__main__":
    unittest.main()
