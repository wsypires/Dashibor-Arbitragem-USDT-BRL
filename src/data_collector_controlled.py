import ccxt
import requests
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.api_limits_config import (
    EXCHANGE_LIMITS, GENERAL_CONFIG, EXCHANGE_PRIORITY, 
    FALLBACK_ENDPOINTS, P2P_CONFIG, SYMBOL_MAPPING,
    get_exchange_config, get_safe_request_interval, 
    is_exchange_supported, get_priority_exchanges
)
from src.rate_limiter import rate_limiter, health_monitor

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ControlledDataCollector:
    """Coletor de dados com controle rigoroso de rate limiting"""
    
    def __init__(self):
        # Dados em cache
        self.spot_prices = []
        self.p2p_data = {}
        self.last_update = None
        
        # Controle de threads
        self.update_thread = None
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=8)
        
        # Configuração das exchanges com rate limiting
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
        """Inicializa as exchanges com configurações otimizadas"""
        priority_exchanges = get_priority_exchanges()
        
        for exchange_name in priority_exchanges:
            if not is_exchange_supported(exchange_name):
                continue
            
            try:
                config = get_exchange_config(exchange_name)
                
                # Configuração específica por exchange
                exchange_config = {
                    'sandbox': False,
                    'rateLimit': int(60000 / config.get('requests_per_minute', 600)),  # ms entre requests
                    'enableRateLimit': True,
                    'timeout': GENERAL_CONFIG['timeout'] * 1000,  # ccxt usa ms
                    'headers': {
                        'User-Agent': GENERAL_CONFIG['user_agent']
                    }
                }
                
                # Cria instância da exchange
                if exchange_name == 'binance':
                    self.exchanges[exchange_name] = ccxt.binance(exchange_config)
                elif exchange_name == 'okx':
                    self.exchanges[exchange_name] = ccxt.okx(exchange_config)
                elif exchange_name == 'kucoin':
                    self.exchanges[exchange_name] = ccxt.kucoin(exchange_config)
                elif exchange_name == 'bitget':
                    self.exchanges[exchange_name] = ccxt.bitget(exchange_config)
                elif exchange_name == 'mexc':
                    self.exchanges[exchange_name] = ccxt.mexc(exchange_config)
                elif exchange_name == 'gateio':
                    self.exchanges[exchange_name] = ccxt.gateio(exchange_config)
                
                logger.info(f"Exchange {exchange_name} inicializada com rate limit de {exchange_config['rateLimit']}ms")
                
            except Exception as e:
                logger.error(f"Erro ao inicializar {exchange_name}: {e}")
    
    def start_data_collection(self):
        """Inicia a coleta de dados controlada"""
        if self.running:
            return
        
        self.running = True
        self.update_thread = threading.Thread(target=self._controlled_update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
        logger.info("Coleta de dados controlada iniciada")
    
    def stop_data_collection(self):
        """Para a coleta de dados"""
        self.running = False
        if self.update_thread:
            self.update_thread.join()
        self.executor.shutdown(wait=True)
        logger.info("Coleta de dados parada")
    
    def _controlled_update_loop(self):
        """Loop principal com controle rigoroso"""
        while self.running:
            try:
                start_time = time.time()
                
                # Atualiza dados spot com controle
                self._update_spot_prices_controlled()
                
                # Atualiza dados P2P com controle
                self._update_p2p_data_controlled()
                
                self.last_update = datetime.now()
                
                # Calcula tempo de espera baseado na configuração
                elapsed = time.time() - start_time
                sleep_time = max(0, GENERAL_CONFIG['update_interval_seconds'] - elapsed)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Erro no loop principal: {e}")
                time.sleep(GENERAL_CONFIG['retry_delay'])
    
    def _update_spot_prices_controlled(self):
        """Atualiza preços spot com controle rigoroso"""
        spot_data = []
        futures = []
        
        # Submete tasks para thread pool
        for exchange_name, exchange in self.exchanges.items():
            future = self.executor.submit(self._fetch_spot_data_safe, exchange_name, exchange)
            futures.append(future)
        
        # Coleta resultados com timeout
        for future in as_completed(futures, timeout=30):
            try:
                result = future.result()
                if result:
                    spot_data.append(result)
            except Exception as e:
                logger.warning(f"Erro ao coletar dados spot: {e}")
        
        # Valida e filtra dados
        validated_data = self._validate_spot_data(spot_data)
        
        if validated_data:
            self.spot_prices = validated_data
            logger.info(f"Atualizados {len(validated_data)} preços spot")
    
    def _fetch_spot_data_safe(self, exchange_name: str, exchange) -> Optional[Dict]:
        """Busca dados spot de forma segura com rate limiting"""
        try:
            config = get_exchange_config(exchange_name)
            symbol = SYMBOL_MAPPING.get(exchange_name, 'USDT/BRL')
            
            # Verifica se pode fazer request
            ticker_weight = config.get('weight_per_ticker', 2)
            orderbook_weight = config.get('weight_per_orderbook', 20)
            
            # Espera se necessário
            wait_time = rate_limiter.wait_if_needed(exchange_name, ticker_weight + orderbook_weight)
            if wait_time > 30:  # Se espera mais que 30s, pula
                logger.warning(f"Rate limit muito alto para {exchange_name}, pulando")
                return None
            
            start_time = time.time()
            
            # Busca ticker
            rate_limiter.record_request(exchange_name, ticker_weight, True)
            ticker = exchange.fetch_ticker(symbol)
            
            # Pequena pausa entre requests
            time.sleep(0.5)
            
            # Busca orderbook
            rate_limiter.record_request(exchange_name, orderbook_weight, True)
            orderbook = exchange.fetch_order_book(symbol, limit=5)
            
            response_time = time.time() - start_time
            
            # Calcula liquidez
            bid_liquidity = sum([bid[1] * bid[0] for bid in orderbook['bids'][:5]]) if orderbook['bids'] else 0
            ask_liquidity = sum([ask[1] * ask[0] for ask in orderbook['asks'][:5]]) if orderbook['asks'] else 0
            total_liquidity = (bid_liquidity + ask_liquidity) / 2
            
            # Busca taxas (com fallback)
            try:
                trading_fees = exchange.fetch_trading_fees()
                maker_fee = trading_fees.get('maker', 0.001) if trading_fees else 0.001
                taker_fee = trading_fees.get('taker', 0.001) if trading_fees else 0.001
            except:
                maker_fee = taker_fee = 0.001  # Fallback padrão
            
            current_price = ticker['last']
            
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
                'response_time': response_time
            }
            
            logger.info(f"Preço {exchange_name}: {current_price:.6f} BRL (liquidez: ${total_liquidity:,.0f})")
            return result
            
        except ccxt.RateLimitExceeded as e:
            logger.warning(f"Rate limit excedido para {exchange_name}: {e}")
            rate_limiter.record_request(exchange_name, 0, False)
            health_monitor.update_health(exchange_name, False)
            self.stats['rate_limited_requests'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Erro ao buscar dados de {exchange_name}: {e}")
            rate_limiter.record_request(exchange_name, 0, False)
            health_monitor.update_health(exchange_name, False)
            self.stats['failed_requests'] += 1
            return None
    
    def _validate_spot_data(self, spot_data: List[Dict]) -> List[Dict]:
        """Valida e filtra dados spot"""
        if not spot_data:
            return []
        
        # Calcula preço médio para detectar outliers
        prices = [data['price'] for data in spot_data]
        avg_price = sum(prices) / len(prices)
        max_deviation = GENERAL_CONFIG['max_price_deviation']
        
        validated_data = []
        for data in spot_data:
            # Verifica se o preço está dentro do desvio aceitável
            price_deviation = abs(data['price'] - avg_price) / avg_price
            
            if price_deviation <= max_deviation:
                # Verifica liquidez mínima
                if data['liquidity'] >= GENERAL_CONFIG['min_liquidity_usd']:
                    validated_data.append(data)
                else:
                    logger.warning(f"Liquidez baixa em {data['exchange']}: ${data['liquidity']:,.0f}")
            else:
                logger.warning(f"Preço suspeito em {data['exchange']}: {data['price']:.6f} (desvio: {price_deviation:.2%})")
        
        return validated_data
    
    def _update_p2p_data_controlled(self):
        """Atualiza dados P2P com controle"""
        p2p_data = {
            'best_buy': None,
            'best_sell': None,
            'opportunities': []
        }
        
        # Apenas Binance tem API P2P pública disponível
        try:
            binance_p2p = self._fetch_binance_p2p_controlled()
            if binance_p2p:
                if binance_p2p['buy']:
                    p2p_data['best_buy'] = min(binance_p2p['buy'], key=lambda x: x['price'])
                if binance_p2p['sell']:
                    p2p_data['best_sell'] = max(binance_p2p['sell'], key=lambda x: x['price'])
        except Exception as e:
            logger.warning(f"Erro ao buscar P2P: {e}")
        
        self.p2p_data = p2p_data
    
    def _fetch_binance_p2p_controlled(self) -> Optional[Dict]:
        """Busca dados P2P da Binance com controle"""
        try:
            # Verifica rate limit para P2P
            if not rate_limiter.can_make_request('binance_p2p', 1):
                logger.debug("Rate limit ativo para Binance P2P")
                return None
            
            config = P2P_CONFIG['binance']
            
            # Busca ofertas de compra e venda
            buy_response = requests.post(
                EXCHANGE_LIMITS['binance']['p2p_endpoint'],
                json=config['buy_payload'],
                headers=config['headers'],
                timeout=GENERAL_CONFIG['timeout']
            )
            
            time.sleep(1)  # Pausa entre requests P2P
            
            sell_response = requests.post(
                EXCHANGE_LIMITS['binance']['p2p_endpoint'],
                json=config['sell_payload'],
                headers=config['headers'],
                timeout=GENERAL_CONFIG['timeout']
            )
            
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
                            
                            # Filtra por liquidez mínima
                            if liquidity >= config['min_amount']:
                                buy_offers.append({
                                    'platform': 'Binance P2P',
                                    'price': price,
                                    'liquidity': liquidity,
                                    'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                                    'trader': ad['advertiser']['nickName'],
                                    'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                                    'completed_trades': int(ad['advertiser']['monthOrderCount'])
                                })
                        except (KeyError, ValueError) as e:
                            logger.debug(f"Erro ao processar oferta P2P: {e}")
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
                            
                            if liquidity >= config['min_amount']:
                                sell_offers.append({
                                    'platform': 'Binance P2P',
                                    'price': price,
                                    'liquidity': liquidity,
                                    'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                                    'trader': ad['advertiser']['nickName'],
                                    'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                                    'completed_trades': int(ad['advertiser']['monthOrderCount'])
                                })
                        except (KeyError, ValueError) as e:
                            logger.debug(f"Erro ao processar oferta P2P: {e}")
                            continue
            
            self.stats['total_requests'] += 2
            self.stats['successful_requests'] += 2
            
            logger.info(f"P2P Binance: {len(buy_offers)} compras, {len(sell_offers)} vendas")
            return {'buy': buy_offers, 'sell': sell_offers}
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro de rede ao buscar P2P Binance: {e}")
            rate_limiter.record_request('binance_p2p', 0, False)
            self.stats['failed_requests'] += 1
            return None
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
        """Identifica oportunidades de arbitragem reais"""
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
                        # Calcula quantidade ótima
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
        
        # Arbitragem com P2P (similar ao anterior, mas com dados reais)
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
        """Calcula score de risco baseado em dados reais"""
        risk_score = 30
        
        # Risco baseado na liquidez
        min_liquidity = min(buy_exchange['liquidity'], sell_exchange['liquidity'])
        if min_liquidity < 10000:
            risk_score += 20
        elif min_liquidity < 50000:
            risk_score += 10
        
        # Risco baseado no volume
        min_volume = min(buy_exchange['volume_24h'], sell_exchange['volume_24h'])
        if min_volume < 100000:
            risk_score += 15
        elif min_volume < 500000:
            risk_score += 8
        
        # Risco baseado no tempo de resposta
        avg_response_time = (buy_exchange.get('response_time', 0) + 
                           sell_exchange.get('response_time', 0)) / 2
        if avg_response_time > 5:
            risk_score += 10
        
        # Risco baseado na diferença de preço
        price_diff = abs(buy_exchange['price'] - sell_exchange['price']) / buy_exchange['price']
        if price_diff > 0.05:
            risk_score += 25
        
        return min(risk_score, 100)
    
    def get_system_status(self) -> Dict:
        """Retorna status completo do sistema"""
        current_time = time.time()
        uptime = current_time - self.stats['last_reset']
        
        # Status das exchanges
        exchange_status = {}
        for exchange_name in self.exchanges.keys():
            exchange_status[exchange_name] = {
                'rate_limiter': rate_limiter.get_status(exchange_name),
                'health': health_monitor.get_health_status(exchange_name)
            }
        
        return {
            'system': {
                'running': self.running,
                'uptime_seconds': uptime,
                'last_update': self.last_update.isoformat() if self.last_update else None,
                'update_interval': GENERAL_CONFIG['update_interval_seconds']
            },
            'statistics': self.stats,
            'exchanges': exchange_status,
            'data_summary': {
                'spot_prices_count': len(self.spot_prices),
                'p2p_offers_available': bool(self.p2p_data.get('best_buy') or self.p2p_data.get('best_sell')),
                'arbitrage_opportunities': len(self.get_arbitrage_opportunities())
            }
        }

# Instância global do coletor controlado
data_collector = ControlledDataCollector()

