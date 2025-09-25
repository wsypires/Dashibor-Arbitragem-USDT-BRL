import ccxt
import requests
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional
import logging
import asyncio
import aiohttp

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealDataCollector:
    """Coletor de dados real das exchanges"""
    
    def __init__(self):
        # Dados em cache
        self.spot_prices = []
        self.p2p_data = {}
        self.last_update = None
        
        # Thread de atualização
        self.update_thread = None
        self.running = False
        
        # Configuração das exchanges
        self.exchanges = {
            'binance': ccxt.binance({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            }),
            'okx': ccxt.okx({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            }),
            'kucoin': ccxt.kucoin({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            }),
            'bitget': ccxt.bitget({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            }),
            'mexc': ccxt.mexc({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            }),
            'gateio': ccxt.gateio({
                'sandbox': False,
                'rateLimit': 1200,
                'enableRateLimit': True,
            })
        }
        
        # URLs para P2P (quando disponível via API)
        self.p2p_urls = {
            'binance': 'https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search',
            'okx': 'https://www.okx.com/v3/c2c/tradingOrders/books',
            'kucoin': 'https://api.kucoin.com/api/v1/otc/ad/list',
            'bybit': 'https://api2.bybit.com/fiat/otc/item/online'
        }
    
    def start_data_collection(self):
        """Inicia a coleta de dados em tempo real"""
        if self.running:
            return
        
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
        logger.info("Coleta de dados reais iniciada")
    
    def stop_data_collection(self):
        """Para a coleta de dados"""
        self.running = False
        if self.update_thread:
            self.update_thread.join()
        logger.info("Coleta de dados parada")
    
    def _update_loop(self):
        """Loop principal de atualização dos dados"""
        while self.running:
            try:
                self._update_spot_prices()
                self._update_p2p_data()
                self.last_update = datetime.now()
                time.sleep(1)  # Atualiza a cada segundo
            except Exception as e:
                logger.error(f"Erro na atualização dos dados: {e}")
                time.sleep(5)  # Espera 5 segundos em caso de erro
    
    def _update_spot_prices(self):
        """Atualiza os preços spot das exchanges com dados reais"""
        spot_data = []
        symbol = 'USDT/BRL'
        
        for exchange_name, exchange in self.exchanges.items():
            try:
                # Busca ticker do USDT/BRL
                ticker = exchange.fetch_ticker(symbol)
                
                # Busca orderbook para liquidez
                orderbook = exchange.fetch_order_book(symbol, limit=5)
                
                # Calcula liquidez baseada no orderbook
                bid_liquidity = sum([bid[1] * bid[0] for bid in orderbook['bids'][:5]]) if orderbook['bids'] else 0
                ask_liquidity = sum([ask[1] * ask[0] for ask in orderbook['asks'][:5]]) if orderbook['asks'] else 0
                total_liquidity = (bid_liquidity + ask_liquidity) / 2
                
                # Busca informações de taxa de trading
                trading_fees = exchange.fetch_trading_fees()
                maker_fee = trading_fees.get('maker', 0.001) if trading_fees else 0.001
                taker_fee = trading_fees.get('taker', 0.001) if trading_fees else 0.001
                
                # Preço atual
                current_price = ticker['last']
                
                spot_data.append({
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
                    'low_24h': ticker['low']
                })
                
                logger.info(f"Preço {exchange_name}: {current_price:.6f} BRL")
                
            except Exception as e:
                logger.warning(f"Erro ao buscar dados de {exchange_name}: {e}")
                # Em caso de erro, tenta manter dados anteriores se existirem
                continue
        
        if spot_data:
            self.spot_prices = spot_data
    
    def _update_p2p_data(self):
        """Atualiza os dados P2P das exchanges com dados reais"""
        p2p_data = {
            'best_buy': None,
            'best_sell': None,
            'opportunities': []
        }
        
        buy_offers = []
        sell_offers = []
        
        # Binance P2P
        try:
            binance_p2p = self._fetch_binance_p2p()
            if binance_p2p:
                buy_offers.extend(binance_p2p['buy'])
                sell_offers.extend(binance_p2p['sell'])
        except Exception as e:
            logger.warning(f"Erro ao buscar P2P Binance: {e}")
        
        # OKX P2P
        try:
            okx_p2p = self._fetch_okx_p2p()
            if okx_p2p:
                buy_offers.extend(okx_p2p['buy'])
                sell_offers.extend(okx_p2p['sell'])
        except Exception as e:
            logger.warning(f"Erro ao buscar P2P OKX: {e}")
        
        # Encontra as melhores ofertas
        if buy_offers:
            p2p_data['best_buy'] = min(buy_offers, key=lambda x: x['price'])
        
        if sell_offers:
            p2p_data['best_sell'] = max(sell_offers, key=lambda x: x['price'])
        
        self.p2p_data = p2p_data
    
    def _fetch_binance_p2p(self):
        """Busca dados P2P da Binance"""
        try:
            # Busca ofertas de compra (usuário vende USDT)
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
            
            # Busca ofertas de venda (usuário compra USDT)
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
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            buy_response = requests.post(self.p2p_urls['binance'], json=buy_payload, headers=headers, timeout=10)
            sell_response = requests.post(self.p2p_urls['binance'], json=sell_payload, headers=headers, timeout=10)
            
            buy_offers = []
            sell_offers = []
            
            if buy_response.status_code == 200:
                buy_data = buy_response.json()
                if buy_data.get('success') and buy_data.get('data'):
                    for ad in buy_data['data'][:5]:  # Top 5 ofertas
                        buy_offers.append({
                            'platform': 'Binance P2P',
                            'price': float(ad['adv']['price']),
                            'liquidity': float(ad['adv']['surplusAmount']) * float(ad['adv']['price']),
                            'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                            'trader': ad['advertiser']['nickName'],
                            'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                            'completed_trades': int(ad['advertiser']['monthOrderCount'])
                        })
            
            if sell_response.status_code == 200:
                sell_data = sell_response.json()
                if sell_data.get('success') and sell_data.get('data'):
                    for ad in sell_data['data'][:5]:  # Top 5 ofertas
                        sell_offers.append({
                            'platform': 'Binance P2P',
                            'price': float(ad['adv']['price']),
                            'liquidity': float(ad['adv']['surplusAmount']) * float(ad['adv']['price']),
                            'payment_methods': [method['identifier'] for method in ad['adv']['tradeMethods']],
                            'trader': ad['advertiser']['nickName'],
                            'rating': float(ad['advertiser']['monthFinishRate']) * 100,
                            'completed_trades': int(ad['advertiser']['monthOrderCount'])
                        })
            
            return {'buy': buy_offers, 'sell': sell_offers}
            
        except Exception as e:
            logger.error(f"Erro ao buscar P2P Binance: {e}")
            return None
    
    def _fetch_okx_p2p(self):
        """Busca dados P2P da OKX"""
        try:
            # OKX P2P API (se disponível publicamente)
            # Por enquanto, retorna lista vazia pois a API pode requerer autenticação
            return {'buy': [], 'sell': []}
        except Exception as e:
            logger.error(f"Erro ao buscar P2P OKX: {e}")
            return None
    
    def get_spot_prices(self, min_liquidity: float = 0) -> List[Dict]:
        """Retorna os preços spot filtrados por liquidez mínima"""
        if not self.spot_prices:
            return []
        
        filtered_prices = [
            price for price in self.spot_prices 
            if price['liquidity'] >= min_liquidity
        ]
        
        return sorted(filtered_prices, key=lambda x: x['price'])
    
    def get_p2p_data(self, min_liquidity: float = 0) -> Dict:
        """Retorna os dados P2P filtrados por liquidez mínima"""
        if not self.p2p_data:
            return {'best_buy': None, 'best_sell': None, 'opportunities': []}
        
        filtered_data = self.p2p_data.copy()
        
        # Filtra por liquidez mínima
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
                        # Calcula quantidade ótima baseada na liquidez
                        max_amount_buy = buy_exchange['liquidity'] / buy_price
                        max_amount_sell = sell_exchange['liquidity'] / sell_price
                        optimal_amount = min(max_amount_buy, max_amount_sell, 10000)  # Máximo de 10k USDT
                        
                        if optimal_amount >= 100:  # Mínimo de 100 USDT
                            gross_profit = (sell_price - buy_price) * optimal_amount
                            
                            # Considera custos adicionais (spread, slippage, etc.)
                            additional_costs = optimal_amount * 0.002  # 0.2% de custos adicionais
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
                                    'execution_time_estimate': 300,  # 5 minutos
                                    'liquidity': min(buy_exchange['liquidity'], sell_exchange['liquidity'])
                                })
        
        # Arbitragem P2P-to-Spot e Spot-to-P2P
        if p2p_data['best_buy'] and p2p_data['best_sell']:
            for spot_exchange in spot_prices:
                # P2P Buy -> Spot Sell
                p2p_buy_price = p2p_data['best_buy']['price']
                spot_sell_price = spot_exchange['price_with_sell_fee']
                
                if spot_sell_price > p2p_buy_price:
                    max_amount = min(
                        p2p_data['best_buy']['liquidity'] / p2p_buy_price,
                        spot_exchange['liquidity'] / spot_sell_price,
                        5000  # Máximo de 5k USDT para P2P
                    )
                    
                    if max_amount >= 100:
                        gross_profit = (spot_sell_price - p2p_buy_price) * max_amount
                        additional_costs = max_amount * 0.005  # 0.5% custos P2P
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
                                'risk_score': 65,  # P2P tem maior risco
                                'execution_time_estimate': 900,  # 15 minutos
                                'liquidity': min(p2p_data['best_buy']['liquidity'], spot_exchange['liquidity'])
                            })
                
                # Spot Buy -> P2P Sell
                spot_buy_price = spot_exchange['price_with_buy_fee']
                p2p_sell_price = p2p_data['best_sell']['price']
                
                if p2p_sell_price > spot_buy_price:
                    max_amount = min(
                        spot_exchange['liquidity'] / spot_buy_price,
                        p2p_data['best_sell']['liquidity'] / p2p_sell_price,
                        5000
                    )
                    
                    if max_amount >= 100:
                        gross_profit = (p2p_sell_price - spot_buy_price) * max_amount
                        additional_costs = max_amount * 0.005
                        net_profit = gross_profit - additional_costs
                        
                        if net_profit >= min_profit:
                            profit_percentage = (net_profit / (spot_buy_price * max_amount)) * 100
                            
                            opportunities.append({
                                'type': 'spot_to_p2p',
                                'buy_platform': spot_exchange['exchange'],
                                'sell_platform': p2p_data['best_sell']['platform'],
                                'buy_price': spot_buy_price,
                                'sell_price': p2p_sell_price,
                                'optimal_amount': max_amount,
                                'profit_analysis': {
                                    'gross_profit': gross_profit,
                                    'net_profit': net_profit,
                                    'profit_percentage': profit_percentage,
                                    'profit_margin': (net_profit / gross_profit) * 100 if gross_profit > 0 else 0
                                },
                                'cost_breakdown': {
                                    'buy_cost': spot_buy_price * max_amount,
                                    'sell_revenue': p2p_sell_price * max_amount,
                                    'additional_costs': additional_costs,
                                    'total_cost': spot_buy_price * max_amount + additional_costs
                                },
                                'risk_score': 65,
                                'execution_time_estimate': 900,
                                'liquidity': min(spot_exchange['liquidity'], p2p_data['best_sell']['liquidity'])
                            })
        
        # Ordena por lucro líquido decrescente
        opportunities.sort(key=lambda x: x['profit_analysis']['net_profit'], reverse=True)
        
        return opportunities[:10]  # Retorna as 10 melhores oportunidades
    
    def _calculate_risk_score(self, buy_exchange: Dict, sell_exchange: Dict) -> int:
        """Calcula um score de risco para a oportunidade de arbitragem"""
        risk_score = 30  # Score base
        
        # Risco baseado na liquidez
        min_liquidity = min(buy_exchange['liquidity'], sell_exchange['liquidity'])
        if min_liquidity < 10000:
            risk_score += 20
        elif min_liquidity < 50000:
            risk_score += 10
        
        # Risco baseado no volume 24h
        min_volume = min(buy_exchange['volume_24h'], sell_exchange['volume_24h'])
        if min_volume < 100000:
            risk_score += 15
        elif min_volume < 500000:
            risk_score += 8
        
        # Risco baseado na diferença de preço (muito alta pode indicar problema)
        price_diff = abs(buy_exchange['price'] - sell_exchange['price']) / buy_exchange['price']
        if price_diff > 0.05:  # Mais de 5% de diferença
            risk_score += 25
        
        return min(risk_score, 100)

# Instância global do coletor
data_collector = RealDataCollector()

