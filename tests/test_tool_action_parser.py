import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'nutritionist'))
from agent.output_parser import ToolActionParser
from langchain_core.agents import AgentAction
from langchain_core.exceptions import OutputParserException
from langchain_core.language_models.fake_chat_models import FakeListChatModel

class ToolActionParserTests(unittest.TestCase):
    def test_bare_and_fenced_actions(self):
        action = '{"action":"report_tool","action_input":{"report_date":"2025-01-24"}}'
        for text in [action, '```json\n'+action+'\n```', 'Vou gerar o relatório:\n'+action, action.replace('\n','\\\n'), action.replace(' ', '&#x20;')]:
            parsed = ToolActionParser().parse(text)
            self.assertIsInstance(parsed, AgentAction)
            self.assertEqual('report_tool', parsed.tool)
            self.assertEqual({'report_date':'2025-01-24'}, parsed.tool_input)

    def test_invalid_action_is_not_displayed(self):
        with self.assertRaises(OutputParserException):
            ToolActionParser().parse('{"action":')

    def test_agent_executes_report_action_before_replying(self):
        from agent.nutritionist import NutritionistAgent
        from langchain.memory import ConversationBufferMemory
        from tools.report_tool import ReportTool
        from types import SimpleNamespace
        llm = FakeListChatModel(responses=[
            '{"action":"report_tool","action_input":{"report_date":"2025-01-24"}}',
            '{"action":"Final Answer","action_input":"Relatório concluído."}',
        ])
        memory = ConversationBufferMemory(memory_key='chat_history', return_messages=True)
        calls = []
        def fake_report(self, telegram_id: int, report_date: str):
            calls.append((telegram_id, report_date))
            return 'Relatório fictício'
        with patch('agent.nutritionist.create_llm',return_value=llm), patch('agent.nutritionist.SqliteMemory',return_value=SimpleNamespace(history=memory)), patch.object(ReportTool,'_run',new=fake_report):
            agent=NutritionistAgent(123)
            result=agent.run('Relatório do dia 24/01/2025')
        self.assertEqual([(123, '2025-01-24')], calls)
        self.assertEqual('Relatório concluído.',result)

    def test_action_inside_final_answer_is_executed(self):
        import json
        nested = json.dumps({'action':'Final Answer','action_input':json.dumps({'action':'report_tool','action_input':{'report_date':'2026-12-08'}})})
        result = ToolActionParser().parse(nested)
        self.assertIsInstance(result, AgentAction)
        self.assertEqual('report_tool', result.tool)
