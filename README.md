# IA Nutricionista

Bot experimental de acompanhamento alimentar pelo Telegram. Analisa fotos de refeições, apresenta estimativas nutricionais e mantém registros de alimentação, peso e planos alimentares. As sugestões têm finalidade educativa e não substituem o acompanhamento de um nutricionista.

## Instalação e testes locais

Use Python 3.13 e Poetry. Na raiz de uma cópia nova do projeto, execute:

```sh
poetry install --no-root
poetry run python nutritionist/app.py --smoke-test
poetry run python -m unittest discover -s tests -v
```

O teste rápido usa dados fictícios e bancos temporários. Ele simula a geração de texto e verifica o cadastro, o registro de uma refeição, a consulta por dia local e a persistência do relatório. A suíte automatizada cobre também o histórico do agente e o envio multimodal com respostas simuladas. Ambos podem ser executados sem credenciais, sem usar o OpenRouter e sem usar os arquivos locais do autor.

### Evidência de validação da entrega

A suíte foi executada em uma cópia limpa, com Python 3.13.18, ambiente virtual novo e dependências instaladas a partir do `poetry.lock`. A cópia usada na validação estava sem `.env`, bancos de dados, sessão do Telegram e credenciais do autor.

Com o ambiente virtual ativo, foi executado `python -m unittest discover -s tests -v`. **Resultado: 32 testes executados, OK, código de saída 0.** A execução emitiu avisos de depreciação do LangChain.

- [Saída integral da execução](validation/unittest-clean.log)
- [Ambiente, horário e hashes SHA-256 do código testado](validation/unittest-clean.json)

Os hashes identificam a versão testada, incluindo alterações locais ainda sem commit. A disponibilidade real do Telegram e do OpenRouter é verificada pelo roteiro de demonstração a seguir.

## Demonstração no Telegram

Na raiz do projeto, copie o arquivo de exemplo para criar sua configuração local:

```sh
cp .env.example .env
```

Preencha o `.env` com suas próprias credenciais. Variáveis já definidas no ambiente têm precedência sobre o arquivo local.

| Variável                                   | Configuração                                                                                                                  |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `OPENROUTER_API_KEY`                      | Chave criada no [painel de chaves do OpenRouter](https://openrouter.ai/keys).                                                    |
| `OPENROUTER_MODEL`                        | `openrouter/free` ou um identificador terminado em `:free`. O `.env.example` define `OPENROUTER_MODEL=openrouter/free`. |
| `TELEGRAM_API_ID` e `TELEGRAM_API_HASH` | Credenciais da sua aplicação em [my.telegram.org](https://my.telegram.org).                                                    |
| `TELEGRAM_TOKEN`                          | Token do bot criado com o [BotFather](https://t.me/BotFather).                                                                   |

Se `OPENROUTER_MODEL` estiver ausente ou definido como `OPENROUTER_MODEL=`, o bot usa `openrouter/free`. Valores compostos apenas por espaços e identificadores de modelos pagos são rejeitados.

Verifique a presença das credenciais e inicie o bot:

```sh
poetry run python nutritionist/test_env.py
poetry run python nutritionist/app.py
```

1. Abra uma conversa privada com seu bot no Telegram e envie `/start`.
2. Forneça dados fictícios para cadastrar um perfil e peça para registrar uma refeição.
3. Peça “Gere meu relatório de hoje” e confira se a refeição aparece no resumo.
4. Envie a imagem de um prato como foto do Telegram, em vez de anexá-la como documento. Confira se a resposta identifica os alimentos visíveis e apresenta os valores nutricionais como estimativas.
5. Encerre o processo com **Ctrl+C**.

O fluxo real depende de conexão com a rede, cota disponível e um modelo gratuito compatível com a solicitação. A análise de fotos requer suporte a imagens. O cliente não faz novas tentativas automáticas nem recorre a modelos pagos. Em caso de erro da API, o bot informa a limitação.

## Funcionalidades

- **Análise de refeições.** Identifica alimentos visíveis em fotos e estima calorias, carboidratos, proteínas e gorduras. Também pode estimar valores com base na descrição de uma refeição.
- **Perfil e contexto.** Cadastra, consulta e atualiza o perfil e retoma informações fornecidas em mensagens anteriores.
- **Diário alimentar.** Registra refeições a pedido do usuário. A análise de uma foto e o registro da refeição são operações distintas.
- **Relatório diário.** Seleciona as refeições e pesagens registradas na data solicitada e gera um resumo.
- **Acompanhamento de peso.** Registra pesagens e apresenta a medição mais recente na consulta ao perfil.
- **Planos alimentares e porções.** Sugere planos e ajustes nas porções com base no objetivo informado. Salva o plano quando solicitado e permite consultar o plano salvo mais recente.

## Arquitetura

| Componente             | Responsabilidade                                                                |
| ---------------------- | ------------------------------------------------------------------------------- |
| Python e Pyrogram      | Receber mensagens e fotos do Telegram e entregar as respostas ao usuário.      |
| LangChain e OpenRouter | Interpretar pedidos, acionar ferramentas, analisar fotos e redigir relatórios. |
| TinyDB                 | Armazenar perfis, refeições, pesagens, planos e relatórios em JSON.          |
| SQLite                 | Armazenar o histórico das conversas por sessão.                               |

As ferramentas que acessam registros são vinculadas ao identificador do remetente. O processamento de fotos usa a ferramenta de visão diretamente, e o resultado é disponibilizado no histórico para perguntas posteriores.

## Armazenamento e datas

Uma instalação nova cria seus próprios arquivos. O módulo `nutritionist/config.py` resolve os caminhos dos bancos a partir da localização do código. O TinyDB usa `nutritionist/db.json` e o histórico SQLite usa `nutritionist/memory.db`. O `.env`, os bancos locais e a sessão do Telegram são ignorados pelo Git.

As datas de novos registros são gravadas em ISO 8601, em UTC. “Hoje” e datas informadas sem fuso representam dias civis em `America/Sao_Paulo`. A filtragem por dia considera a data após converter os instantes armazenados para esse fuso. Registros legados sem fuso são preservados e ficam fora dos filtros por dia, pois o instante original não pode ser determinado com segurança.

Para auditar um banco legado sem alterar seus registros, substitua o caminho de exemplo pelo caminho do arquivo a verificar:

```sh
poetry run python scripts/audit_legacy_dates.py caminho/para/db.json
```

A auditoria destaca datas ausentes, inválidas, repetidas ou sem fuso. Em versões antigas, a data padrão podia ser calculada quando o módulo era carregado. Mesmo um valor ISO válido pode, portanto, não representar a data real de criação de um registro legado.
