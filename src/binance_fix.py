"""
Correção específica para o endpoint da Binance
"""

import ccxt
import requests
from typing import Optional, Dict

def create_binance_fixed():
    """Cria instância da Binance com endpoint correto"""
    try:
        # Tenta endpoint principal primeiro
        exchange = ccxt.binance({
            'sandbox': False,
            'rateLimit': 50,
            'enableRateLimit': True,
            'timeout': 10000,
            'headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        })
        
        # Testa se funciona
        markets = exchange.load_markets()
        if 'USDT/BRL' in markets:
            return exchange
            
    except Exception as e:
        print(f"Endpoint principal da Binance falhou: {e}")
    
    # Tenta com endpoint alternativo
    try:
        exchange = ccxt.binance({
            'sandbox': False,
            'rateLimit': 50,
            'enableRateLimit': True,
            'timeout': 10000,
            'urls': {
                'api': {
                    'public': 'https://api.binance.com/api'
                }
            },
            'headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        })
        
        markets = exchange.load_markets()
        if 'USDT/BRL' in markets:
            return exchange
            
    except Exception as e:
        print(f"Endpoint alternativo da Binance falhou: {e}")
    
    return None

def fetch_binance_price_direct() -> Optional[Dict]:
    """Busca preço da Binance diretamente via API REST"""
    try:
        # Tenta endpoint direto
        response = requests.get(
            'https://api.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
            timeout=10,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Busca orderbook
            orderbook_response = requests.get(
                'https://api.binance.com/api/v3/depth?symbol=USDTBRL&limit=5',
                timeout=10,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            orderbook_data = {}
            if orderbook_response.status_code == 200:
                orderbook_data = orderbook_response.json()
            
            # Calcula liquidez
            liquidity = 0
            if 'bids' in orderbook_data and 'asks' in orderbook_data:
                bid_liquidity = sum([float(bid[1]) * float(bid[0]) for bid in orderbook_data['bids'][:5]])
                ask_liquidity = sum([float(ask[1]) * float(ask[0]) for ask in orderbook_data['asks'][:5]])
                liquidity = (bid_liquidity + ask_liquidity) / 2
            
            return {
                'exchange': 'Binance',
                'price': float(data['lastPrice']),
                'price_with_buy_fee': float(data['lastPrice']) * 1.001,
                'price_with_sell_fee': float(data['lastPrice']) * 0.999,
                'volume_24h': float(data['quoteVolume']),
                'liquidity': liquidity,
                'timestamp': int(data['closeTime']),
                'change_24h': float(data['priceChangePercent']),
                'bid': float(data['bidPrice']) if 'bidPrice' in data else None,
                'ask': float(data['askPrice']) if 'askPrice' in data else None,
                'high_24h': float(data['highPrice']),
                'low_24h': float(data['lowPrice']),
                'response_time': 1.0,
                'symbol': 'USDT/BRL'
            }
            
    except Exception as e:
        print(f"Erro ao buscar preço direto da Binance: {e}")
        return None

if __name__ == "__main__":
    print("Testando correção da Binance...")
    
    # Testa instância corrigida
    exchange = create_binance_fixed()
    if exchange:
        print("✅ Instância da Binance criada com sucesso")
        try:
            ticker = exchange.fetch_ticker('USDT/BRL')
            print(f"✅ Preço USDT/BRL: {ticker['last']}")
        except Exception as e:
            print(f"❌ Erro ao buscar ticker: {e}")
    else:
        print("❌ Não foi possível criar instância da Binance")
    
    # Testa API direta
    price_data = fetch_binance_price_direct()
    if price_data:
        print(f"✅ API direta funcionou: {price_data['price']}")
    else:
        print("❌ API direta falhou")

