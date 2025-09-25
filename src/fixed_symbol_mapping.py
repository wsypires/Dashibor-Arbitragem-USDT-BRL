"""
Mapeamento correto dos símbolos baseado na investigação das APIs
"""

# Mapeamento de símbolos corretos por exchange
CORRECT_SYMBOL_MAPPING = {
    'binance': 'USDT/BRL',  # Funciona com data-api endpoint
    'okx': 'USDT/BRL',      # Confirmado funcionando
    'kucoin': 'USDT/BRL',   # Confirmado funcionando (id: USDT-BRL)
    'bitget': 'USDT/BRL',   # Confirmado funcionando
    'mexc': 'BRL/USDT',     # Símbolo invertido! BRL é base, USDT é quote
    'gateio': None,         # Não suporta USDT/BRL diretamente
    'coinex': None,         # Não suporta USDT/BRL diretamente
    'bingx': None           # Apenas IBRL/USDT (token diferente)
}

# Exchanges que realmente suportam USDT/BRL
SUPPORTED_EXCHANGES = {
    'binance': {
        'symbol': 'USDT/BRL',
        'endpoint': 'https://data-api.binance.vision',  # Endpoint alternativo
        'active': True,
        'orderbook_limit': 100
    },
    'okx': {
        'symbol': 'USDT/BRL',
        'endpoint': 'default',
        'active': True,
        'orderbook_limit': 100
    },
    'kucoin': {
        'symbol': 'USDT/BRL',
        'endpoint': 'default',
        'active': True,
        'orderbook_limit': 20  # KuCoin só aceita 20 ou 100
    },
    'bitget': {
        'symbol': 'USDT/BRL',
        'endpoint': 'default',
        'active': True,
        'orderbook_limit': 100
    },
    'mexc': {
        'symbol': 'BRL/USDT',  # Invertido!
        'endpoint': 'default',
        'active': True,
        'orderbook_limit': 100,
        'invert_price': True  # Precisa inverter o preço: 1/price
    }
}

# Exchanges com P2P disponível
P2P_EXCHANGES = {
    'binance': {
        'endpoint': 'https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search',
        'active': True
    },
    'kucoin': {
        'endpoint': 'https://www.kucoin.com/otc/api/otc/ad/list',
        'active': False  # Requer autenticação
    },
    'mexc': {
        'endpoint': None,  # P2P via site, não API pública
        'active': False
    }
}

# Configurações específicas por exchange
EXCHANGE_CONFIGS = {
    'binance': {
        'use_data_api': True,
        'base_url': 'https://data-api.binance.vision',
        'rate_limit_ms': 50,
        'weight_per_ticker': 2,
        'weight_per_orderbook': 50
    },
    'okx': {
        'use_data_api': False,
        'base_url': 'default',
        'rate_limit_ms': 100,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 20
    },
    'kucoin': {
        'use_data_api': False,
        'base_url': 'default',
        'rate_limit_ms': 60,
        'weight_per_ticker': 2,
        'weight_per_orderbook': 20,
        'orderbook_limit': 20  # Específico do KuCoin
    },
    'bitget': {
        'use_data_api': False,
        'base_url': 'default',
        'rate_limit_ms': 100,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 10
    },
    'mexc': {
        'use_data_api': False,
        'base_url': 'default',
        'rate_limit_ms': 50,
        'weight_per_ticker': 1,
        'weight_per_orderbook': 5,
        'invert_price': True  # BRL/USDT precisa ser invertido para USDT/BRL
    }
}

def get_working_exchanges():
    """Retorna lista de exchanges que funcionam"""
    return list(SUPPORTED_EXCHANGES.keys())

def get_symbol_for_exchange(exchange_name: str) -> str:
    """Retorna o símbolo correto para uma exchange"""
    config = SUPPORTED_EXCHANGES.get(exchange_name)
    return config['symbol'] if config else None

def should_invert_price(exchange_name: str) -> bool:
    """Verifica se deve inverter o preço (para BRL/USDT -> USDT/BRL)"""
    config = EXCHANGE_CONFIGS.get(exchange_name, {})
    return config.get('invert_price', False)

def get_orderbook_limit(exchange_name: str) -> int:
    """Retorna o limite correto para orderbook"""
    config = SUPPORTED_EXCHANGES.get(exchange_name, {})
    return config.get('orderbook_limit', 100)

