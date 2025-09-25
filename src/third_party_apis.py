"""
Módulo para acessar APIs de terceiros que agregam dados de múltiplas exchanges
Inclui Bybit, Binance Spot e NovaDAX através de agregadores
"""

import requests
import time
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ThirdPartyDataCollector:
    """Coletor de dados usando APIs de terceiros para contornar bloqueios geográficos"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_coinmarketcap_data(self) -> Optional[Dict]:
        """
        Busca dados do CoinMarketCap que inclui preços de múltiplas exchanges
        incluindo Bybit e Binance
        """
        try:
            # API pública do CoinMarketCap (limitada mas funcional)
            response = self.session.get(
                'https://api.coinmarketcap.com/data-api/v3/cryptocurrency/market-pairs/latest',
                params={
                    'slug': 'tether',
                    'start': '1',
                    'limit': '100',
                    'category': 'spot',
                    'centerType': 'all',
                    'sort': 'cmc_rank_advanced'
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'data' in data and 'marketPairs' in data['data']:
                    exchanges_data = []
                    
                    for pair in data['data']['marketPairs']:
                        if 'BRL' in pair.get('marketPair', ''):
                            exchange_name = pair.get('exchangeName', '')
                            
                            # Filtra exchanges que nos interessam
                            if exchange_name.lower() in ['binance', 'bybit', 'novadax']:
                                price = float(pair.get('price', 0))
                                volume_24h = float(pair.get('volumeUsd', 0))
                                
                                if price > 0:
                                    # CORREÇÃO: Verifica se o preço está suspeito (próximo de 1 USD)
                                    if price < 2.0 and exchange_name.lower() == 'binance':
                                        logger.warning(f"Preço da {exchange_name} suspeito no CoinMarketCap: {price} - convertendo para BRL")
                                        try:
                                            usd_brl_response = self.session.get(
                                                'https://api.exchangerate-api.com/v4/latest/USD',
                                                timeout=5
                                            )
                                            if usd_brl_response.status_code == 200:
                                                rates = usd_brl_response.json()
                                                if 'rates' in rates and 'BRL' in rates['rates']:
                                                    usd_to_brl = rates['rates']['BRL']
                                                    price = price * usd_to_brl
                                                    logger.info(f"Preço da {exchange_name} convertido para BRL: {price}")
                                        except Exception as e:
                                            logger.warning(f"Erro ao converter USD para BRL no CoinMarketCap: {e}")
                                            continue
                                    
                                    exchanges_data.append({
                                        'exchange': exchange_name,
                                        'price': price,
                                        'price_with_buy_fee': price * 1.001,
                                        'price_with_sell_fee': price * 0.999,
                                        'volume_24h': volume_24h,
                                        'liquidity': volume_24h * 0.01,  # Estima 1% do volume
                                        'timestamp': int(time.time() * 1000),
                                        'change_24h': float(pair.get('priceChange', {}).get('price24h', 0)),
                                        'bid': price * 0.999,
                                        'ask': price * 1.001,
                                        'high_24h': price * 1.02,
                                        'low_24h': price * 0.98,
                                        'response_time': 1.0,
                                        'symbol': 'USDT/BRL',
                                        'source': 'coinmarketcap_aggregator'
                                    })
                    
                    return exchanges_data
                    
        except Exception as e:
            logger.error(f"Erro ao buscar dados do CoinMarketCap: {e}")
            return None
    
    def fetch_cryptocompare_data(self) -> Optional[List[Dict]]:
        """
        Busca dados do CryptoCompare que agrega preços de múltiplas exchanges
        """
        try:
            # Busca preço geral do USDT em BRL
            response = self.session.get(
                'https://min-api.cryptocompare.com/data/price',
                params={
                    'fsym': 'USDT',
                    'tsyms': 'BRL'
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'BRL' in data:
                    price = float(data['BRL'])
                    
                    # Busca dados de volume das exchanges
                    volume_response = self.session.get(
                        'https://min-api.cryptocompare.com/data/top/exchanges/full',
                        params={
                            'fsym': 'USDT',
                            'tsym': 'BRL',
                            'limit': '10'
                        },
                        timeout=10
                    )
                    
                    exchanges_data = []
                    
                    if volume_response.status_code == 200:
                        volume_data = volume_response.json()
                        
                        if 'Data' in volume_data:
                            for exchange_info in volume_data['Data']:
                                exchange_name = exchange_info.get('MARKET', '')
                                
                                # Filtra exchanges que nos interessam
                                if exchange_name.lower() in ['binance', 'bybit', 'novadax']:
                                    volume_24h = float(exchange_info.get('VOLUME24HOURTO', 0))
                                    
                                    exchanges_data.append({
                                        'exchange': exchange_name.capitalize(),
                                        'price': price,
                                        'price_with_buy_fee': price * 1.001,
                                        'price_with_sell_fee': price * 0.999,
                                        'volume_24h': volume_24h,
                                        'liquidity': volume_24h * 0.01,
                                        'timestamp': int(time.time() * 1000),
                                        'change_24h': 0,  # CryptoCompare não fornece facilmente
                                        'bid': price * 0.999,
                                        'ask': price * 1.001,
                                        'high_24h': price * 1.02,
                                        'low_24h': price * 0.98,
                                        'response_time': 1.0,
                                        'symbol': 'USDT/BRL',
                                        'source': 'cryptocompare_aggregator'
                                    })
                    
                    # Se não conseguiu dados específicos por exchange, cria entrada genérica
                    if not exchanges_data:
                        exchanges_data.append({
                            'exchange': 'CryptoCompare',
                            'price': price,
                            'price_with_buy_fee': price * 1.002,
                            'price_with_sell_fee': price * 0.998,
                            'volume_24h': 0,
                            'liquidity': 100000,  # Valor estimado
                            'timestamp': int(time.time() * 1000),
                            'change_24h': 0,
                            'bid': price * 0.998,
                            'ask': price * 1.002,
                            'high_24h': price * 1.02,
                            'low_24h': price * 0.98,
                            'response_time': 1.0,
                            'symbol': 'USDT/BRL',
                            'source': 'cryptocompare_aggregator'
                        })
                    
                    return exchanges_data
                    
        except Exception as e:
            logger.error(f"Erro ao buscar dados do CryptoCompare: {e}")
            return None
    
    def fetch_alternative_binance_data(self) -> Optional[Dict]:
        """
        Tenta buscar dados da Binance através de endpoints alternativos ou mirrors
        CORRIGIDO: Agora busca o preço correto em BRL
        """
        alternative_endpoints = [
            'https://api.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
            'https://api1.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
            'https://api2.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
            'https://api3.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
            # Alguns mirrors ou CDNs alternativos (podem não funcionar)
            'https://data-api.binance.vision/api/v3/ticker/24hr?symbol=USDTBRL'
        ]
        
        for endpoint in alternative_endpoints:
            try:
                response = self.session.get(endpoint, timeout=8)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # CORREÇÃO: Verifica se o preço está em formato correto
                    last_price = float(data['lastPrice'])
                    
                    # Se o preço está próximo de 1, pode estar em USD, não BRL
                    # Preço normal do USDT/BRL deve estar entre 5-7 BRL
                    if last_price < 2.0:
                        logger.warning(f"Preço da Binance suspeito: {last_price} - pode estar em USD")
                        # Tenta buscar taxa de câmbio USD/BRL para converter
                        try:
                            usd_brl_response = self.session.get(
                                'https://api.exchangerate-api.com/v4/latest/USD',
                                timeout=5
                            )
                            if usd_brl_response.status_code == 200:
                                rates = usd_brl_response.json()
                                if 'rates' in rates and 'BRL' in rates['rates']:
                                    usd_to_brl = rates['rates']['BRL']
                                    last_price = last_price * usd_to_brl
                                    logger.info(f"Preço da Binance convertido para BRL: {last_price}")
                        except Exception as e:
                            logger.warning(f"Erro ao converter USD para BRL: {e}")
                            continue
                    
                    return {
                        "exchange": "Binance",
                        "price": last_price,
                        "price_with_buy_fee": last_price * 1.001,
                        "price_with_sell_fee": last_price * 0.999,
                        "volume_24h": float(data["quoteVolume"]),
                        "liquidity": float(data["quoteVolume"]) * 0.01,
                        "timestamp": int(data["closeTime"]),
                        "change_24h": float(data["priceChangePercent"]),
                        "bid": float(data["bidPrice"]) if "bidPrice" in data else None,
                        "ask": float(data["askPrice"]) if "askPrice" in data else None,
                        "high_24h": float(data["highPrice"]),
                        "low_24h": float(data["lowPrice"]),
                        "response_time": 1.0,
                        "symbol": "USDT/BRL",
                        "source": "binance_alternative_endpoint"
                    }
                    
            except Exception as e:
                logger.debug(f"Endpoint {endpoint} falhou: {e}")
                continue
        
        return None
    
    def fetch_bybit_alternative_data(self) -> Optional[Dict]:
        """
        Tenta buscar dados da Bybit através de agregadores ou endpoints alternativos
        """
        try:
            # Tenta através do CoinGecko que pode ter dados da Bybit
            response = self.session.get(
                'https://api.coingecko.com/api/v3/exchanges/bybit/tickers',
                params={'coin_ids': 'tether'},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'tickers' in data:
                    for ticker in data['tickers']:
                        if ticker.get('target') == 'BRL' and ticker.get('base') == 'USDT':
                            price = float(ticker.get('last', 0))
                            volume = float(ticker.get('volume', 0))
                            
                            if price > 0:
                                return {
                                    'exchange': 'Bybit',
                                    'price': price,
                                    'price_with_buy_fee': price * 1.001,
                                    'price_with_sell_fee': price * 0.999,
                                    'volume_24h': volume,
                                    'liquidity': volume * 0.01,
                                    'timestamp': int(time.time() * 1000),
                                    'change_24h': 0,
                                    'bid': price * 0.999,
                                    'ask': price * 1.001,
                                    'high_24h': price * 1.02,
                                    'low_24h': price * 0.98,
                                    'response_time': 1.0,
                                    'symbol': 'USDT/BRL',
                                    'source': 'bybit_via_coingecko'
                                }
                                
        except Exception as e:
            logger.error(f"Erro ao buscar dados alternativos da Bybit: {e}")
            
        return None
    
    def fetch_novadax_data(self) -> Optional[Dict]:
        """
        Tenta buscar dados da NovaDAX através de endpoints públicos ou agregadores
        """
        try:
            # A NovaDAX pode ter uma API pública básica
            response = self.session.get(
                'https://api.novadax.com/v1/market/tickers',
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'data' in data:
                    for ticker in data['data']:
                        if ticker.get('symbol') == 'USDT_BRL':
                            price = float(ticker.get('lastPrice', 0))
                            volume = float(ticker.get('baseVolume24h', 0))
                            
                            if price > 0:
                                return {
                                    'exchange': 'NovaDAX',
                                    'price': price,
                                    'price_with_buy_fee': price * 1.001,
                                    'price_with_sell_fee': price * 0.999,
                                    'volume_24h': volume,
                                    'liquidity': volume * 0.01,
                                    'timestamp': int(time.time() * 1000),
                                    'change_24h': float(ticker.get('priceChangePercent', 0)),
                                    'bid': float(ticker.get('bidPrice', price * 0.999)),
                                    'ask': float(ticker.get('askPrice', price * 1.001)),
                                    'high_24h': float(ticker.get('highPrice', price * 1.02)),
                                    'low_24h': float(ticker.get('lowPrice', price * 0.98)),
                                    'response_time': 1.0,
                                    'symbol': 'USDT/BRL',
                                    'source': 'novadax_direct_api'
                                }
                                
        except Exception as e:
            logger.error(f"Erro ao buscar dados da NovaDAX: {e}")
            
        return None
    
    def collect_all_third_party_data(self) -> List[Dict]:
        """
        Coleta dados de todas as fontes de terceiros disponíveis
        """
        all_data = []
        
        # CoinMarketCap
        cmc_data = self.fetch_coinmarketcap_data()
        if cmc_data:
            all_data.extend(cmc_data)
        
        # CryptoCompare
        cc_data = self.fetch_cryptocompare_data()
        if cc_data:
            all_data.extend(cc_data)
        
        # Binance alternativo (CORRIGIDO)
        binance_data = self.fetch_alternative_binance_data()
        if binance_data:
            all_data.append(binance_data)
        
        # Bybit alternativo
        bybit_data = self.fetch_bybit_alternative_data()
        if bybit_data:
            all_data.append(bybit_data)
        
        # NovaDAX
        novadax_data = self.fetch_novadax_data()
        if novadax_data:
            all_data.append(novadax_data)
        
        # Remove duplicatas baseado no nome da exchange
        seen_exchanges = set()
        unique_data = []
        
        for item in all_data:
            exchange_name = item['exchange'].lower()
            if exchange_name not in seen_exchanges:
                seen_exchanges.add(exchange_name)
                unique_data.append(item)
        
        logger.info(f"Coletados dados de {len(unique_data)} exchanges via APIs de terceiros")
        return unique_data

# Instância global
third_party_collector = ThirdPartyDataCollector()

