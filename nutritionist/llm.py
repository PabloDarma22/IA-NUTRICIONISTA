"""Cliente único: apenas modelos gratuitos do OpenRouter."""
import os
import re
import config
from langchain_openai import ChatOpenAI
from openai import APIError

LIMIT_MESSAGE = "O serviço gratuito de IA está indisponível ou atingiu a cota. Aguarde e tente novamente mais tarde. Nenhum modelo pago será utilizado."


def create_llm():
    model = (os.getenv("OPENROUTER_MODEL") or "openrouter/free").strip()
    if model != "openrouter/free" and not re.fullmatch(r"[\w.-]+/[\w.:-]+:free", model):
        raise ValueError("OPENROUTER_MODEL deve ser openrouter/free ou um ID terminado em :free.")
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise ValueError("Configure OPENROUTER_API_KEY no .env.")
    return ChatOpenAI(model=model, api_key=key, base_url="https://openrouter.ai/api/v1",
                      temperature=0.1, max_retries=0, timeout=60)
