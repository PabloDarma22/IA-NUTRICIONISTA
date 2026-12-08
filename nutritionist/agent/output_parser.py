"""Reconhece ações mesmo com texto, cercas ou escape de apresentação."""
import html
import json
import re
from langchain.agents.structured_chat.output_parser import StructuredChatOutputParser
from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.exceptions import OutputParserException


def action_payload(text):
    normalized = html.unescape(text).replace('\\\r\n', '\n').replace('\\\n', '\n')
    decoder = json.JSONDecoder()
    for match in re.finditer(r'\{', normalized):
        try:
            payload, _ = decoder.raw_decode(normalized[match.start():])
        except ValueError:
            continue
        if isinstance(payload, dict) and 'action' in payload:
            return payload
    return None


class ToolActionParser(StructuredChatOutputParser):
    def parse(self, text):
        payload = action_payload(text)
        if payload is not None:
            action = payload.get('action')
            arguments = payload.get('action_input', {})
            if action == 'Final Answer':
                if isinstance(arguments, str) and action_payload(arguments) is not None:
                    return self.parse(arguments)
                if not isinstance(arguments, str):
                    raise OutputParserException('A resposta final deve ser texto.', llm_output=text)
                return AgentFinish({'output': arguments}, text)
            if not isinstance(action, str) or not isinstance(arguments, dict):
                raise OutputParserException('Ação ou argumentos inválidos.', llm_output=text)
            return AgentAction(action, arguments, text)
        if re.search(r'["\']action["\']\s*:', html.unescape(text)):
            raise OutputParserException('Ação JSON inválida. Emita uma única ação válida.', llm_output=text)
        return super().parse(text)
