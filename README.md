# IA Nutricionista

## Ambiente local de testes

Instale as dependências com `poetry install --no-root`.
Em um novo checkout, copie `.env.example` para `.env` e preencha
`OPENAI_API_KEY`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` e `TELEGRAM_TOKEN`.
O `.env` local existente foi preservado. Ele não deve ser versionado.
Variáveis exportadas no ambiente têm precedência sobre o `.env`.

Valide a presença das credenciais sem exibir valores:

```sh
poetry run python nutritionist/test_env.py
```

Inicie o bot a partir da raiz:

```sh
poetry run python nutritionist/app.py
```

Também é possível executar `python app.py` dentro de `nutritionist/`,
com o mesmo ambiente virtual ativado, ou usar o caminho absoluto de `app.py`.
O bot faz chamadas reais ao Telegram e à OpenAI usando as credenciais locais.

## Bancos de dados

`nutritionist/config.py` define caminhos absolutos a partir da localização do
código. O diretório de execução não altera os arquivos utilizados:

- `nutritionist/db.json`: banco TinyDB com dois usuários fictícios e exemplos
  de plano, refeição, histórico de peso e relatório. Os IDs `900000001` e
  `900000002` são fictícios; cadastros reais pelo Telegram usam outros IDs.
- `nutritionist/memory.db`: memória de conversas SQLite existente, preservada.
  A preparação dos dados fictícios não apaga o histórico de conversas.
- `.env` na raiz: credenciais locais carregadas pelo módulo de configuração.

Os dois `db.json` anteriores foram copiados para `backups/` em uma subpasta
com data e hora, mantendo os caminhos relativos originais. A cópia da raiz
estava vazia e foi removida da localização original para evitar ambiguidade.
Os backups são locais e ignorados pelo Git. Para restaurar o banco antigo,
pare o bot e copie `backups/<data-hora>/nutritionist/db.json` para
`nutritionist/db.json`.

O banco de teste é mutável: interações com o bot alteram seus registros.

## Datas dos registros

Refeições (`timestamp`), pesagens (`date`), planos (`created_at`) e relatórios
(`date`) geram a data no momento de cada criação, em UTC. Os repositórios gravam
strings ISO 8601 com sufixo `Z` (por exemplo, `2026-12-07T12:30:00.123456Z`),
com frações de segundo quando presentes. Datas explícitas existentes são
respeitadas; a correção não reescreve registros nem backups.

Os quatro modelos antigos calculavam o default ao importar o módulo. Por isso,
a data real de criação de um registro legado não pode ser confirmada apenas
pelo JSON, mesmo quando a data é válida e não se repete. Não substitua essas
datas pela data de hoje. Para auditar um banco antigo sem modificá-lo:

```sh
poetry run python scripts/audit_legacy_dates.py backups/<data-hora>/nutritionist/db.json
```

A auditoria sinaliza cada registro legado como data real desconhecida e destaca
valores ausentes, inválidos, repetidos ou sem fuso. Confirme datas reais somente
com evidência externa, como logs. O relatório do backup local está em
`backups/20261207-224923/date-audit.json`. O banco fictício continua ativo;
o banco antigo não foi restaurado.
