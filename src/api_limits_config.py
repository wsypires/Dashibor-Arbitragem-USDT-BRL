"""
Configurações de limitações das APIs das exchanges
Baseado na pesquisa das documentações oficiais
"""

# Limitações por exchange (requests por minuto)
EXCHANGE_LIMITS = {
    'binance': {
        'requests_per_minute': 1200,  # Weight limit: 6000/min, mas cada request tem peso
        'requests_per_second': 20,
        'weight_per_ticker': 2,
        'weight_per_orderbook': 50,
        'weight_per_trades': 10,
        'max_weight_per_minute': 6000,
        'cooldown_on_limit': 60,  # segundos
        'supports_usdt_brl': True,
        'p2p_api_available': True,  # API pública não oficial
        'p2p_endpoint': 'https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search'
    },
    'okx': {
        'requests_per_minute': 600,  # Mais conservador
        'requests_per_second': 10,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 20,
        'weight_per_trades': 5,
        'max_weight_per_minute': 3000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,  # Requer autenticação
        'p2p_endpoint': None
    },
    'kucoin': {
        'requests_per_minute': 1000,  # Rate limit 2.0: resource pool de 1000
        'requests_per_second': 16,
        'weight_per_ticker': 2,
        'weight_per_orderbook': 20,
        'weight_per_trades': 10,
        'max_weight_per_minute': 1000,
        'cooldown_on_limit': 30,  # Reset a cada 30s
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    },
    'bitget': {
        'requests_per_minute': 600,
        'requests_per_second': 10,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 10,
        'weight_per_trades': 5,
        'max_weight_per_minute': 2000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    },
    'mexc': {
        'requests_per_minute': 1200,
        'requests_per_second': 20,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 5,
        'weight_per_trades': 1,
        'max_weight_per_minute': 6000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    },
    'gateio': {
        'requests_per_minute': 900,
        'requests_per_second': 15,
        'weight_per_ticker': 2,
        'weight_per_orderbook': 10,
        'weight_per_trades': 5,
        'max_weight_per_minute': 3000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    },
    'coinex': {
        'requests_per_minute': 600,
        'requests_per_second': 10,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 10,
        'weight_per_trades': 5,
        'max_weight_per_minute': 2000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    },
    'bingx': {
        'requests_per_minute': 600,
        'requests_per_second': 10,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 10,
        'weight_per_trades': 5,
        'max_weight_per_minute': 2000,
        'cooldown_on_limit': 60,
        'supports_usdt_brl': True,
        'p2p_api_available': False,
        'p2p_endpoint': None
    }
}

# Configurações gerais
GENERAL_CONFIG = {
    'update_interval_seconds': 2,  # Atualiza a cada 2 segundos (mais seguro)
    'max_retries': 3,
    'retry_delay': 5,  # segundos
    'timeout': 10,  # segundos
    'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'min_liquidity_usd': 1000,  # Liquidez mínima em USD
    'max_price_deviation': 0.1,  # 10% de desvio máximo do preço médio
}

# Prioridade das exchanges (1 = mais confiável)
EXCHANGE_PRIORITY = {
    'binance': 1,
    'okx': 2,
    'kucoin': 3,
    'bitget': 4,
    'mexc': 5,
    'gateio': 6,
    'coinex': 7,
    'bingx': 8
}

# Endpoints alternativos para quando a API principal falha
FALLBACK_ENDPOINTS = {
    'binance': [
        'https://api.binance.com',
        'https://api1.binance.com',
        'https://api2.binance.com',
        'https://api3.binance.com'
    ],
    'price_aggregators': [
        'https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=brl',
        'https://api.coinbase.com/v2/exchange-rates?currency=USDT'
    ]
}

# Configurações específicas para P2P
P2P_CONFIG = {
    'binance': {
        'buy_payload': {
            "asset": "USDT",
            "fiat": "BRL",
            "merchantCheck": False,
            "page": 1,
            "payTypes": [],
            "publisherType": None,
            "rows": 10,
            "tradeType": "BUY"
        },
        'sell_payload': {
            "asset": "USDT",
            "fiat": "BRL",
            "merchantCheck": False,
            "page": 1,
            "payTypes": [],
            "publisherType": None,
            "rows": 10,
            "tradeType": "SELL"
        },
        'headers': {
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Origin': 'https://p2p.binance.com',
            'Referer': 'https://p2p.binance.com/'
        },
        'rate_limit_per_minute': 60,  # Mais conservador para P2P
        'min_amount': 100,  # Mínimo de 100 BRL
        'max_amount': 50000  # Máximo de 50k BRL
    }
}

# Mapeamento de símbolos por exchange
SYMBOL_MAPPING = {
    'binance': 'USDT/BRL',
    'okx': 'USDT/BRL', 
    'kucoin': 'USDT/BRL',
    'bitget': 'USDT/BRL',
    'mexc': 'USDT/BRL',
    'gateio': 'USDT/BRL',
    'coinex': 'USDT/BRL',
    'bingx': 'USDT/BRL'
}

# Configurações de erro e recuperação
ERROR_CONFIG = {
    'max_consecutive_errors': 5,
    'error_cooldown': 300,  # 5 minutos
    'circuit_breaker_threshold': 10,  # Falhas consecutivas para ativar circuit breaker
    'circuit_breaker_timeout': 600,  # 10 minutos
    'health_check_interval': 60,  # 1 minuto
}

def get_exchange_config(exchange_name: str) -> dict:
    """Retorna a configuração de uma exchange específica"""
    return EXCHANGE_LIMITS.get(exchange_name.lower(), {})

def get_safe_request_interval(exchange_name: str) -> float:
    """Retorna o intervalo seguro entre requests para uma exchange"""
    config = get_exchange_config(exchange_name)
    if not config:
        return 2.0  # Default: 2 segundos
    
    # Calcula intervalo baseado no limite por segundo + margem de segurança
    requests_per_second = config.get('requests_per_second', 5)
    return max(1.0, (60.0 / requests_per_second) * 1.5)  # 50% de margem

def is_exchange_supported(exchange_name: str) -> bool:
    """Verifica se a exchange suporta USDT/BRL"""
    config = get_exchange_config(exchange_name)
    return config.get('supports_usdt_brl', False)

def get_priority_exchanges() -> list:
    """Retorna lista de exchanges ordenada por prioridade"""
    return sorted(EXCHANGE_PRIORITY.keys(), key=lambda x: EXCHANGE_PRIORITY[x])

