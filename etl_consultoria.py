"""
ETL Consultoria: Extrai dados da API do Gorila e insere no Supabase.

Características:
- Processamento incremental (2025-01-01 até hoje)
- Filtra apenas portfolios de consultoria (SEM "Account " no nome)
- UPSERT para evitar duplicação
- Logging detalhado
- Progress bar
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from tqdm import tqdm

from supabase import create_client
import config
from api_client import GorilaCoreClient

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConsultoriaETL:
    """ETL para área de consultoria."""
    
    def __init__(self):
        """Inicializa conexões."""
        logger.info("=" * 80)
        logger.info(" " * 20 + "ETL CONSULTORIA - GORILA API")
        logger.info("=" * 80)
        
        # Conectar ao Gorila API
        self.api_client = GorilaCoreClient(
            token=config.GORILA_TOKEN_CONSULTORIA,
            area='consultoria'
        )
        logger.info("[OK] Cliente API Gorila iniciado (Consultoria)")
        
        # Conectar ao Supabase
        self.supabase = create_client(
            config.SUPABASE_URL,
            config.SUPABASE_ANON_KEY
        )
        logger.info(f"[OK] Conectado ao Supabase: {config.SUPABASE_URL}")
        
        self.stats = {
            'portfolios': 0,
            'positions': 0,
            'metrics': 0,
            'transactions': 0,
            'events': 0,
            'errors': 0
        }
    
    def is_consultoria_portfolio(self, portfolio: Dict[str, Any]) -> bool:
        """
        Verifica se portfolio é da área consultoria.
        
        Regra: Portfolios SEM "Account " no início do nome são consultoria.
        """
        name = portfolio.get('name', '')
        return not name.startswith('Account ')
    
    def _extract_crm_id(self, alias: str | None) -> str | None:
        """
        Extrai o ID do CRM do campo alias.
        
        Exemplos:
            "200624098 - FMVS" -> "200624098"
            "Eduardo Mozzillo - Integração B3 Teste" -> None
            None -> None
        
        Args:
            alias: Campo alias do portfolio
            
        Returns:
            ID do CRM (apenas números) ou None
        """
        if not alias:
            return None
        
        import re
        # Regex: captura números no início seguidos de espaço e hífen
        match = re.match(r'^(\d+)\s*-', alias)
        if match:
            return match.group(1)
        
        return None
    
    def upsert_portfolios(self, portfolios: List[Dict[str, Any]]):
        """Insere/atualiza portfolios no Supabase."""
        if not portfolios:
            return
        
        logger.info(f"Processando {len(portfolios)} portfolios...")
        
        for portfolio in tqdm(portfolios, desc="Portfolios"):
            try:
                # Extrair ID do CRM do campo alias
                crm_id = self._extract_crm_id(portfolio.get('alias'))
                
                data = {
                    'id': portfolio.get('id'),
                    'name': portfolio.get('name'),
                    'owner': portfolio.get('owner'),
                    'state': portfolio.get('state'),
                    'id_registro_crm': crm_id,
                    'created_date': portfolio.get('createdDate'),
                    'updated_date': portfolio.get('updatedDate'),
                    'extracted_at': datetime.utcnow().isoformat()
                }
                
                self.supabase.table('gorila_consultoria_portfolios').upsert(data).execute()
                self.stats['portfolios'] += 1
                
            except Exception as e:
                logger.error(f"Erro ao inserir portfolio {portfolio.get('id')}: {e}")
                self.stats['errors'] += 1
        
        logger.info(f"[OK] {self.stats['portfolios']} portfolios processados")
    
    def upsert_transactions(self, portfolio_id: str, transactions: List[Dict[str, Any]]):
        """Insere/atualiza transactions."""
        if not transactions:
            return
        
        for tx in transactions:
            try:
                data = {
                    'id': tx.get('id'),
                    'portfolio_id': portfolio_id,
                    'type': tx.get('type'),
                    'status': tx.get('status'),
                    'quantity': tx.get('quantity'),
                    'transact_date': tx.get('transactDate'),
                    'security': tx.get('security'),
                    'broker': tx.get('broker'),
                    'price': tx.get('price'),
                    'side': tx.get('side'),
                    'fees': tx.get('fees'),
                    'exchange_rate': tx.get('exchangeRate'),
                    'source_broker': tx.get('sourceBroker'),
                    'target_broker': tx.get('targetBroker'),
                    'created_date': tx.get('createdDate'),
                    'updated_date': tx.get('updatedDate'),
                    'extracted_at': datetime.utcnow().isoformat()
                }
                
                self.supabase.table('gorila_consultoria_transactions').upsert(data).execute()
                self.stats['transactions'] += 1
                
            except Exception as e:
                logger.debug(f"Erro transaction: {e}")
                self.stats['errors'] += 1
    
    def process_positions_with_metrics(self, portfolio_id: str):
        """
        Processa positions e combina com métricas.
        """
        try:
            # Buscar positions
            positions = self.api_client.get_positions(portfolio_id)
            
            if not positions:
                return
            
            # Buscar métricas de positions
            metrics_map = {}
            
            try:
                pnl_data = self.api_client.get_positions_pnl(portfolio_id)
                for item in pnl_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'), 
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['pnl'] = item.get('pnl')
            except Exception as e:
                logger.debug(f"Erro ao buscar PnL: {e}")
            
            try:
                twr_data = self.api_client.get_positions_twr(portfolio_id)
                for item in twr_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['twr'] = item.get('twr')
            except Exception as e:
                logger.debug(f"Erro ao buscar TWR: {e}")
            
            try:
                dy_data = self.api_client.get_positions_dividend_yield(portfolio_id)
                for item in dy_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['dividend_yield'] = item.get('dividendYield')
            except Exception as e:
                logger.debug(f"Erro ao buscar Dividend Yield: {e}")
            
            try:
                irr_data = self.api_client.get_positions_irr(portfolio_id)
                for item in irr_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['irr'] = item.get('irr')
            except Exception as e:
                logger.debug(f"Erro ao buscar IRR: {e}")
            
            try:
                invested_data = self.api_client.get_positions_invested_amount(portfolio_id)
                for item in invested_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['invested_amount'] = item.get('investedAmount')
            except Exception as e:
                logger.debug(f"Erro ao buscar Invested Amount: {e}")
            
            try:
                mv_data = self.api_client.get_positions_market_values(portfolio_id)
                for item in mv_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['market_value'] = item.get('marketValue')
            except Exception as e:
                logger.debug(f"Erro ao buscar Market Value: {e}")
            
            try:
                ap_data = self.api_client.get_positions_average_prices(portfolio_id)
                for item in ap_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['average_price'] = item.get('averagePrice')
            except Exception as e:
                logger.debug(f"Erro ao buscar Average Price: {e}")
            
            try:
                sp_data = self.api_client.get_positions_security_prices(portfolio_id)
                for item in sp_data:
                    key = (item.get('portfolioId'), item.get('referenceDate'),
                           item.get('broker', {}).get('id'), item.get('security', {}).get('id'))
                    if key[0]:
                        metrics_map.setdefault(key, {})['price_close'] = item.get('securityPrice')
            except Exception as e:
                logger.debug(f"Erro ao buscar Security Price: {e}")
            
            # Combinar positions com métricas
            for pos in positions:
                key = (portfolio_id, pos.get('referenceDate'),
                       pos.get('broker', {}).get('id'), pos.get('security', {}).get('id'))
                
                metrics = metrics_map.get(key, {})
                
                data = {
                    'portfolio_id': portfolio_id,
                    'reference_date': pos.get('referenceDate'),
                    'broker': pos.get('broker'),
                    'security': pos.get('security'),
                    'quantity': pos.get('quantity'),
                    'state': pos.get('state'),
                    'currency': pos.get('currency'),
                    'average_price': metrics.get('average_price'),
                    'dividend_yield': metrics.get('dividend_yield'),
                    'invested_amount': metrics.get('invested_amount'),
                    'irr': metrics.get('irr'),
                    'market_value': metrics.get('market_value'),
                    'pnl': metrics.get('pnl'),
                    'price_close': metrics.get('price_close'),
                    'twr': metrics.get('twr'),
                    'extracted_at': datetime.utcnow().isoformat()
                }
                
                try:
                    self.supabase.table('gorila_consultoria_positions').upsert(data).execute()
                    self.stats['positions'] += 1
                except Exception as e:
                    logger.debug(f"Erro position: {e}")
                    self.stats['errors'] += 1
                    
        except Exception as e:
            logger.error(f"Erro ao processar positions do portfolio {portfolio_id}: {e}")
    
    def process_portfolio_metrics(self, portfolio_id: str):
        """Processa métricas agregadas do portfolio."""
        try:
            # NAV
            nav_data = self.api_client.get_nav(portfolio_id)
            # PnL
            pnl_data = self.api_client.get_pnl(portfolio_id)
            # TWR
            twr_data = self.api_client.get_twr(portfolio_id)
            # Invested Amount
            invested_data = self.api_client.get_invested_amount(portfolio_id)
            
            # Combinar por data
            metrics_by_date = {}
            
            for item in nav_data:
                date = item.get('referenceDate')
                if date:
                    metrics_by_date.setdefault(date, {})['nav'] = item.get('nav')
                    metrics_by_date[date]['currency'] = item.get('currency')
            
            for item in pnl_data:
                date = item.get('referenceDate')
                if date:
                    metrics_by_date.setdefault(date, {})['pnl'] = item.get('pnl')
            
            for item in twr_data:
                date = item.get('referenceDate')
                if date:
                    metrics_by_date.setdefault(date, {})['twr'] = item.get('twr')
            
            for item in invested_data:
                date = item.get('referenceDate')
                if date:
                    metrics_by_date.setdefault(date, {})['invested_amount'] = item.get('investedAmount')
            
            # Inserir métricas
            for date, metrics in metrics_by_date.items():
                data = {
                    'portfolio_id': portfolio_id,
                    'reference_date': date,
                    'nav': metrics.get('nav'),
                    'invested_amount': metrics.get('invested_amount'),
                    'pnl': metrics.get('pnl'),
                    'twr': metrics.get('twr'),
                    'currency': metrics.get('currency'),
                    'extracted_at': datetime.utcnow().isoformat()
                }
                
                try:
                    self.supabase.table('gorila_consultoria_portfolio_metrics').upsert(data).execute()
                    self.stats['metrics'] += 1
                except Exception as e:
                    logger.debug(f"Erro metric: {e}")
                    self.stats['errors'] += 1
                    
        except Exception as e:
            logger.error(f"Erro ao processar metrics do portfolio {portfolio_id}: {e}")
    
    def process_security_events(self, portfolio_id: str):
        """Processa security events."""
        try:
            events = self.api_client.get_security_events(portfolio_id)
            
            for event in events:
                data = {
                    'portfolio_id': portfolio_id,
                    'event_date': event.get('eventDate'),
                    'payment_date': event.get('paymentDate'),
                    'event_type': event.get('eventType'),
                    'source_quantity': event.get('sourceQuantity'),
                    'currency': event.get('currency'),
                    'security': event.get('security'),
                    'broker': event.get('broker'),
                    'unit_value': event.get('unitValue'),
                    'received_value': event.get('receivedValue'),
                    'received_security': event.get('receivedSecurity'),
                    'received_quantity': event.get('receivedQuantity'),
                    'event_factor': event.get('eventFactor'),
                    'extracted_at': datetime.utcnow().isoformat()
                }
                
                try:
                    self.supabase.table('gorila_consultoria_security_events').insert(data).execute()
                    self.stats['events'] += 1
                except Exception as e:
                    if 'duplicate' not in str(e).lower():
                        logger.debug(f"Erro event: {e}")
                    self.stats['errors'] += 1
                    
        except Exception as e:
            logger.error(f"Erro ao processar events do portfolio {portfolio_id}: {e}")
    
    def run(self, limit_portfolios: int = None):
        """
        Executa o ETL completo.
        
        Args:
            limit_portfolios: Limita número de portfolios (para teste)
        """
        logger.info("\n" + "=" * 80)
        logger.info("INICIANDO ETL CONSULTORIA")
        logger.info("=" * 80 + "\n")
        
        try:
            # 1. Buscar todos os portfolios
            logger.info("Buscando portfolios da API...")
            all_portfolios = self.api_client.get_portfolios()
            logger.info(f"Total de portfolios encontrados: {len(all_portfolios)}")
            
            # 2. Filtrar apenas consultoria
            consultoria_portfolios = [
                p for p in all_portfolios 
                if self.is_consultoria_portfolio(p)
            ]
            logger.info(f"Portfolios de consultoria: {len(consultoria_portfolios)}")
            
            # Limitar para teste
            if limit_portfolios:
                consultoria_portfolios = consultoria_portfolios[:limit_portfolios]
                logger.info(f"Limitando a {limit_portfolios} portfolios para teste")
            
            # 3. Inserir portfolios
            self.upsert_portfolios(consultoria_portfolios)
            
            # 4. Processar dados de cada portfolio
            logger.info(f"\nProcessando dados detalhados de {len(consultoria_portfolios)} portfolios...")
            
            for portfolio in tqdm(consultoria_portfolios, desc="Portfolios"):
                portfolio_id = portfolio.get('id')
                
                if not portfolio_id:
                    continue
                
                logger.info(f"\n--- Portfolio: {portfolio.get('name')} ({portfolio_id}) ---")
                
                # Transactions
                logger.info("  Processando transactions...")
                try:
                    transactions = self.api_client.get_transactions(portfolio_id)
                    self.upsert_transactions(portfolio_id, transactions)
                    logger.info(f"  [OK] {len(transactions)} transactions")
                except Exception as e:
                    logger.error(f"  [ERRO] Transactions: {e}")
                
                # Positions + Metrics
                logger.info("  Processando positions...")
                try:
                    self.process_positions_with_metrics(portfolio_id)
                    logger.info(f"  [OK] Positions processadas")
                except Exception as e:
                    logger.error(f"  [ERRO] Positions: {e}")
                
                # Portfolio Metrics
                logger.info("  Processando portfolio metrics...")
                try:
                    self.process_portfolio_metrics(portfolio_id)
                    logger.info(f"  [OK] Portfolio metrics processadas")
                except Exception as e:
                    logger.error(f"  [ERRO] Portfolio metrics: {e}")
                
                # Security Events
                logger.info("  Processando security events...")
                try:
                    self.process_security_events(portfolio_id)
                    logger.info(f"  [OK] Security events processados")
                except Exception as e:
                    logger.error(f"  [ERRO] Security events: {e}")
            
            # Resumo final
            logger.info("\n" + "=" * 80)
            logger.info("RESUMO DO ETL CONSULTORIA")
            logger.info("=" * 80)
            logger.info(f"Portfolios processados:     {self.stats['portfolios']}")
            logger.info(f"Transactions inseridas:     {self.stats['transactions']}")
            logger.info(f"Positions inseridas:        {self.stats['positions']}")
            logger.info(f"Metrics inseridas:          {self.stats['metrics']}")
            logger.info(f"Events inseridos:           {self.stats['events']}")
            logger.info(f"Erros:                      {self.stats['errors']}")
            logger.info("=" * 80 + "\n")
            
        except Exception as e:
            logger.error(f"\n[ERRO FATAL] {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.api_client.close()


def main():
    """Função principal."""
    etl = ConsultoriaETL()
    
    # Para teste: limit_portfolios=5
    # Para produção: limit_portfolios=None
    etl.run(limit_portfolios=None)


if __name__ == "__main__":
    main()
