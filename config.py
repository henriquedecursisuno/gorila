"""
Configurações do projeto Gorila.
"""

import os
from datetime import datetime
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# ============================
# API Gorila
# ============================
GORILA_BASE_URL = os.getenv('GORILA_BASE_URL', 'https://core.gorila.com.br')
GORILA_TOKEN_CONSULTORIA = os.getenv('GORILA_TOKEN_CONSULTORIA')
GORILA_TOKEN_WEALTH = os.getenv('GORILA_TOKEN_WEALTH')

# Rate limiting e retry
GORILA_RATE_LIMIT_SLEEP = float(os.getenv('GORILA_RATE_LIMIT_SLEEP', '0.2'))  # segundos entre requests
GORILA_REQUEST_TIMEOUT = int(os.getenv('GORILA_REQUEST_TIMEOUT', '120'))  # timeout em segundos
GORILA_MAX_RETRIES = int(os.getenv('GORILA_MAX_RETRIES', '3'))
GORILA_RETRY_BACKOFF = float(os.getenv('GORILA_RETRY_BACKOFF', '2.0'))  # multiplicador exponencial

# ============================
# Período de Processamento
# ============================
START_DATE = os.getenv('START_DATE', '2025-01-01')  # Data inicial fixa
END_DATE = datetime.now().strftime('%Y-%m-%d')  # Até hoje

# ============================
# Supabase
# ============================
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_ANON_KEY = os.getenv('SUPABASE_ANON_KEY')
SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY')

# ============================
# Processing
# ============================
BATCH_SIZE = int(os.getenv('BATCH_SIZE', '500'))  # registros por batch
MAX_WORKERS = int(os.getenv('MAX_WORKERS', '4'))
EXECUTION_INTERVAL_MINUTES = int(os.getenv('EXECUTION_INTERVAL_MINUTES', '30'))

# ============================
# AWS S3 (Opcional - legacy)
# ============================
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_BUCKET_NAME = os.getenv('AWS_BUCKET_NAME', 'suno-lakehouse')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
S3_PREFIX = os.getenv('S3_PREFIX', 'raw/gorila/')

# Tipos de arquivos a ignorar (benchmarks) - legacy
IGNORE_TYPES = [
    'benchmark_CDI_series',
    'benchmark_DOW_JONES_IA_BRL_series',
    'benchmark_DOW_JONES_IA_series',
    'benchmark_IBOVESPA_series',
    'benchmark_IFIX_series',
    'benchmark_IGPM_series',
    'benchmark_IPCA_series',
    'benchmark_NASDAQ_100_BRL_series',
    'benchmark_NASDAQ_100_series',
    'benchmark_NASDAQ_COMP_BRL_series',
    'benchmark_NASDAQ_COMP_series',
    'benchmark_SAVINGS_series',
    'benchmark_SELIC_series',
    'benchmark_SPX_BRL_series',
    'benchmark_SPX_series',
    'benchmark_USDBRL_series',
    'benchmarks'
]

# ============================
# Validação
# ============================
if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL não configurada no .env")

if not SUPABASE_ANON_KEY:
    raise ValueError("SUPABASE_ANON_KEY não configurada no .env")

if not GORILA_TOKEN_CONSULTORIA:
    raise ValueError("GORILA_TOKEN_CONSULTORIA não configurado no .env")

if not GORILA_TOKEN_WEALTH:
    raise ValueError("GORILA_TOKEN_WEALTH não configurado no .env")
