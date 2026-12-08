"""Expõe ao modelo ferramentas vinculadas ao remetente autenticado."""
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import ConfigDict, create_model


class SenderTool(StructuredTool):
    def _to_args_and_kwargs(self, tool_input, tool_call_id):
        # LangChain ignora a validação quando o schema não tem campos.
        # Validamos também consultas sem argumentos para rejeitar IDs extras.
        self.args_schema.model_validate(tool_input)
        return super()._to_args_and_kwargs(tool_input, tool_call_id)


def bind_user_tool(tool: BaseTool, telegram_id: int) -> StructuredTool:
    if type(telegram_id) is not int or telegram_id <= 0:
        raise ValueError("ID do remetente inválido.")

    fields = tool.get_input_schema().model_fields
    if "telegram_id" not in fields:
        raise ValueError("Ferramenta sem identificação de usuário.")
    schema = create_model(
        f"{tool.name}SenderInput",
        __config__=ConfigDict(extra="forbid"),
        **{
            name: (field.annotation, field)
            for name, field in fields.items()
            if name != "telegram_id"
        },
    )

    def run_for_sender(**kwargs):
        return tool.invoke({**kwargs, "telegram_id": telegram_id})

    return SenderTool.from_function(
        func=run_for_sender,
        name=tool.name,
        description=(
            tool.description
            + " A ferramenta opera exclusivamente sobre o remetente atual. "
            "Não solicite nem forneça IDs de usuário; a identidade é definida pelo código."
        ),
        args_schema=schema,
    )
