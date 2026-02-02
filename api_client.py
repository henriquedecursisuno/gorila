"""
Cliente para consumir a API do Gorila Core.

Características:
- Autenticação via token (sem Bearer)
- Paginação automática (campo 'next')
- Rate limiting configurable
- Retry automático com backoff exponencial
- Timeout configurável
"""

import time
import logging
from typing import List, Dict, Any, Optional
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

import config

logger = logging.getLogger(__name__)


class GorilaCoreClient:
    """Cliente para interagir com a API do Gorila Core."""
    
    def __init__(self, token: str, area: str = 'consultoria'):
        """
        Inicializa o cliente da API.
        
        Args:
            token: Token de autenticação (32 chars hex)
            area: Área (consultoria ou wealth) - para logging
        """
        self.token = token
        self.area = area
        self.base_url = config.GORILA_BASE_URL
        self.session = self._create_session()
        
        logger.info(f"Cliente API inicializado para área: {area}")
        logger.info(f"Base URL: {self.base_url}")
    
    def _create_session(self) -> requests.Session:
        """Cria sessão HTTP com headers configurados."""
        session = requests.Session()
        session.headers.update({
            "Authorization": self.token,  # SEM "Bearer"
            "Accept": "application/json",
            "User-Agent": "gorila-supabase-etl/1.0"
        })
        return session
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=30),
        retry=retry_if_exception_type((requests.exceptions.RequestException, requests.exceptions.Timeout)),
        reraise=True
    )
    def _request(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Faz uma requisição HTTP com retry automático.
        
        Args:
            method: Método HTTP (GET, POST, etc)
            url: URL completa
            **kwargs: Argumentos adicionais para requests
            
        Returns:
            Response object
        """
        timeout = kwargs.pop('timeout', config.GORILA_REQUEST_TIMEOUT)
        
        try:
            response = self.session.request(method, url, timeout=timeout, **kwargs)
            
            # Rate limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                logger.warning(f"Rate limit atingido! Aguardando {retry_after}s...")
                time.sleep(retry_after)
                raise requests.exceptions.RequestException("Rate limit - retry")
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code in [500, 502, 503, 504]:
                logger.warning(f"Erro do servidor ({e.response.status_code}), tentando novamente...")
                raise
            raise
    
    def fetch_all_records(
        self, 
        endpoint: str, 
        params: Optional[Dict[str, Any]] = None,
        max_pages: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Busca todos os registros de um endpoint com paginação automática.
        
        Args:
            endpoint: Endpoint relativo (ex: '/portfolios')
            params: Parâmetros da query string
            max_pages: Número máximo de páginas (None = ilimitado)
            
        Returns:
            Lista com todos os registros de todas as páginas
        """
        all_records: List[Dict[str, Any]] = []
        url = f"{self.base_url}{endpoint}"
        page_count = 0
        
        while url:
            # Rate limiting entre requests
            if page_count > 0:
                time.sleep(config.GORILA_RATE_LIMIT_SLEEP)
            
            logger.debug(f"Fetching page {page_count + 1}: {url}")
            
            response = self._request('GET', url, params=params if page_count == 0 else None)
            data = response.json()
            
            # Formato com paginação: {"records": [...], "next": "url"}
            if isinstance(data, dict) and "records" in data:
                records = data.get("records") or []
                all_records.extend([r for r in records if isinstance(r, dict)])
                
                url = data.get("next")
                if url and url == response.url:  # Evitar loop infinito
                    logger.warning("URL next é igual à URL atual, parando...")
                    break
                    
            # Formato lista direta: [...]
            elif isinstance(data, list):
                all_records.extend([r for r in data if isinstance(r, dict)])
                url = None  # Sem paginação
            
            else:
                logger.warning(f"Formato de resposta desconhecido: {type(data)}")
                break
            
            page_count += 1
            
            if max_pages and page_count >= max_pages:
                logger.info(f"Limite de {max_pages} páginas atingido")
                break
        
        logger.info(f"Total de registros coletados: {len(all_records)} ({page_count} páginas)")
        return all_records
    
    # ============================
    # Métodos de Alto Nível
    # ============================
    
    def get_portfolios(self) -> List[Dict[str, Any]]:
        """Busca todos os portfolios."""
        logger.info("Buscando portfolios...")
        return self.fetch_all_records('/portfolios')
    
    def get_transactions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca todas as transações de um portfolio."""
        logger.debug(f"Buscando transactions do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/transactions')
    
    def get_positions(self, portfolio_id: str, position_state: str = 'ALL') -> List[Dict[str, Any]]:
        """Busca todas as posições de um portfolio."""
        logger.debug(f"Buscando positions do portfolio {portfolio_id}")
        return self.fetch_all_records(
            f'/portfolios/{portfolio_id}/positions',
            params={'positionState': position_state}
        )
    
    def get_nav(self, portfolio_id: str, frequency: str = 'DAILY') -> List[Dict[str, Any]]:
        """Busca NAV (Net Asset Value) de um portfolio."""
        logger.debug(f"Buscando NAV do portfolio {portfolio_id}")
        return self.fetch_all_records(
            f'/portfolios/{portfolio_id}/nav',
            params={'frequency': frequency}
        )
    
    def get_pnl(
        self, 
        portfolio_id: str, 
        frequency: str = 'DAILY', 
        series_type: str = 'PER_PERIOD'
    ) -> List[Dict[str, Any]]:
        """Busca PnL (Profit & Loss) de um portfolio."""
        logger.debug(f"Buscando PnL do portfolio {portfolio_id}")
        return self.fetch_all_records(
            f'/portfolios/{portfolio_id}/pnl',
            params={'frequency': frequency, 'seriesType': series_type}
        )
    
    def get_twr(
        self, 
        portfolio_id: str, 
        frequency: str = 'DAILY', 
        series_type: str = 'PER_PERIOD'
    ) -> List[Dict[str, Any]]:
        """Busca TWR (Time Weighted Return) de um portfolio."""
        logger.debug(f"Buscando TWR do portfolio {portfolio_id}")
        return self.fetch_all_records(
            f'/portfolios/{portfolio_id}/twr',
            params={'frequency': frequency, 'seriesType': series_type}
        )
    
    def get_invested_amount(self, portfolio_id: str, frequency: str = 'DAILY') -> List[Dict[str, Any]]:
        """Busca Invested Amount de um portfolio."""
        logger.debug(f"Buscando Invested Amount do portfolio {portfolio_id}")
        return self.fetch_all_records(
            f'/portfolios/{portfolio_id}/invested-amount',
            params={'frequency': frequency}
        )
    
    def get_security_events(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Security Events de um portfolio."""
        logger.debug(f"Buscando Security Events do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/security-events')
    
    def get_positions_pnl(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca PnL das posições de um portfolio."""
        logger.debug(f"Buscando Positions PnL do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/pnl')
    
    def get_positions_twr(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca TWR das posições de um portfolio."""
        logger.debug(f"Buscando Positions TWR do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/twr')
    
    def get_positions_dividend_yield(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Dividend Yield das posições de um portfolio."""
        logger.debug(f"Buscando Dividend Yield do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/dividend-yield')
    
    def get_positions_irr(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca IRR das posições de um portfolio."""
        logger.debug(f"Buscando IRR do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/irr')
    
    def get_positions_invested_amount(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Invested Amount das posições de um portfolio."""
        logger.debug(f"Buscando Positions Invested Amount do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/invested-amount')
    
    def get_positions_market_values(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Market Values das posições de um portfolio."""
        logger.debug(f"Buscando Market Values do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/market-values')
    
    def get_positions_average_prices(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Average Prices das posições de um portfolio."""
        logger.debug(f"Buscando Average Prices do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/average-prices')
    
    def get_positions_security_prices(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """Busca Security Prices das posições de um portfolio."""
        logger.debug(f"Buscando Security Prices do portfolio {portfolio_id}")
        return self.fetch_all_records(f'/portfolios/{portfolio_id}/positions/security-prices')
    
    def close(self):
        """Fecha a sessão HTTP."""
        self.session.close()
        logger.info("Cliente API fechado")
