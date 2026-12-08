from langchain.tools import BaseTool
from PIL import Image
import base64
from io import BytesIO
from langchain_core.messages import HumanMessage
from llm import create_llm, APIError, LIMIT_MESSAGE

class FoodImageAnalyzerTool(BaseTool):
    name: str = "food_image_analyzer"
    description: str = '''
        Utilize esta ferramenta para analisar imagens de pratos de comida que o usuário enviar. Descreva os alimentos presentes e crie uma tabela nutricional da refeição.    
        O agente deve usar esta ferramenta sempre que um caminho de imagem for fornecido, mas somente quando o input for um caminho de imagem.
    '''

    def _run(self, image_path: str) -> str:
        buffered = BytesIO()
        with Image.open(image_path) as image:
            image.convert("RGB").save(buffered, format="JPEG")
        img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

        instructions = '''
        Você deve analisar a imagem enviada e verificar se ela contém um prato de comida.
        Caso seja um prato de comida, descreva os itens visíveis no prato e crie uma descrição nutricional detalhada e estimada
        incluindo calorias, carboidratos, proteínas e gorduras. Forneça uma descrição nutricional completa da refeição.
        '''

        llm = create_llm()
        message = [
            HumanMessage(
                content=[
                    {'type': 'text', 'text': instructions},
                    {'type': 'image_url', 'image_url': {'url': f"data:image/jpeg;base64,{img_b64}"}}
                ]
            )
        ]

        response = llm.invoke(message)
        content = response.content
        if isinstance(content, list):
            # Join string elements, convert dicts to string
            content = "\n".join(str(item) for item in content)
        return content


    async def _arun(self, image_path: str) -> str:
        raise NotImplementedError("Execução assíncrona não suportada.")