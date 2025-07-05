import os
from tabnanny import verbose 
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from nutritionist.chat.memory import SqliteMemory
from langchain.agents import initialize_agent, AgentType
from nutritionist.tools.food_analyser_tool import FoodImageAnalyzerTool
from nutritionist.tools.user_registration_tool import UserRegistrationTool
from nutritionist.tools.user_info_tool import UserInfoTool
from nutritionist.tools.diet_plan_tool import DietPlanTool
from nutritionist.tools.weight_update_tool import WeightUpdateTool
from nutritionist.tools.meal_entry_tool import MealEntryTool
from nutritionist.tools.report_tool import ReportTool

load_dotenv()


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
    def __init__(self, session_id: str):
        self.session_id = session_id

        self.llm = ChatOpenAI(
            model = 'gpt-4o-mini',
            temperature = 0.1,
            # openai_api_key = os.getenv('OPEN_AI_KEY')
        )

        self.memory = SqliteMemory(session_id).history 

        self.tools = [
            FoodImageAnalyzerTool(),
            UserRegistrationTool(),
            UserInfoTool(),
            DietPlanTool(),
            WeightUpdateTool(),
            MealEntryTool(),
            ReportTool()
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

