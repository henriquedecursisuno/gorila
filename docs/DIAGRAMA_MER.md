# Diagrama MER - Modelo Entidade-Relacionamento
## Banco de Dados Gorila

### Diagrama Visual

```mermaid
erDiagram
    gorila_portfolios ||--o{ gorila_positions : "possui"
    gorila_portfolios ||--o{ gorila_portfolio_metrics : "possui"
    gorila_portfolios ||--o{ gorila_transactions : "possui"
    gorila_portfolios ||--o{ gorila_security_events : "possui"

    gorila_portfolios {
        UUID id PK "Identificador único do portfolio"
        TEXT name "Nome do portfolio"
        JSONB owner "Dados do proprietário"
        TEXT state "Estado (ACTIVE, CLOSED)"
        TEXT area "Área (consultoria, wealth)"
        TEXT id_registro_crm "ID do CRM (HubSpot/Salesforce)"
        TIMESTAMPTZ created_date "Data de criação"
        TIMESTAMPTZ updated_date "Data de atualização"
        TIMESTAMPTZ extracted_at "Data de extração"
    }

    gorila_positions {
        BIGSERIAL id PK "ID auto-incremento"
        UUID portfolio_id FK "Referência ao portfolio"
        DATE reference_date "Data de referência"
        JSONB broker "Dados da corretora {id, name}"
        JSONB security "Dados do ativo {id, isin, name, type}"
        NUMERIC quantity "Quantidade"
        TEXT state "Estado da posição"
        TEXT area "Área"
        NUMERIC average_price "Preço médio"
        NUMERIC dividend_yield "Dividend yield"
        NUMERIC invested_amount "Valor investido"
        NUMERIC irr "Taxa interna de retorno"
        NUMERIC market_value "Valor de mercado"
        NUMERIC pnl "Lucro/Prejuízo"
        NUMERIC price_close "Preço de fechamento"
        NUMERIC twr "Time-weighted return"
        TEXT currency "Moeda"
        TIMESTAMPTZ extracted_at "Data de extração"
    }

    gorila_portfolio_metrics {
        BIGSERIAL id PK "ID auto-incremento"
        UUID portfolio_id FK "Referência ao portfolio"
        DATE reference_date "Data de referência"
        NUMERIC nav "Net Asset Value"
        NUMERIC invested_amount "Valor investido"
        NUMERIC pnl "Profit & Loss"
        NUMERIC twr "Time-weighted return"
        TEXT currency "Moeda"
        TEXT area "Área"
        TIMESTAMPTZ extracted_at "Data de extração"
    }

    gorila_transactions {
        UUID id PK "ID da transação"
        UUID portfolio_id FK "Referência ao portfolio"
        TEXT type "Tipo (REGULAR, TRANSFER)"
        TEXT status "Status (COMPLETED, PENDING)"
        NUMERIC quantity "Quantidade"
        DATE transact_date "Data da transação"
        JSONB security "Dados do ativo"
        JSONB broker "Dados da corretora"
        NUMERIC price "Preço"
        TEXT side "Lado (BUY, SELL)"
        JSONB fees "Taxas"
        NUMERIC exchange_rate "Taxa de câmbio"
        JSONB source_broker "Corretora origem"
        JSONB target_broker "Corretora destino"
        TEXT area "Área"
        TIMESTAMPTZ created_date "Data de criação"
        TIMESTAMPTZ updated_date "Data de atualização"
        TIMESTAMPTZ extracted_at "Data de extração"
    }

    gorila_security_events {
        BIGSERIAL id PK "ID auto-incremento"
        UUID portfolio_id FK "Referência ao portfolio"
        DATE event_date "Data do evento"
        DATE payment_date "Data de pagamento"
        TEXT event_type "Tipo (CASH_JSCP, DIVIDEND, SPLIT)"
        NUMERIC source_quantity "Quantidade origem"
        TEXT currency "Moeda"
        JSONB security "Dados do ativo"
        JSONB broker "Dados da corretora"
        NUMERIC unit_value "Valor unitário"
        NUMERIC received_value "Valor recebido"
        JSONB received_security "Ativo recebido"
        NUMERIC received_quantity "Quantidade recebida"
        NUMERIC event_factor "Fator do evento"
        TEXT area "Área"
        TIMESTAMPTZ extracted_at "Data de extração"
    }
```

### Relacionamentos

#### 1. gorila_portfolios → gorila_positions
- **Tipo**: 1:N (Um para Muitos)
- **Chave**: `portfolio_id` em `gorila_positions` referencia `id` em `gorila_portfolios`
- **Descrição**: Um portfolio possui múltiplas posições de ativos

#### 2. gorila_portfolios → gorila_portfolio_metrics
- **Tipo**: 1:N (Um para Muitos)
- **Chave**: `portfolio_id` em `gorila_portfolio_metrics` referencia `id` em `gorila_portfolios`
- **Descrição**: Um portfolio possui múltiplas métricas diárias

#### 3. gorila_portfolios → gorila_transactions
- **Tipo**: 1:N (Um para Muitos)
- **Chave**: `portfolio_id` em `gorila_transactions` referencia `id` em `gorila_portfolios`
- **Descrição**: Um portfolio possui múltiplas transações

#### 4. gorila_portfolios → gorila_security_events
- **Tipo**: 1:N (Um para Muitos)
- **Chave**: `portfolio_id` em `gorila_security_events` referencia `id` em `gorila_portfolios`
- **Descrição**: Um portfolio possui múltiplos eventos corporativos

### Chaves e Constraints

#### Chaves Primárias (PK)

| Tabela | Chave Primária | Tipo |
|--------|---------------|------|
| gorila_portfolios | id | UUID |
| gorila_positions | id | BIGSERIAL |
| gorila_portfolio_metrics | id | BIGSERIAL |
| gorila_transactions | id | UUID |
| gorila_security_events | id | BIGSERIAL |

#### Chaves Estrangeiras (FK)

| Tabela | Coluna FK | Referencia | Tabela Referenciada |
|--------|-----------|------------|---------------------|
| gorila_positions | portfolio_id | id | gorila_portfolios |
| gorila_portfolio_metrics | portfolio_id | id | gorila_portfolios |
| gorila_transactions | portfolio_id | id | gorila_portfolios |
| gorila_security_events | portfolio_id | id | gorila_portfolios |

#### Constraints Únicos

**gorila_positions:**
- UNIQUE(portfolio_id, reference_date, broker->>'id', security->>'id', area)
- Garante que não há duplicação de posições

**gorila_portfolio_metrics:**
- UNIQUE(portfolio_id, reference_date, area)
- Garante uma métrica por portfolio por dia por área

### Índices

#### gorila_portfolios
- `idx_portfolios_area` em `area`
- `idx_portfolios_state` em `state`

#### gorila_positions
- `idx_positions_portfolio` em `portfolio_id`
- `idx_positions_date` em `reference_date`
- `idx_positions_area` em `area`
- `idx_positions_portfolio_date` em `(portfolio_id, reference_date)`
- `idx_positions_broker_id` em `(broker->>'id')`
- `idx_positions_security_id` em `(security->>'id')`

#### gorila_portfolio_metrics
- `idx_metrics_portfolio` em `portfolio_id`
- `idx_metrics_date` em `reference_date`
- `idx_metrics_area` em `area`
- `idx_metrics_portfolio_date` em `(portfolio_id, reference_date)`

#### gorila_transactions
- `idx_transactions_portfolio` em `portfolio_id`
- `idx_transactions_date` em `transact_date`
- `idx_transactions_area` em `area`
- `idx_transactions_type` em `type`
- `idx_transactions_status` em `status`

#### gorila_security_events
- `idx_events_portfolio` em `portfolio_id`
- `idx_events_event_date` em `event_date`
- `idx_events_payment_date` em `payment_date`
- `idx_events_type` em `event_type`
- `idx_events_area` em `area`

### Campos JSONB (Objetos Complexos)

#### broker (em positions, transactions, events)
```json
{
  "id": "02332886001178",
  "name": "XP INVESTIMENTOS CCTVM"
}
```

#### security (em positions, transactions, events)
```json
{
  "id": 122572,
  "isin": "BRAGROACNOR7",
  "name": "AGRO3",
  "type": "STOCK_LOCAL",
  "assetClass": "STOCKS",
  "description": "BRASILAGRO ON NM",
  "classifications": [
    {
      "id": "VARIABLE_INCOME",
      "name": "Renda Variável",
      "level": "CLASSIFICATION_L0"
    }
  ]
}
```

#### owner (em portfolios)
```json
{
  "id": "user-uuid",
  "name": "Nome do Cliente",
  "email": "cliente@email.com"
}
```

### Volumes Estimados

| Tabela | Registros Estimados |
|--------|---------------------|
| gorila_portfolios | ~100 |
| gorila_positions | ~2.870 |
| gorila_portfolio_metrics | ~364.551 |
| gorila_transactions | ~7.784 |
| gorila_security_events | ~8.084 |

### Queries Comuns

#### 1. Listar portfolios de uma área
```sql
SELECT * FROM gorila_portfolios 
WHERE area = 'consultoria';
```

#### 2. Buscar posições de um portfolio
```sql
SELECT 
  p.reference_date,
  p.security->>'name' as security_name,
  p.quantity,
  p.market_value,
  p.pnl
FROM gorila_positions p
WHERE p.portfolio_id = 'uuid-do-portfolio'
ORDER BY p.reference_date DESC;
```

#### 3. Evolução do NAV de um portfolio
```sql
SELECT 
  reference_date,
  nav,
  invested_amount,
  pnl
FROM gorila_portfolio_metrics
WHERE portfolio_id = 'uuid-do-portfolio'
ORDER BY reference_date;
```

#### 4. Transações de compra de um portfolio
```sql
SELECT 
  t.transact_date,
  t.security->>'name' as security_name,
  t.quantity,
  t.price,
  t.side
FROM gorila_transactions t
WHERE t.portfolio_id = 'uuid-do-portfolio'
  AND t.side = 'BUY'
  AND t.status = 'COMPLETED'
ORDER BY t.transact_date DESC;
```

#### 5. Eventos corporativos por tipo
```sql
SELECT 
  event_type,
  COUNT(*) as total,
  SUM(received_value) as total_value
FROM gorila_security_events
WHERE portfolio_id = 'uuid-do-portfolio'
GROUP BY event_type
ORDER BY total DESC;
```

### Considerações de Design

#### Por que FLAT (não normalizado)?
1. **Performance**: Menos JOINs = queries mais rápidas
2. **Simplicidade**: Estrutura fácil de entender
3. **Flexibilidade**: JSONB permite evolução sem schema changes
4. **SaaS-Ready**: Ideal para dashboards e relatórios

#### Por que JSONB para broker e security?
1. **Flexibilidade**: Estrutura pode evoluir sem ALTER TABLE
2. **Dados aninhados**: Mantém hierarquia (classifications)
3. **Performance**: PostgreSQL tem índices GIN para JSONB
4. **Simplicidade**: Evita múltiplas tabelas de dimensão

#### Estratégia de Área
- Campo `area` em todas as tabelas
- Separa dados de 'consultoria' e 'wealth'
- Permite queries filtradas por área
- Facilita migração futura para bancos separados

### Campo id_registro_crm

O campo `id_registro_crm` armazena o identificador do cliente no sistema de CRM (Customer Relationship Management):

- **Origem**: Extraído do campo `alias` retornado pela API do Gorila
- **Formato**: Apenas números (ex: "200624098")
- **CRM Atual**: HubSpot
- **CRM Futuro**: Salesforce (campo preparado para migração)
- **Nullable**: Sim (nem todos os portfolios têm ID do CRM)

**Exemplo de extração:**
- API retorna: `"alias": "200624098 - FMVS"`
- Armazenado: `"id_registro_crm": "200624098"`

**Queries úteis:**

```sql
-- Buscar portfolio por ID do CRM
SELECT * FROM gorila_consultoria_portfolios 
WHERE id_registro_crm = '200624098';

-- Estatísticas de cobertura do CRM
SELECT 
  COUNT(*) FILTER (WHERE id_registro_crm IS NOT NULL) as com_crm,
  COUNT(*) FILTER (WHERE id_registro_crm IS NULL) as sem_crm,
  ROUND(100.0 * COUNT(*) FILTER (WHERE id_registro_crm IS NOT NULL) / COUNT(*), 2) as percentual_cobertura
FROM gorila_consultoria_portfolios;

-- Listar todos os IDs do CRM únicos
SELECT DISTINCT id_registro_crm 
FROM gorila_consultoria_portfolios 
WHERE id_registro_crm IS NOT NULL
ORDER BY id_registro_crm;

-- Buscar portfolios de um cliente específico do CRM
SELECT 
  p.id,
  p.name,
  p.state,
  p.id_registro_crm,
  COUNT(pos.id) as total_positions
FROM gorila_consultoria_portfolios p
LEFT JOIN gorila_consultoria_positions pos ON p.id = pos.portfolio_id
WHERE p.id_registro_crm = '200624098'
GROUP BY p.id, p.name, p.state, p.id_registro_crm;
```
