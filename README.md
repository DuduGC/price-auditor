# Auditor de Tarifas Bancárias

Pipeline ETL em Python para coleta, validação, armazenamento e auditoria de tarifas bancárias públicas do Banco Central do Brasil.

O projeto mantém o estado atual das tarifas, preserva versões anteriores e identifica alterações como novas tarifas, aumentos, reduções, alterações e remoções.

## Problema resolvido

Tarifas bancárias podem sofrer alterações ao longo do tempo. Uma simples consulta à fonte atual não permite identificar facilmente:

- tarifas adicionadas;
- tarifas removidas;
- aumentos;
- reduções;
- outras alterações cadastrais;
- registros inválidos;
- histórico das versões anteriores.

Este projeto implementa um pipeline ETL que coleta os dados públicos, aplica regras de qualidade, mantém o estado atual e registra as mudanças detectadas.

## Arquitetura

```text
Banco Central do Brasil
        |
        v
     Extract
        |
        v
     Validate
      /    \
     /      \
 válidos   rejeitados
    |          |
    v          v
 Transform  rejected_tariffs
    |
    v
 PostgreSQL
    |
    +--> current_tariffs
    +--> tariff_history
    +--> tariff_events
    +--> etl_runs
```

Fluxo principal:

```text
API
↓
Extract
↓
Validate
↓
Transform
↓
Load
↓
Audit
```

## Fluxo ETL

### Extract

Consulta a API pública do Banco Central utilizando `requests`.

A extração possui:

- timeout;
- retry automático;
- tratamento de erros HTTP;
- logging;
- suporte a snapshot completo.

### Validate

Os registros são validados antes da carga.

Entre as verificações:

- campos obrigatórios;
- código de serviço vazio;
- nome do serviço vazio;
- formato de data;
- valores negativos;
- valores não numéricos;
- registros duplicados.

Registros inválidos são enviados para a tabela `rejected_tariffs`.

### Transform

Os registros válidos são convertidos para um schema interno padronizado utilizando `pandas`.

Exemplos:

```text
CodigoServico -> service_code
Servico       -> service_name
DataVigencia  -> effective_date
ValorMaximo   -> max_value
```

### Load

A carga é incremental e idempotente.

O pipeline compara os dados recebidos com o estado armazenado e classifica cada registro como:

- novo;
- alterado;
- inalterado;
- removido.

As alterações relevantes também são armazenadas no histórico e na tabela de eventos.

### Atomicidade

A atualização do estado atual, histórico e eventos de negócio é executada dentro da mesma transação PostgreSQL.

```text
BEGIN
  current_tariffs
  tariff_history
  tariff_events
COMMIT
```

Caso qualquer etapa da carga falhe, ocorre `ROLLBACK`, evitando estados parcialmente atualizados.

## Tecnologias

- Python
- PostgreSQL
- SQLAlchemy
- psycopg
- pandas
- requests
- pytest
- python-dotenv

## Estrutura do projeto

```text
price-auditor/
├── src/
│   ├── audit.py
│   ├── database.py
│   ├── extract.py
│   ├── load.py
│   ├── logger.py
│   ├── pipeline.py
│   ├── transform.py
│   └── validate.py
│
├── tests/
│   ├── conftest.py
│   ├── test_database_integration.py
│   ├── test_load_helpers.py
│   ├── test_transform.py
│   └── test_validate.py
│
├── sql/
│   ├── schema.sql
│   └── migrations/
│       ├── 001_add_removed_count.sql
│       └── 002_create_tariff_events.sql
│
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── run_pipeline.py
└── README.md
```

## Banco de dados

O projeto utiliza cinco tabelas principais.

### `current_tariffs`

Mantém o estado atual das tarifas.

Chave de negócio:

```text
institution_cnpj
+
customer_type
+
service_code
```

### `tariff_history`

Preserva versões anteriores quando uma tarifa é alterada ou removida.

### `rejected_tariffs`

Armazena registros que não passaram nas regras de qualidade, juntamente com os erros encontrados.

### `etl_runs`

Registra informações de auditoria de cada execução do pipeline:

- início;
- fim;
- status;
- quantidade extraída;
- quantidade válida;
- rejeitados;
- inseridos;
- atualizados;
- inalterados;
- removidos.

### `tariff_events`

Registra eventos de negócio detectados pelo pipeline e os relaciona ao `run_id` correspondente.

## Eventos detectados

| Evento | Significado |
|---|---|
| `NOVA` | Serviço que não existia anteriormente |
| `AUMENTO` | Valor máximo aumentou |
| `REDUÇÃO` | Valor máximo diminuiu |
| `ALTERACAO` | Algum outro campo relevante mudou |
| `REMOVIDA` | Serviço deixou de existir no snapshot atual |

## Configuração

Crie um ambiente virtual:

```powershell
python -m venv .venv
```

Ative o ambiente:

```powershell
.venv\Scripts\Activate.ps1
```

Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

Crie um arquivo `.env` baseado em `.env.example`.

Exemplo:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=price_auditor
DB_USER=price_auditor_app
DB_PASSWORD=sua_senha_local
```

O arquivo `.env` não deve ser versionado.

## Criação do banco

Após criar o banco PostgreSQL, execute:

```text
sql/schema.sql
```

Esse script cria as tabelas e constraints necessárias para uma instalação nova.

A pasta:

```text
sql/migrations/
```

contém alterações utilizadas para evoluir bancos já existentes.

## Execução

Execute:

```powershell
python run_pipeline.py
```

Exemplo de saída:

```text
Run ID: 16
Extraídos: 10
Válidos: 10
Rejeitados: 0
Inseridos: 0
Atualizados: 0
Inalterados: 10
Removidos: 0
Eventos persistidos: 0
```

## Testes

O projeto possui testes unitários e testes de integração.

Executar todos:

```powershell
python -m pytest
```

Somente unitários:

```powershell
python -m pytest -m unit
```

Somente integração:

```powershell
python -m pytest -m integration
```

A suíte cobre, entre outros pontos:

- validação de dados;
- transformação;
- cálculo de variação percentual;
- classificação de eventos;
- constraints PostgreSQL;
- relacionamento entre eventos e execuções;
- rollback transacional;
- atomicidade da carga.

Estado atual da suíte:

```text
20 testes automatizados
```

## Qualidade e segurança

O projeto aplica práticas como:

- usuário PostgreSQL específico para a aplicação;
- princípio de menor privilégio;
- credenciais carregadas por variáveis de ambiente;
- `.env` ignorado pelo Git;
- queries parametrizadas;
- constraints no PostgreSQL;
- quarentena de registros rejeitados;
- logs estruturados;
- retry para falhas HTTP transitórias;
- auditoria de execuções ETL;
- histórico de alterações;
- atomicidade das operações de carga.

## Observações 
Esse é meu primeiro projeto mais robusto com foco em Dados, portanto só utilizei Python com as bibliotecas citadas acima e o Banco de Dados PostgreSQL.