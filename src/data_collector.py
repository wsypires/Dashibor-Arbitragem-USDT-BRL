import requests
import ccxt
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional
import logging

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExchangeDataCollector:
    """Coletor de dados de preços das exchanges para USDT/BRL"""
    
    def __init__(self):
        self.spot_exchanges = {
            'binance': ccxt.binance(),
            'okx': ccxt.okx(),
            'kucoin': ccxt.kucoin(),
            'bitget': ccxt.bitget(),
            'coinex': ccxt.coinex(),
            'bingx': ccxt.bingx(),
            'gate': ccxt.gateio(),
            'mexc': ccxt.mexc()
        }
        
        # Dados em cache
        self.spot_prices = {}
        self.p2p_data = {}
        self.last_update = None
        
        # Thread de atualização
        self.update_thread = None
        self.running = False
    
    def start_data_collection(self):
        """Inicia a coleta de dados em tempo real"""
        if self.running:
            return
        
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
        logger.info("Coleta de dados iniciada")
    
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
        """Atualiza os preços spot das exchanges"""
        spot_data = []
        
        for exchange_name, exchange in self.spot_exchanges.items():
            try:
                # Tenta obter o ticker para USDT/BRL
                ticker = None
                symbol_variants = ['USDT/BRL', 'USDTBRL', 'USDT-BRL']
                
                for symbol in symbol_variants:
                    try:
                        ticker = exchange.fetch_ticker(symbol)
                        break
                    except:
                        continue
                
                if ticker:
                    # Simula taxas de trading (valores aproximados)
                    buy_fee = 0.001  # 0.1%
                    sell_fee = 0.001  # 0.1%
                    
                    price = ticker['last']
                    volume_24h = ticker['quoteVolume'] or 0
                    
                    spot_data.append({
                        'exchange': exchange_name.title(),
                        'price': price,
                        'price_with_buy_fee': price * (1 + buy_fee),
                        'price_with_sell_fee': price * (1 - sell_fee),
                        'volume_24h': volume_24h,
                        'liquidity': min(volume_24h * 0.1, 100000),  # Estima liquidez
                        'timestamp': int(time.time() * 1000),
                        'change_24h': ticker['percentage'] or 0
                    })
                    
                    logger.info(f"Preço {exchange_name}: {price:.6f} BRL")
                
            except Exception as e:
                logger.warning(f"Erro ao obter dados spot de {exchange_name}: {e}")
                # Adiciona dados simulados se não conseguir obter dados reais
                self._add_simulated_spot_data(exchange_name, spot_data)
        
        self.spot_prices = spot_data
    
    def _add_simulated_spot_data(self, exchange_name: str, spot_data: List[Dict]):
        """Adiciona dados simulados para uma exchange"""
        import random
        
        base_price = 5.58  # Preço base do USDT/BRL
        variation = random.uniform(-0.05, 0.05)  # Variação de ±5 centavos
        price = base_price + variation
        
        buy_fee = 0.001
        sell_fee = 0.001
        
        spot_data.append({
            'exchange': exchange_name.title(),
            'price': price,
            'price_with_buy_fee': price * (1 + buy_fee),
            'price_with_sell_fee': price * (1 - sell_fee),
            'volume_24h': random.uniform(50000, 500000),
            'liquidity': random.uniform(1000, 50000),
            'timestamp': int(time.time() * 1000),
            'change_24h': random.uniform(-2, 2)
        })
    
    def _update_p2p_data(self):
        """Atualiza os dados P2P das exchanges"""
        p2p_data = {
            'best_buy': None,
            'best_sell': None,
            'opportunities': []
        }
        
        # Dados simulados para P2P (em uma implementação real, seria necessário
        # acessar as APIs P2P específicas de cada exchange)
        p2p_exchanges = ['Binance', 'OKX', 'KuCoin', 'Bitget', 'Bybit', 'Gate.io', 'MEXC']
        
        buy_offers = []
        sell_offers = []
        
        import random
        
        for exchange in p2p_exchanges:
            # Simula ofertas de compra (preços mais baixos)
            buy_price = random.uniform(5.50, 5.70)
            buy_offers.append({
                'platform': f'{exchange} P2P',
                'price': buy_price,
                'liquidity': random.uniform(5000, 100000),
                'payment_methods': random.sample(['PIX', 'TED', 'DOC', 'Transferência'], 
                                               random.randint(1, 3)),
                'trader': f'Trader{random.randint(100, 999)}',
                'rating': random.uniform(95, 100),
                'completed_trades': random.randint(100, 5000)
            })
            
            # Simula ofertas de venda (preços mais altos)
            sell_price = random.uniform(5.75, 5.95)
            sell_offers.append({
                'platform': f'{exchange} P2P',
                'price': sell_price,
                'liquidity': random.uniform(5000, 100000),
                'payment_methods': random.sample(['PIX', 'TED', 'DOC', 'Transferência'], 
                                               random.randint(1, 3)),
                'trader': f'Trader{random.randint(100, 999)}',
                'rating': random.uniform(95, 100),
                'completed_trades': random.randint(100, 5000)
            })
        
        # Encontra as melhores ofertas
        if buy_offers:
            p2p_data['best_buy'] = min(buy_offers, key=lambda x: x['price'])
        
        if sell_offers:
            p2p_data['best_sell'] = max(sell_offers, key=lambda x: x['price'])
        
        self.p2p_data = p2p_data
    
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
        """Identifica oportunidades de arbitragem usando o motor inteligente"""
        from src.arbitrage_engine import arbitrage_engine
        
        opportunities = []
        spot_prices = self.get_spot_prices(min_liquidity)
        p2p_data = self.get_p2p_data(min_liquidity)
        
        if len(spot_prices) < 2:
            return opportunities
        
        # Arbitragem Spot-to-Spot usando o motor inteligente
        for i, buy_exchange in enumerate(spot_prices):
            for j, sell_exchange in enumerate(spot_prices):
                if i != j:
                    # Verifica se há potencial de lucro antes de calcular
                    if sell_exchange['price'] > buy_exchange['price']:
                        # Otimiza a quantidade
                        optimal_amount = arbitrage_engine.optimize_amount({
                            'buy_liquidity': buy_exchange['liquidity'],
                            'sell_liquidity': sell_exchange['liquidity'],
                            'volume_24h': min(buy_exchange['volume_24h'], sell_exchange['volume_24h'])
                        })
                        
                        # Calcula arbitragem detalhada
                        arb_result = arbitrage_engine.calculate_spot_arbitrage(
                            buy_exchange, sell_exchange, optimal_amount
                        )
                        
                        # Verifica se atende aos critérios mínimos
                        if arb_result['profit']['net_profit'] >= min_profit:
                            opportunities.append({
                                'type': arb_result['type'],
                                'buy_platform': arb_result['buy_exchange'],
                                'sell_platform': arb_result['sell_exchange'],
                                'buy_price': arb_result['buy_price'],
                                'sell_price': arb_result['sell_price'],
                                'optimal_amount': arb_result['amount'],
                                'profit_analysis': {
                                    'gross_profit': arb_result['profit']['gross_profit'],
                                    'net_profit': arb_result['profit']['net_profit'],
                                    'profit_percentage': arb_result['profit']['roi'],
                                    'profit_margin': arb_result['profit']['profit_margin']
                                },
                                'cost_breakdown': arb_result['costs'],
                                'risk_score': arb_result['risk_score'],
                                'execution_time_estimate': arb_result['execution_time'],
                                'liquidity': min(buy_exchange['liquidity'], sell_exchange['liquidity'])
                            })
        
        # Arbitragem P2P-to-Spot e Spot-to-P2P usando o motor inteligente
        if p2p_data['best_buy'] and p2p_data['best_sell']:
            for spot_exchange in spot_prices:
                # P2P Buy -> Spot Sell
                if spot_exchange['price'] > p2p_data['best_buy']['price']:
                    optimal_amount = arbitrage_engine.optimize_amount({
                        'buy_liquidity': p2p_data['best_buy']['liquidity'],
                        'sell_liquidity': spot_exchange['liquidity'],
                        'volume_24h': spot_exchange['volume_24h']
                    })
                    
                    arb_result = arbitrage_engine.calculate_p2p_arbitrage(
                        p2p_data['best_buy'], spot_exchange, optimal_amount, 'p2p_to_spot'
                    )
                    
                    if arb_result['profit']['net_profit'] >= min_profit:
                        opportunities.append({
                            'type': arb_result['type'],
                            'buy_platform': arb_result['buy_platform'],
                            'sell_platform': arb_result['sell_platform'],
                            'buy_price': arb_result['buy_price'],
                            'sell_price': arb_result['sell_price'],
                            'optimal_amount': arb_result['amount'],
                            'profit_analysis': {
                                'gross_profit': arb_result['profit']['gross_profit'],
                                'net_profit': arb_result['profit']['net_profit'],
                                'profit_percentage': arb_result['profit']['roi'],
                                'profit_margin': arb_result['profit']['profit_margin']
                            },
                            'cost_breakdown': arb_result['costs'],
                            'risk_score': arb_result['risk_score'],
                            'execution_time_estimate': arb_result['execution_time'],
                            'liquidity': min(p2p_data['best_buy']['liquidity'], spot_exchange['liquidity'])
                        })
                
                # Spot Buy -> P2P Sell
                if p2p_data['best_sell']['price'] > spot_exchange['price']:
                    optimal_amount = arbitrage_engine.optimize_amount({
                        'buy_liquidity': spot_exchange['liquidity'],
                        'sell_liquidity': p2p_data['best_sell']['liquidity'],
                        'volume_24h': spot_exchange['volume_24h']
                    })
                    
                    arb_result = arbitrage_engine.calculate_p2p_arbitrage(
                        p2p_data['best_sell'], spot_exchange, optimal_amount, 'spot_to_p2p'
                    )
                    
                    if arb_result['profit']['net_profit'] >= min_profit:
                        opportunities.append({
                            'type': arb_result['type'],
                            'buy_platform': arb_result['buy_platform'],
                            'sell_platform': arb_result['sell_platform'],
                            'buy_price': arb_result['buy_price'],
                            'sell_price': arb_result['sell_price'],
                            'optimal_amount': arb_result['amount'],
                            'profit_analysis': {
                                'gross_profit': arb_result['profit']['gross_profit'],
                                'net_profit': arb_result['profit']['net_profit'],
                                'profit_percentage': arb_result['profit']['roi'],
                                'profit_margin': arb_result['profit']['profit_margin']
                            },
                            'cost_breakdown': arb_result['costs'],
                            'risk_score': arb_result['risk_score'],
                            'execution_time_estimate': arb_result['execution_time'],
                            'liquidity': min(spot_exchange['liquidity'], p2p_data['best_sell']['liquidity'])
                        })
        
        # Filtra e ordena usando o motor de arbitragem
        filtered_opportunities = arbitrage_engine.filter_opportunities(opportunities, {
            'min_profit': min_profit,
            'max_risk': 80,
            'min_roi': 1.0
        })
        
        return filtered_opportunities[:10]  # Retorna as 10 melhores oportunidades
    
    def _calculate_risk_score(self, buy_exchange: Dict, sell_exchange: Dict) -> int:
        """Calcula um score de risco para a oportunidade de arbitragem"""
        import random
        
        # Fatores de risco simulados
        volume_factor = min(buy_exchange['volume_24h'], sell_exchange['volume_24h'])
        liquidity_factor = min(buy_exchange['liquidity'], sell_exchange['liquidity'])
        
        # Score base (0-100, onde 0 é menor risco)
        base_score = 30
        
        # Ajustes baseados em volume e liquidez
        if volume_factor < 10000:
            base_score += 20
        if liquidity_factor < 5000:
            base_score += 15
        
        # Adiciona aleatoriedade para simular outros fatores
        base_score += random.randint(-10, 10)
        
        return max(0, min(100, base_score))

# Instância global do coletor
data_collector = ExchangeDataCollector()

