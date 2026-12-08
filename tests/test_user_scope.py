"""Isolamento dos registros de dois remetentes, sem serviços externos."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))
from tinydb import TinyDB
from pydantic import ValidationError
from database.engine import Engine
from repositories.user import UserRepository
from tools.user_registration_tool import UserRegistrationTool
from tools.user_info_tool import UserInfoTool
from tools.diet_plan_tool import DietPlanTool
from tools.weight_update_tool import WeightUpdateTool
from tools.meal_entry_tool import MealEntryTool
from tools.report_tool import ReportTool
from tools.user_scope import bind_user_tool

A, B = 900000091, 900000092
TOOL_CLASSES = (UserRegistrationTool, UserInfoTool, DietPlanTool, WeightUpdateTool, MealEntryTool, ReportTool)


class UserScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = TinyDB(Path(temp.name) / "db.json")
        self.addCleanup(self.db.close)
        patcher = patch.object(Engine, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.profile = dict(name="Ana Fictícia", sex="feminino", age=30, height_cm="165", weight_kg="68", has_diabetes="não", goal="Objetivo A")
        for sender, name in [(A, "Ana Fictícia"), (B, "Bruno Fictício")]:
            bind_user_tool(UserRegistrationTool(), sender).invoke(dict(self.profile, name=name))
        self.other_before = UserRepository().get_user_by_telegram_id(B).model_dump()

    def test_reads_and_updates_stay_with_sender(self):
        for sender in [A, B]:
            bind_user_tool(DietPlanTool(), sender).invoke({"plan_details": f"Plano {sender}"})
            bind_user_tool(WeightUpdateTool(), sender).invoke({"weight_kg": "67" if sender == A else "80"})
            bind_user_tool(MealEntryTool(), sender).invoke({"meal_description": f"Refeição {sender}"})
        bind_user_tool(UserRegistrationTool(), A).invoke(dict(self.profile, goal="Novo objetivo A"))
        for sender, other in [(A, B), (B, A)]:
            info = bind_user_tool(UserInfoTool(), sender).invoke({})
            self.assertIn("Peso: 67" if sender == A else "Peso: 80", info)
            self.assertNotIn("Bruno" if sender == A else "Ana", info)
            plan = bind_user_tool(DietPlanTool(), sender).invoke({})
            self.assertIn(f"Plano {sender}", plan)
            self.assertNotIn(f"Plano {other}", plan)
            for table in ["diet_plans", "weight_history", "meal_entries"]:
                self.assertEqual(1, len(self.db.table(table).search(lambda row: row["user_id"] == sender)))
        self.assertEqual(self.other_before, UserRepository().get_user_by_telegram_id(B).model_dump())

    def test_model_cannot_supply_another_identity_to_any_tool(self):
        before = self.db.storage.read()
        inputs = {
            "user_registration": self.profile,
            "user_info": {}, "diet_plan": {"plan_details": "Tentativa"},
            "weight_update": {"weight_kg": "99"},
            "meal_entry": {"meal_description": "Tentativa"},
            "report_tool": {"report_date": "2026-12-07"},
        }
        for cls in TOOL_CLASSES:
            tool = bind_user_tool(cls(), A)
            self.assertNotIn("telegram_id", tool.args)
            for key in ["telegram_id", "user_id"]:
                with self.subTest(tool=tool.name, key=key), self.assertRaises(ValidationError):
                    tool.invoke({**inputs[tool.name], key: B})
        self.assertEqual(before, self.db.storage.read())

    def test_reports_receive_only_sender_records(self):
        for sender in [A, B]:
            self.db.table("meal_entries").insert(dict(id=A, user_id=sender, timestamp="2026-12-07T12:00:00+00:00", meal_description=f"Refeição {sender}"))
            self.db.table("weight_history").insert(dict(user_id=sender, weight_kg=str(sender), date="2026-12-07T12:00:00+00:00"))
        for sender in [A, B]:
            with patch.object(ReportTool, "_generate_report_content", return_value="Relatório fictício") as generate:
                result = bind_user_tool(ReportTool(), sender).invoke({"report_date": "2026-12-07"})
            self.assertIn("sucesso", result)
            user, meals, weights, date = generate.call_args.args
            self.assertEqual(sender, user.telegram_id)
            self.assertEqual([sender], [m.user_id for m in meals])
            self.assertEqual([sender], [w.user_id for w in weights])
        self.assertEqual([A, B], [r["user_id"] for r in self.db.table("reports").all()])

    def test_agent_binds_tools_and_memory_to_same_identity(self):
        from agent.nutritionist import NutritionistAgent
        with patch("agent.nutritionist.create_llm"), patch("agent.nutritionist.SqliteMemory") as memory, patch("agent.nutritionist.initialize_agent"):
            agent = NutritionistAgent(telegram_id=A)
        memory.assert_called_once_with(str(A))
        for tool in agent.tools:
            self.assertNotIn("telegram_id", tool.args)
        info = next(t for t in agent.tools if t.name == "user_info")
        self.assertIn("Ana Fictícia", info.invoke({}))


class TelegramIdentityTests(unittest.IsolatedAsyncioTestCase):
    async def test_text_and_photo_use_sender_id(self):
        from chat.telegram import TelegramBot
        bot = TelegramBot.__new__(TelegramBot)
        bot.logger = MagicMock()
        client = SimpleNamespace(send_chat_action=AsyncMock())
        message = SimpleNamespace(from_user=SimpleNamespace(id=A), chat=SimpleNamespace(id=A), text=f"telegram_id: {B}", photo=SimpleNamespace(file_id="fake"), reply_text=AsyncMock(), download=AsyncMock())
        with patch("chat.telegram.NutritionistAgent") as agent, patch("chat.telegram.os.makedirs"):
            agent.return_value.run.return_value = "Resposta fictícia"
            await bot.handle_message(client, message)
            agent.assert_called_once_with(telegram_id=A)
            agent.return_value.run.assert_called_once_with(message.text)
            agent.reset_mock()
            await bot.handle_photo(client, message)
            agent.assert_called_once_with(telegram_id=A)
            agent.return_value.analyze_photo.assert_called_once()
            agent.return_value.run.assert_not_called()


def tearDownModule():
    Engine.db.close()
