-- ============================
-- ADICIONAR COLUNA ID_REGISTRO_CRM
-- ============================
-- Este script adiciona a coluna id_registro_crm nas tabelas de portfolios
-- para armazenar o ID do CRM (HubSpot/Salesforce) extraído do campo alias

-- Adicionar coluna id_registro_crm nas tabelas de portfolios
ALTER TABLE gorila_consultoria_portfolios 
ADD COLUMN IF NOT EXISTS id_registro_crm TEXT;

ALTER TABLE gorila_wealth_portfolios 
ADD COLUMN IF NOT EXISTS id_registro_crm TEXT;

-- Criar índices parciais para performance (apenas registros com CRM)
CREATE INDEX IF NOT EXISTS idx_consultoria_portfolios_crm 
ON gorila_consultoria_portfolios(id_registro_crm) 
WHERE id_registro_crm IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_wealth_portfolios_crm 
ON gorila_wealth_portfolios(id_registro_crm) 
WHERE id_registro_crm IS NOT NULL;

-- Comentários para documentação
COMMENT ON COLUMN gorila_consultoria_portfolios.id_registro_crm IS 'ID do registro no CRM (HubSpot/Salesforce) extraído do campo alias';
COMMENT ON COLUMN gorila_wealth_portfolios.id_registro_crm IS 'ID do registro no CRM (HubSpot/Salesforce) extraído do campo alias';
