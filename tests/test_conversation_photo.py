"""Integra prompt, SQLite e envio multimodal com respostas locais simuladas."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from functools import partial

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nutritionist"))
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage
from agent.nutritionist import NutritionistAgent, SYSTEM_PROMPT
from chat.memory import SqliteMemory
from PIL import Image
from llm import LIMIT_MESSAGE
from openai import RateLimitError
import httpx


class ConversationPhotoTests(unittest.TestCase):
    def test_history_reaches_model_after_recreating_agent(self):
        prompts = []
        from langchain_core.callbacks import BaseCallbackHandler
        class Capture(BaseCallbackHandler):
            def on_chat_model_start(self, serialized, messages, **kwargs):
                prompts.append(messages[0])
        llm = FakeListChatModel(responses=['Olá, Ana.', 'Você informou 30 anos.'], callbacks=[Capture()])
        with tempfile.TemporaryDirectory() as tmp:
            memories = []
            def memory(session):
                result = SqliteMemory(session, 'sqlite:///' + str(Path(tmp)/'memory.db'))
                memories.append(result)
                return result
            with patch('agent.nutritionist.create_llm', return_value=llm), patch('agent.nutritionist.SqliteMemory', side_effect=memory):
                first = NutritionistAgent(123)
                first.run('Meu nome é Ana e tenho 30 anos.')
                second = NutritionistAgent(123)
                second.run('Qual é minha idade?')
                other = NutritionistAgent(456)
                other.run('Olá')
            self.assertIn(SYSTEM_PROMPT.strip(), prompts[1][0].content)
            self.assertTrue(any(m.content == 'Meu nome é Ana e tenho 30 anos.' for m in prompts[1]))
            self.assertFalse(any(m.content == 'Meu nome é Ana e tenho 30 anos.' for m in prompts[2]))
            for item in memories:
                item.engine.dispose()

    def test_photo_is_sent_as_image_and_analysis_is_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'meal.png'
            Image.new('RGBA', (4,4), 'red').save(path)
            agent = NutritionistAgent.__new__(NutritionistAgent)
            agent.memory = MagicMock()
            agent.agent = MagicMock()
            client = MagicMock()
            client.invoke.return_value = AIMessage(content='Alimentos identificados: exemplo fictício.')
            with patch('tools.food_analyser_tool.create_llm', return_value=client):
                response = agent.analyze_photo(str(path))
            self.assertEqual('Alimentos identificados: exemplo fictício.', response)
            content = client.invoke.call_args.args[0][0].content
            self.assertTrue(content[1]['image_url']['url'].startswith('data:image/jpeg;base64,'))
            agent.agent.invoke.assert_not_called()
            self.assertNotIn(str(path), str(agent.memory.save_context.call_args))
            agent.memory.save_context.assert_called_once()

    def test_photo_quota_does_not_fallback_or_save_failed_analysis(self):
        agent = NutritionistAgent.__new__(NutritionistAgent)
        agent.memory = MagicMock()
        error = RateLimitError('quota', response=httpx.Response(429, request=httpx.Request('POST', 'https://openrouter.ai')), body=None)
        with patch('agent.nutritionist.FoodImageAnalyzerTool') as tool:
            tool.return_value.invoke.side_effect = error
            self.assertEqual(LIMIT_MESSAGE, agent.analyze_photo('/tmp/photo.jpg'))
            tool.return_value.invoke.assert_called_once()
        agent.memory.save_context.assert_not_called()
