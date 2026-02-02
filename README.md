# Projeto Gorila - ETL API para Supabase

## Status: OPERACIONAL - Nova Arquitetura API

Migração concluída de S3 para consumo direto da API do Gorila.

---

## Início Rápido

### 1. Instalar Dependências

```bash
# Ativar venv
.\venv\Scripts\activate

# Instalar dependências
pip install -r requirements.txt
```

### 2. Executar ETL (Teste com 5 portfolios)

```bash
# ETL Consultoria (teste)
python etl_consultoria.py

# ETL Wealth (teste)
python etl_wealth.py
```

Para produção completa, edite os arquivos e mude `limit_portfolios=None`.

---

## Nova Arquitetura

### Fonte de Dados: API Gorila

- **Base URL**: `https://core.gorila.com.br`
- **Autenticação**: Token no header (sem "Bearer")
- **Paginação**: Automática via campo `next`
- **Rate Limiting**: 0.2s entre requests
- **Período**: 2025-01-01 até hoje

### Tabelas no Supabase

**10 tabelas separadas por área:**

**Consultoria (5 tabelas):**
- `gorila_consultoria_portfolios`
- `gorila_consultoria_positions`
- `gorila_consultoria_portfolio_metrics`
- `gorila_consultoria_transactions`
- `gorila_consultoria_security_events`

**Wealth (5 tabelas):**
- `gorila_wealth_portfolios`
- `gorila_wealth_positions`
- `gorila_wealth_portfolio_metrics`
- `gorila_wealth_transactions`
- `gorila_wealth_security_events`

**Diferenciação**: Portfolios com "Account " no nome = Wealth, demais = Consultoria

---

## Arquivos Principais

| Arquivo | Descrição |
|---------|-----------|
| `api_client.py` | Cliente da API Gorila (paginação, retry, rate limiting) |
| `etl_consultoria.py` | ETL área consultoria |
| `etl_wealth.py` | ETL área wealth |
| `config.py` | Configurações (tokens, URLs, rate limiting) |
| `.env` | Credenciais (tokens API, Supabase) |
| `create_tables_areas.sql` | DDL das 10 tabelas |

---

## Configuração (.env)

```bash
# API Gorila
GORILA_BASE_URL=https://core.gorila.com.br
GORILA_TOKEN_CONSULTORIA=seu_token_32_chars
GORILA_TOKEN_WEALTH=seu_token_32_chars

# Rate Limiting
GORILA_RATE_LIMIT_SLEEP=0.2
GORILA_REQUEST_TIMEOUT=120

# Supabase
SUPABASE_URL=sua_url
SUPABASE_ANON_KEY=sua_key

# Processamento
BATCH_SIZE=500
```

---

## Execução

### Teste (5 portfolios por área)

Edite os arquivos ETL e mantenha:
```python
etl.run(limit_portfolios=5)
```

### Produção (todos os portfolios)

Edite os arquivos ETL e mude para:
```python
etl.run(limit_portfolios=None)
```

### Execução Periódica (30 minutos)

Opções:
- **Cron (Linux/Mac)**:
  ```bash
  */30 * * * * cd /path/gorila && ./venv/bin/python etl_consultoria.py
  */30 * * * * cd /path/gorila && ./venv/bin/python etl_wealth.py
  ```

- **Task Scheduler (Windows)**:
  - Criar duas tarefas separadas
  - Intervalo: 30 minutos
  - Ação: executar scripts Python

- **Airflow DAG**: Adaptar DAG existente

---

## Queries de Exemplo

### Listar portfolios de consultoria

```sql
SELECT * FROM gorila_consultoria_portfolios 
WHERE state = 'ACTIVE'
ORDER BY name;
```

### Posições mais recentes (consultoria)

```sql
SELECT 
  p.portfolio_id,
  po.name as portfolio_name,
  p.security->>'name' as security_name,
  p.quantity,
  p.market_value,
  p.pnl
FROM gorila_consultoria_positions p
JOIN gorila_consultoria_portfolios po ON p.portfolio_id = po.id
WHERE p.reference_date = (SELECT MAX(reference_date) FROM gorila_consultoria_positions)
ORDER BY p.market_value DESC;
```

### Evolução do NAV (wealth)

```sql
SELECT 
  reference_date,
  nav,
  invested_amount,
  pnl
FROM gorila_wealth_portfolio_metrics
WHERE portfolio_id = 'uuid-do-portfolio'
ORDER BY reference_date DESC
LIMIT 30;
```

---

## Estrutura de Pastas

```
gorila/
├── api_client.py              # Cliente API Gorila
├── etl_consultoria.py         # ETL Consultoria
├── etl_wealth.py              # ETL Wealth
├── config.py                  # Configurações
├── .env                       # Credenciais
├── requirements.txt           # Dependências Python
├── create_tables_areas.sql    # DDL tabelas
│
├── docs/                      # Documentação
│   ├── DIAGRAMA_MER.md       # Modelo Entidade-Relacionamento
│   ├── STATUS_FINAL.md       # Status do projeto
│   └── ...
│
├── old/                       # Scripts antigos
│   └── s3_scripts/           # Scripts S3 (legacy)
│       ├── etl_sample.py
│       └── ...
│
└── venv/                      # Ambiente virtual Python
```

---

## Documentação Completa

- **[DIAGRAMA_MER.md](docs/DIAGRAMA_MER.md)** - Modelo completo das tabelas antigas
- **[STATUS_FINAL.md](docs/STATUS_FINAL.md)** - Status do projeto S3 (legacy)
- **[create_tables_areas.sql](create_tables_areas.sql)** - DDL das novas tabelas por área

---

## Suporte

- **Supabase Dashboard**: https://jdsyawmaeldxlshhrggb.supabase.co
- **API Gorila Docs**: https://gorila.com.br/core/api/

---

## Próximos Passos

1. Testar ETL com subset pequeno (5 portfolios)
2. Validar dados no Supabase
3. Executar carga histórica completa
4. Configurar execução automática (30 minutos)
5. Monitorar logs e ajustar performance

---

**Versão**: 2.0 (API)  
**Data**: 30/01/2026  
**Status**: OPERACIONAL - Arquitetura API
