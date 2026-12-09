from dates import on_day
from datetime import datetime
from typing import Optional
from langchain.tools import BaseTool
from llm import create_llm, APIError, LIMIT_MESSAGE
from models import User, weight_history
from repositories.report import ReportRepository
from repositories.user import UserRepository
from repositories.meal_entry import MealEntryRepository
from repositories.weight_history import WeightHistoryRepository


class ReportTool(BaseTool):
    name: str = "report_tool"
    description: str = (
        "Use esta ferramenta para gerar um relatório para um usuário."
        "Entrada: data para qual o relatório é solicitado no formato ISO para ser usada na função datetime.fromisoformat."
    )

    def __init__(self):
        super().__init__()
        self._user_repo = UserRepository()
        self._weight_history_repo = WeightHistoryRepository()
        self._meal_entry_repo = MealEntryRepository()
        self._report_repo = ReportRepository()


    def _run(self, telegram_id: int, report_date: str):
        try:
            user = self._user_repo.get_user_by_telegram_id(telegram_id)
            if not user:
                return "Usuário não encontrado. Por favor, registre o usuário primeiro."

            requested_date = datetime.fromisoformat(report_date)
            meal_entries = self._meal_entry_repo.get_meal_entries_by_user_and_date(
                telegram_id, requested_date
            )
            weight_history = [
                entry
                for entry in self._weight_history_repo.get_weight_history(telegram_id)
                if on_day(entry.date, requested_date)
            ]

            report_content = self._generate_report_content(user, meal_entries, weight_history, report_date)

            self._report_repo.create_report(user.telegram_id, report_content)

            return f"Relatório gerado com sucesso para {user.name}:\n{report_content}"


        except APIError:
            raise
        except Exception as err:
            return f"Erro para gerar o relatório "

            
    def _generate_report_content(self, user: User, meal_entries: list, weight_history: list, date: str) -> str:
        instructions = f'''
        Objetivo: Gerar um relatório de hábitos alimentares e histórico de peso do usuário filtrado por uma data específica.

        Instruções: Você é um agente que gera relatórios personalizados com base nos dados do usuário.
        O usuário vai fornecer os dados e uma data, e você deve gerar um relatório contendo informações relevantes de refeições e histórico de peso somente para esta data.
        Se não houver dados para a data específicada,  relatório deve informar que não foram encontradas informações.

        Dados do usuário
        {user.model_dump_json()}

        Dados de alimentação
        {meal_entries}

        Dados de peso
        {weight_history}

        Data de corte
        {date}
        '''

        llm = create_llm()
        response = llm.invoke(instructions)
        content = response.content
        if isinstance(content, list):
            content = "\n".join(str(item) for item in content)
        return content


    async def _arun(self, telegram_id: str, report_date: Optional[str]=None) -> str: 
        raise NotImplementedError ("Execução assíncrona não suportada.")


