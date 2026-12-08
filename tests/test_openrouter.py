import sys, os, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'nutritionist'))
from llm import create_llm, LIMIT_MESSAGE
from openai import RateLimitError
import httpx

class OpenRouterTests(unittest.TestCase):
    def test_free_only(self):
        for model in ['openrouter/free', 'vendor/model:free']:
            with patch.dict(os.environ, OPENROUTER_MODEL=model, OPENROUTER_API_KEY='test'), patch('llm.ChatOpenAI') as client:
                create_llm()
                self.assertEqual(model, client.call_args.kwargs['model'])
                self.assertEqual(0, client.call_args.kwargs['max_retries'])
                self.assertEqual('https://openrouter.ai/api/v1', client.call_args.kwargs['base_url'])
                self.assertNotIn('extra_body', client.call_args.kwargs)
        for model in ['openrouter/auto','gpt-4o-mini','vendor/paid','', 'vendor/model:free,paid']:
            with patch.dict(os.environ, OPENROUTER_MODEL=model, OPENROUTER_API_KEY='test'), self.assertRaises(ValueError):
                create_llm()

    def test_limit_stops_agent(self):
        from agent.nutritionist import NutritionistAgent
        from unittest.mock import MagicMock
        agent=NutritionistAgent.__new__(NutritionistAgent)
        agent.agent=MagicMock()
        agent.agent.invoke.side_effect=RateLimitError('quota', response=httpx.Response(429,request=httpx.Request('POST','https://openrouter.ai')),body=None)
        self.assertEqual(LIMIT_MESSAGE,agent.run('Teste'))
        self.assertEqual(1,agent.agent.invoke.call_count)
