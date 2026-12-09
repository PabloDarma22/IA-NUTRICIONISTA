"""Fluxo offline em bancos temporários, sem depender de contas pessoais."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tinydb import TinyDB
from database.engine import Engine
from repositories.user import UserRepository
from repositories.meal_entry import MealEntryRepository
from tools.report_tool import ReportTool
from tools.user_scope import bind_user_tool
from datetime import datetime


def run():
    with TemporaryDirectory() as tmp, TinyDB(Path(tmp) / "db.json") as db, patch.object(Engine, "db", db):
        UserRepository().create_user(123, "Avaliador fictício", "feminino", 30, "165", "68", "não", "Teste")
        # 01:00 UTC do dia 9 ainda é dia 8 em São Paulo.
        db.table("meal_entries").insert(dict(user_id=123, timestamp="2026-12-09T01:00:00Z", meal_description="Arroz e feijão"))
        assert len(MealEntryRepository().get_meal_entries_by_user_and_date(123, datetime(2026,12,8))) == 1
        with patch.object(ReportTool, "_generate_report_content", return_value="Relatório fictício: arroz e feijão."):
            result = bind_user_tool(ReportTool(), 123).invoke({"report_date":"2026-12-08"})
        assert "sucesso" in result and "arroz e feijão" in result
        assert len(db.table("reports")) == 1
    Engine.db.close()
    print("OK: cadastro → refeição → consulta no dia de São Paulo → relatório persistido (offline).")
