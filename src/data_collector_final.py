import ccxt
import requests
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.fixed_symbol_mapping import (
    SUPPORTED_EXCHANGES, P2P_EXCHANGES, EXCHANGE_CONFIGS,
    get_working_exchanges, get_symbol_for_exchange, 
    should_invert_price, get_orderbook_limit
)
from src.rate_limiter import rate_limiter, health_monitor

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinalDataCollector:
    """Coletor de dados final com 5+ fontes para garantir cobertura adequada"""
    
    def __init__(self):
        # Dados em cache
        self.spot_prices = []
        self.p2p_data = {}
        self.last_update = None
        
        # Controle de threads
        self.update_thread = None
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=8)
        
        # Configuração das exchanges
        self.exchanges = {}
        self._initialize_exchanges()
        
        # Estatísticas
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'rate_limited_requests': 0,
            'last_reset': time.time()
        }
    
    def _initialize_exchanges(self):
        """Inicializa as exchanges funcionais"""
        working_exchanges = get_working_exchanges()
        
        for exchange_name in working_exchanges:
            try:
                config = EXCHANGE_CONFIGS.get(exchange_name, {})
                
                # Configuração base
                exchange_config = {
                    'sandbox': False,
                    'rateLimit': config.get('rate_limit_ms', 100),
                    'enableRateLimit': True,
                    'timeout': 10000,
                    'headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    }
                }
                
                # Cria instância da exchange
                if exchange_name == 'okx':
                    self.exchanges[exchange_name] = ccxt.okx(exchange_config)
                elif exchange_name == 'kucoin':
                    self.exchanges[exchange_name] = ccxt.kucoin(exchange_config)
                elif exchange_name == 'bitget':
                    self.exchanges[exchange_name] = ccxt.bitget(exchange_config)
                elif exchange_name == 'mexc':
                    self.exchanges[exchange_name] = ccxt.mexc(exchange_config)
                
                logger.info(f"Exchange {exchange_name} inicializada com símbolo {get_symbol_for_exchange(exchange_name)}")
                
            except Exception as e:
                logger.error(f"Erro ao inicializar {exchange_name}: {e}")
    
    def start_data_collection(self):
        """Inicia a coleta de dados"""
        if self.running:
            return
        
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
        logger.info("Coleta de dados final iniciada com múltiplas fontes")
    
    def stop_data_collection(self):
        """Para a coleta de dados"""
        self.running = False
        if self.update_thread:
            self.update_thread.join()
        self.executor.shutdown(wait=True)
        logger.info("Coleta de dados parada")
    
    def _update_loop(self):
        """Loop principal de atualização"""
        while self.running:
            try:
                start_time = time.time()
                
                # Atualiza dados spot
                self._update_spot_prices()
                
                # Atualiza dados P2P
                self._update_p2p_data()
                
                self.last_update = datetime.now()
                
                # Espera 2 segundos entre atualizações
                elapsed = time.time() - start_time
                sleep_time = max(0, 2.0 - elapsed)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Erro no loop principal: {e}")
                time.sleep(5)
    
    def _update_spot_prices(self):
        """Atualiza preços spot com múltiplas fontes"""
        spot_data = []
        futures = []
        
        # Submete tasks para exchanges
        for exchange_name, exchange in self.exchanges.items():
            future = self.executor.submit(self._fetch_spot_data_safe, exchange_name, exchange)
            futures.append(future)
        
        # Adiciona fontes alternativas
        futures.append(self.executor.submit(self._fetch_coingecko_price))
        futures.append(self.executor.submit(self._fetch_binance_direct))
        
        # Coleta resultados
        for future in as_completed(futures, timeout=25):
            try:
                result = future.result()
                if result:
                    spot_data.append(result)
            except Exception as e:
                logger.warning(f"Erro ao coletar dados spot: {e}")
        
        # Valida e atualiza dados
        if spot_data:
            self.spot_prices = spot_data
            logger.info(f"Atualizados {len(spot_data)} preços spot de múltiplas fontes")
    
    def _fetch_spot_data_safe(self, exchange_name: str, exchange) -> Optional[Dict]:
        """Busca dados spot de forma segura"""
        try:
            symbol = get_symbol_for_exchange(exchange_name)
            if not symbol:
                return None
            
            config = EXCHANGE_CONFIGS.get(exchange_name, {})
            
            # Verifica rate limit
            ticker_weight = config.get('weight_per_ticker', 1)
            orderbook_weight = config.get('weight_per_orderbook', 10)
            
            wait_time = rate_limiter.wait_if_needed(exchange_name, ticker_weight + orderbook_weight)
            if wait_time > 20:
                logger.warning(f"Rate limit muito alto para {exchange_name}")
                return None
            
            start_time = time.time()
            
            # Busca ticker
            rate_limiter.record_request(exchange_name, ticker_weight, True)
            ticker = exchange.fetch_ticker(symbol)
            
            time.sleep(0.3)
            
            # Busca orderbook com limite correto
            orderbook_limit = get_orderbook_limit(exchange_name)
            rate_limiter.record_request(exchange_name, orderbook_weight, True)
            orderbook = exchange.fetch_order_book(symbol, limit=orderbook_limit)
            
            response_time = time.time() - start_time
            
            # Calcula liquidez
            bid_liquidity = sum([bid[1] * bid[0] for bid in orderbook['bids'][:5]]) if orderbook['bids'] else 0
            ask_liquidity = sum([ask[1] * ask[0] for ask in orderbook['asks'][:5]]) if orderbook['asks'] else 0
            total_liquidity = (bid_liquidity + ask_liquidity) / 2
            
            current_price = ticker['last']
            
            # Inverte preço se necessário (MEXC)
            if should_invert_price(exchange_name) and current_price > 0:
                current_price = 1.0 / current_price
                if ticker['bid'] and ticker['ask']:
                    ticker['bid'] = 1.0 / ticker['ask']
                    ticker['ask'] = 1.0 / ticker['bid']
            
            # Taxas padrão
            maker_fee = 0.001
            taker_fee = 0.001
            
            # Atualiza estatísticas
            self.stats['total_requests'] += 2
            self.stats['successful_requests'] += 2
            health_monitor.update_health(exchange_name, True, response_time)
            
            result = {
                'exchange': exchange_name.capitalize(),
                'price': current_price,
                'price_with_buy_fee': current_price * (1 + taker_fee),
                'price_with_sell_fee': current_price * (1 - taker_fee),
                'volume_24h': ticker['quoteVolume'] or 0,
                'liquidity': total_liquidity,
                'timestamp': int(time.time() * 1000),
                'change_24h': ticker['percentage'] or 0,
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'high_24h': ticker['high'],
                'low_24h': ticker['low'],
                'response_time': response_time,
                'symbol': symbol,
                'source': 'exchange_api'
            }
            
            logger.info(f"Preço {exchange_name}: {current_price:.6f} BRL (liquidez: ${total_liquidity:,.0f})")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao buscar dados de {exchange_name}: {e}")
            rate_limiter.record_request(exchange_name, 0, False)
            health_monitor.update_health(exchange_name, False)
            self.stats['failed_requests'] += 1
            return None
    
    def _fetch_coingecko_price(self) -> Optional[Dict]:
        """Busca preço via CoinGecko como fonte adicional"""
        try:
            response = requests.get(
                'https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=brl&include_24hr_change=true&include_24hr_vol=true',
                timeout=10,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'tether' in data and 'brl' in data['tether']:
                    price = data['tether']['brl']
                    change_24h = data['tether'].get('brl_24h_change', 0)
                    volume_24h = data['tether'].get('brl_24h_vol', 0)
                    
                    self.stats['total_requests'] += 1
                    self.stats['successful_requests'] += 1
                    
                    result = {
                        'exchange': 'CoinGecko',
                        'price': price,
                        'price_with_buy_fee': price * 1.002,  # Taxa estimada maior para agregador
                        'price_with_sell_fee': price * 0.998,
                        'volume_24h': volume_24h,
                        'liquidity': volume_24h * 0.01 if volume_24h > 0 else 100000,
                        'timestamp': int(time.time() * 1000),
                        'change_24h': change_24h,
                        'bid': price * 0.998,
                        'ask': price * 1.002,
                        'high_24h': price * 1.02,
                        'low_24h': price * 0.98,
                        'response_time': 1.0,
                        'symbol': 'USDT/BRL',
                        'source': 'price_aggregator'
                    }
                    
                    logger.info(f"Preço CoinGecko: {price:.6f} BRL (agregador)")
                    return result
                    
        except Exception as e:
            logger.warning(f"Erro ao buscar preço do CoinGecko: {e}")
            self.stats['failed_requests'] += 1
            return None
    
    def _fetch_binance_direct(self) -> Optional[Dict]:
        """Tenta buscar preço da Binance via API direta como fallback"""
        try:
            # Tenta diferentes endpoints da Binance
            endpoints = [
                'https://api.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
                'https://api1.binance.com/api/v3/ticker/24hr?symbol=USDTBRL',
                'https://api2.binance.com/api/v3/ticker/24hr?symbol=USDTBRL'
            ]
            
            for endpoint in endpoints:
                try:
                    response = requests.get(
                        endpoint,
                        timeout=8,
                        headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                        }
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Busca orderbook
                        orderbook_endpoint = endpoint.replace('ticker/24hr', 'depth') + '&limit=5'
                        orderbook_response = requests.get(orderbook_endpoint, timeout=5)
                        
                        liquidity = 500000  # Valor padrão
                        if orderbook_response.status_code == 200:
                            orderbook_data = orderbook_response.json()
                            if 'bids' in orderbook_data and 'asks' in orderbook_data:
                                bid_liquidity = sum([float(bid[1]) * float(bid[0]) for bid in orderbook_data['bids'][:5]])
                                ask_liquidity = sum([float(ask[1]) * float(ask[0]) for ask in orderbook_data['asks'][:5]])
                                liquidity = (bid_liquidity + ask_liquidity) / 2
                        
                        self.stats['total_requests'] += 1
                        self.stats['successful_requests'] += 1
                        
                        result = {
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
                            'symbol': 'USDT/BRL',
                            'source': 'direct_api'
                        }
                        
                        logger.info(f"Preço Binance (direto): {result['price']:.6f} BRL")
                        return result
                        
                except requests.exceptions.RequestException:
                    continue  # Tenta próximo endpoint
                    
        except Exception as e:
            logger.warning(f"Erro ao buscar preço direto da Binance: {e}")
            self.stats['failed_requests'] += 1
            return None
    
    def _update_p2p_data(self):
        """Atualiza dados P2P"""
        p2p_data = {
            'best_buy': None,
            'best_sell': None,
            'opportunities': []
        }
        
        # Binance P2P
        try:
            binance_p2p = self._fetch_binance_p2p()
            if binance_p2p:
                if binance_p2p['buy']:
                    p2p_data['best_buy'] = min(binance_p2p['buy'], key=lambda x: x['price'])
                if binance_p2p['sell']:
                    p2p_data['best_sell'] = max(binance_p2p['sell'], key=lambda x: x['price'])
        except Exception as e:
            logger.warning(f"Erro ao buscar P2P: {e}")
        
        self.p2p_data = p2p_data
    
    def _fetch_binance_p2p(self) -> Optional[Dict]:
        """Busca dados P2P da Binance"""
        try:
            if not rate_limiter.can_make_request('binance_p2p', 1):
                return None
            
            buy_payload = {
                "asset": "USDT",
                "fiat": "BRL",
                "merchantCheck": False,
                "page": 1,
                "payTypes": [],
                "publisherType": None,
                "rows": 10,
                "tradeType": "BUY"
            }
            
            sell_payload = {
                "asset": "USDT",
                "fiat": "BRL",
                "merchantCheck": False,
                "page": 1,
                "payTypes": [],
                "publisherType": None,
                "rows": 10,
                "tradeType": "SELL"
            }
            
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
                'Origin': 'https://p2p.binance.com',
                'Referer': 'https://p2p.binance.com/'
            }
            
            endpoint = P2P_EXCHANGES['binance']['endpoint']
            
            # Busca ofertas
            buy_response = requests.post(endpoint, json=buy_payload, headers=headers, timeout=10)
            time.sleep(1)
            sell_response = requests.post(endpoint, json=sell_payload, headers=headers, timeout=10)
            
            rate_limiter.record_request('binance_p2p', 2, True)
            
            buy_offers = []
            sell_offers = []
            
            # Processa ofertas de compra
            if buy_response.status_code == 200:
                buy_data = buy_response.json()
                if buy_data.get('success') and buy_data.get('data'):
                    for ad in buy_data['data'][:5]:
                        try:
                            price = float(ad['adv']['price'])
                            amount = float(ad['adv']['surplusAmount'])
                            liquidity = amount * price
                            
                            if liquidity >= 100:
                                buy_offers.append({
                                    'platform': 'Binance P2P',
                                    'price': price,
                                    'liquidity': liquidity,
                                    'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                                    'trader': ad['advertiser']['nickName'],
                                    'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                                    'completed_trades': int(ad['advertiser']['monthOrderCount'])
                                })
                        except (KeyError, ValueError):
                            continue
            
            # Processa ofertas de venda
            if sell_response.status_code == 200:
                sell_data = sell_response.json()
                if sell_data.get('success') and sell_data.get('data'):
                    for ad in sell_data['data'][:5]:
                        try:
                            price = float(ad['adv']['price'])
                            amount = float(ad['adv']['surplusAmount'])
                            liquidity = amount * price
                            
                            if liquidity >= 100:
                                sell_offers.append({
                                    'platform': 'Binance P2P',
                                    'price': price,
                                    'liquidity': liquidity,
                                    'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                                    'trader': ad['advertiser']['nickName'],
                                    'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                                    'completed_trades': int(ad['advertiser']['monthOrderCount'])
                                })
                        except (KeyError, ValueError):
                            continue
            
            self.stats['total_requests'] += 2
            self.stats['successful_requests'] += 2
            
            logger.info(f"P2P Binance: {len(buy_offers)} compras, {len(sell_offers)} vendas")
            return {'buy': buy_offers, 'sell': sell_offers}
            
        except Exception as e:
            logger.error(f"Erro ao buscar P2P Binance: {e}")
            rate_limiter.record_request('binance_p2p', 0, False)
            self.stats['failed_requests'] += 1
            return None
    
    def get_spot_prices(self, min_liquidity: float = 0) -> List[Dict]:
        """Retorna preços spot filtrados"""
        if not self.spot_prices:
            return []
        
        filtered_prices = [
            price for price in self.spot_prices 
            if price['liquidity'] >= min_liquidity
        ]
        
        return sorted(filtered_prices, key=lambda x: x['price'])
    
    def get_p2p_data(self, min_liquidity: float = 0) -> Dict:
        """Retorna dados P2P filtrados"""
        if not self.p2p_data:
            return {'best_buy': None, 'best_sell': None, 'opportunities': []}
        
        filtered_data = self.p2p_data.copy()
        
        if filtered_data['best_buy'] and filtered_data['best_buy']['liquidity'] < min_liquidity:
            filtered_data['best_buy'] = None
        
        if filtered_data['best_sell'] and filtered_data['best_sell']['liquidity'] < min_liquidity:
            filtered_data['best_sell'] = None
        
        return filtered_data
    
    def get_arbitrage_opportunities(self, min_liquidity: float = 0, min_profit: float = 10) -> List[Dict]:
        """Identifica oportunidades de arbitragem"""
        opportunities = []
        spot_prices = self.get_spot_prices(min_liquidity)
        p2p_data = self.get_p2p_data(min_liquidity)
        
        if len(spot_prices) < 2:
            return opportunities
        
        # Arbitragem Spot-to-Spot
        for i, buy_exchange in enumerate(spot_prices):
            for j, sell_exchange in enumerate(spot_prices):
                if i != j:
                    buy_price = buy_exchange['price_with_buy_fee']
                    sell_price = sell_exchange['price_with_sell_fee']
                    
                    if sell_price > buy_price:
                        max_amount_buy = buy_exchange['liquidity'] / buy_price
                        max_amount_sell = sell_exchange['liquidity'] / sell_price
                        optimal_amount = min(max_amount_buy, max_amount_sell, 10000)
                        
                        if optimal_amount >= 100:
                            gross_profit = (sell_price - buy_price) * optimal_amount
                            additional_costs = optimal_amount * 0.002
                            net_profit = gross_profit - additional_costs
                            
                            if net_profit >= min_profit:
                                profit_percentage = (net_profit / (buy_price * optimal_amount)) * 100
                                
                                opportunities.append({
                                    'type': 'spot_to_spot',
                                    'buy_platform': buy_exchange['exchange'],
                                    'sell_platform': sell_exchange['exchange'],
                                    'buy_price': buy_price,
                                    'sell_price': sell_price,
                                    'optimal_amount': optimal_amount,
                                    'profit_analysis': {
                                        'gross_profit': gross_profit,
                                        'net_profit': net_profit,
                                        'profit_percentage': profit_percentage,
                                        'profit_margin': (net_profit / gross_profit) * 100 if gross_profit > 0 else 0
                                    },
                                    'cost_breakdown': {
                                        'buy_cost': buy_price * optimal_amount,
                                        'sell_revenue': sell_price * optimal_amount,
                                        'additional_costs': additional_costs,
                                        'total_cost': buy_price * optimal_amount + additional_costs
                                    },
                                    'risk_score': self._calculate_risk_score(buy_exchange, sell_exchange),
                                    'execution_time_estimate': 300,
                                    'liquidity': min(buy_exchange['liquidity'], sell_exchange['liquidity'])
                                })
        
        # Arbitragem com P2P
        if p2p_data['best_buy'] and p2p_data['best_sell']:
            for spot_exchange in spot_prices:
                # P2P Buy -> Spot Sell
                p2p_buy_price = p2p_data['best_buy']['price']
                spot_sell_price = spot_exchange['price_with_sell_fee']
                
                if spot_sell_price > p2p_buy_price:
                    max_amount = min(
                        p2p_data['best_buy']['liquidity'] / p2p_buy_price,
                        spot_exchange['liquidity'] / spot_sell_price,
                        5000
                    )
                    
                    if max_amount >= 100:
                        gross_profit = (spot_sell_price - p2p_buy_price) * max_amount
                        additional_costs = max_amount * 0.005
                        net_profit = gross_profit - additional_costs
                        
                        if net_profit >= min_profit:
                            profit_percentage = (net_profit / (p2p_buy_price * max_amount)) * 100
                            
                            opportunities.append({
                                'type': 'p2p_to_spot',
                                'buy_platform': p2p_data['best_buy']['platform'],
                                'sell_platform': spot_exchange['exchange'],
                                'buy_price': p2p_buy_price,
                                'sell_price': spot_sell_price,
                                'optimal_amount': max_amount,
                                'profit_analysis': {
                                    'gross_profit': gross_profit,
                                    'net_profit': net_profit,
                                    'profit_percentage': profit_percentage,
                                    'profit_margin': (net_profit / gross_profit) * 100 if gross_profit > 0 else 0
                                },
                                'cost_breakdown': {
                                    'buy_cost': p2p_buy_price * max_amount,
                                    'sell_revenue': spot_sell_price * max_amount,
                                    'additional_costs': additional_costs,
                                    'total_cost': p2p_buy_price * max_amount + additional_costs
                                },
                                'risk_score': 65,
                                'execution_time_estimate': 900,
                                'liquidity': min(p2p_data['best_buy']['liquidity'], spot_exchange['liquidity'])
                            })
        
        # Ordena por lucro líquido
        opportunities.sort(key=lambda x: x['profit_analysis']['net_profit'], reverse=True)
        return opportunities[:10]
    
    def _calculate_risk_score(self, buy_exchange: Dict, sell_exchange: Dict) -> int:
        """Calcula score de risco"""
        risk_score = 30
        
        min_liquidity = min(buy_exchange['liquidity'], sell_exchange['liquidity'])
        if min_liquidity < 10000:
            risk_score += 20
        elif min_liquidity < 50000:
            risk_score += 10
        
        min_volume = min(buy_exchange['volume_24h'], sell_exchange['volume_24h'])
        if min_volume < 100000:
            risk_score += 15
        elif min_volume < 500000:
            risk_score += 8
        
        avg_response_time = (buy_exchange.get('response_time', 0) + 
                           sell_exchange.get('response_time', 0)) / 2
        if avg_response_time > 5:
            risk_score += 10
        
        price_diff = abs(buy_exchange['price'] - sell_exchange['price']) / buy_exchange['price']
        if price_diff > 0.05:
            risk_score += 25
        
        return min(risk_score, 100)
    
    def get_system_status(self) -> Dict:
        """Retorna status do sistema"""
        current_time = time.time()
        uptime = current_time - self.stats['last_reset']
        
        exchange_status = {}
        for exchange_name in self.exchanges.keys():
            exchange_status[exchange_name] = {
                'rate_limiter': rate_limiter.get_status(exchange_name),
                'health': health_monitor.get_health_status(exchange_name),
                'symbol': get_symbol_for_exchange(exchange_name)
            }
        
        # Adiciona status das fontes alternativas
        exchange_status['coingecko'] = {
            'type': 'price_aggregator',
            'active': True
        }
        
        exchange_status['binance_direct'] = {
            'type': 'direct_api',
            'active': True
        }
        
        return {
            'system': {
                'running': self.running,
                'uptime_seconds': uptime,
                'last_update': self.last_update.isoformat() if self.last_update else None,
                'total_sources': len(self.exchanges) + 2,  # exchanges + 2 fontes alternativas
                'active_sources': len(self.spot_prices)
            },
            'statistics': self.stats,
            'exchanges': exchange_status,
            'data_summary': {
                'spot_prices_count': len(self.spot_prices),
                'p2p_offers_available': bool(self.p2p_data.get('best_buy') or self.p2p_data.get('best_sell')),
                'arbitrage_opportunities': len(self.get_arbitrage_opportunities())
            }
        }

# Instância global do coletor final
data_collector = FinalDataCollector()

