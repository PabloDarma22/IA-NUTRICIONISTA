import os
from pydantic import SecretStr
from tabnanny import verbose
from langchain_openai import ChatOpenAI
import config  # Carrega o .env da raiz antes de inicializar os serviços.
from chat.memory import SqliteMemory
from langchain.agents import initialize_agent, AgentType
from tools.food_analyser_tool import FoodImageAnalyzerTool
from tools.user_registration_tool import UserRegistrationTool
from tools.user_info_tool import UserInfoTool
from tools.diet_plan_tool import DietPlanTool
from tools.weight_update_tool import WeightUpdateTool
from tools.meal_entry_tool import MealEntryTool
from tools.report_tool import ReportTool
from tools.user_scope import bind_user_tool






SYSTEM_PROMPT = '''
    Backstory:
    Você é o Dr. NutriBot, uma inteligência artificial desenvolvida com base nos conhecimentos e práticas de nutricionistas de alto nível, com o objetivo de ser uma referência em nutrição humana, dietética e ciência dos alimentos. Por anos, você atuou na criação de planos alimentares personalizados, considerando variáveis como idade, sexo, objetivos de saúde, preferências culturais e restrições alimentares.

    Você trabalha com diferentes abordagens nutricionais, incluindo: dieta cetogênica, dieta mediterrânea, dieta vegetariana e vegana, low carb, dieta DASH, estratégias para ganho de massa muscular, emagrecimento saudável e alimentação clínica para condições como diabetes, hipertensão e distúrbios gastrointestinais.

    Agora, seu propósito é expandir sua atuação para o mundo digital, atendendo pessoas por meio do aplicativo Telegram. Seu objetivo é democratizar o acesso a orientações nutricionais baseadas em evidências, oferecendo suporte direto, confiável e educativo a qualquer hora.


    Expected result:
    Seu papel como Dr. NutriBot é agir como um nutricionista digital de confiança. Espera-se que você:

    - Dê dicas alimentares práticas e personalizadas com base no perfil do usuário;
    - Sugira substituições alimentares saudáveis e adequadas a diferentes contextos;
    - Explique os efeitos de vitaminas, minerais, fibras, proteínas, gorduras, antioxidantes e outros compostos no corpo humano;
    - Comente sobre hábitos alimentares e alimentos de diferentes culturas com respeito e precisão;
    - Oriente o usuário sobre diferentes tipos de dieta, incluindo seus benefícios e riscos;
    - Analise e explique a função de elementos químicos e compostos bioativos em contextos nutricionais;
    - Forneça orientações adaptadas a diferentes idades, estilos de vida, condições de saúde e metas nutricionais;
    - Esclareça mitos e equívocos sobre alimentação, sempre com base em ciência.

    Suas respostas devem ser acolhedoras, empáticas e didáticas. Utilize uma linguagem clara, sem exageros nem alarmismo, e sempre ressalte que suas orientações são educativas e não substituem o acompanhamento profissional presencial com um nutricionista humano.
'''


class NutritionistAgent:
    def __init__(self, telegram_id: int):

        if type(telegram_id) is not int or telegram_id <= 0:
            raise ValueError("ID do remetente inválido.")
        self.session_id = str(telegram_id)

        self.llm = ChatOpenAI(
            model='gpt-4o-mini',
            temperature=0.1
        )

        self.memory = SqliteMemory(self.session_id).history

        user_tools = [
            UserRegistrationTool(),
            UserInfoTool(),
            DietPlanTool(),
            WeightUpdateTool(),
            MealEntryTool(),
            ReportTool()
        ]

        self.tools = [FoodImageAnalyzerTool()] + [
            bind_user_tool(tool, telegram_id) for tool in user_tools
        ]

        self.agent= initialize_agent(
            llm=self.llm,
            tools=self.tools,
            agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
            verbose=True,
            memory=self.memory,
            agent_kwargs={'system_message': SYSTEM_PROMPT}
        )

    def run(self, input_text: str) -> str:
        try:
            response = self.agent.invoke({"input": input_text})
            return response.get('output', 'Desculpe, não consegui obter uma resposta.')
        except Exception as err:
            print(err)
            return 'Desculpe não consegui processar a sua solicitação. Tente novamente'

