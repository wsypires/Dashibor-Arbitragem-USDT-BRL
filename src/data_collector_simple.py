import requests
import time
import threading
from datetime import datetime
from typing import Dict, List, Optional
import logging
import random

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleDataCollector:
    """Coletor de dados simplificado para demonstração"""
    
    def __init__(self):
        # Dados em cache
        self.spot_prices = []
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
        """Atualiza os preços spot das exchanges com dados simulados"""
        exchanges = ['Binance', 'OKX', 'KuCoin', 'Bitget', 'CoinEx', 'BingX', 'Gate.io', 'MEXC']
        spot_data = []
        
        base_price = 5.58  # Preço base do USDT/BRL
        
        for exchange in exchanges:
            try:
                # Simula variação de preço
                variation = random.uniform(-0.05, 0.05)  # Variação de ±5 centavos
                price = base_price + variation
                
                # Simula taxas de trading
                buy_fee = 0.001  # 0.1%
                sell_fee = 0.001  # 0.1%
                
                volume_24h = random.uniform(50000, 500000)
                liquidity = random.uniform(1000, 100000)
                change_24h = random.uniform(-2, 2)
                
                spot_data.append({
                    'exchange': exchange,
                    'price': price,
                    'price_with_buy_fee': price * (1 + buy_fee),
                    'price_with_sell_fee': price * (1 - sell_fee),
                    'volume_24h': volume_24h,
                    'liquidity': liquidity,
                    'timestamp': int(time.time() * 1000),
                    'change_24h': change_24h
                })
                
            except Exception as e:
                logger.warning(f"Erro ao simular dados de {exchange}: {e}")
        
        self.spot_prices = spot_data
    
    def _update_p2p_data(self):
        """Atualiza os dados P2P das exchanges com dados simulados"""
        p2p_exchanges = ['Binance P2P', 'OKX P2P', 'KuCoin P2P', 'Bitget P2P', 'Bybit P2P', 'Gate.io P2P', 'MEXC P2P']
        
        buy_offers = []
        sell_offers = []
        
        for exchange in p2p_exchanges:
            # Simula ofertas de compra (preços mais baixos)
            buy_price = random.uniform(5.50, 5.70)
            buy_offers.append({
                'platform': exchange,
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
                'platform': exchange,
                'price': sell_price,
                'liquidity': random.uniform(5000, 100000),
                'payment_methods': random.sample(['PIX', 'TED', 'DOC', 'Transferência'], 
                                               random.randint(1, 3)),
                'trader': f'Trader{random.randint(100, 999)}',
                'rating': random.uniform(95, 100),
                'completed_trades': random.randint(100, 5000)
            })
        
        # Encontra as melhores ofertas
        p2p_data = {
            'best_buy': None,
            'best_sell': None,
            'opportunities': []
        }
        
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
        """Identifica oportunidades de arbitragem simuladas"""
        opportunities = []
        spot_prices = self.get_spot_prices(min_liquidity)
        p2p_data = self.get_p2p_data(min_liquidity)
        
        if len(spot_prices) < 2:
            return opportunities
        
        # Simula algumas oportunidades de arbitragem
        for i in range(min(3, len(spot_prices) - 1)):
            buy_exchange = spot_prices[i]
            sell_exchange = spot_prices[i + 1]
            
            if sell_exchange['price'] > buy_exchange['price']:
                profit = (sell_exchange['price'] - buy_exchange['price']) * 1000  # Simula quantidade
                profit_percentage = (profit / (buy_exchange['price'] * 1000)) * 100
                
                if profit >= min_profit:
                    opportunities.append({
                        'type': 'spot_to_spot',
                        'buy_platform': buy_exchange['exchange'],
                        'sell_platform': sell_exchange['exchange'],
                        'buy_price': buy_exchange['price'],
                        'sell_price': sell_exchange['price'],
                        'optimal_amount': 1000,
                        'profit_analysis': {
                            'gross_profit': profit,
                            'net_profit': profit * 0.95,
                            'profit_percentage': profit_percentage,
                            'profit_margin': profit_percentage * 0.8
                        },
                        'cost_breakdown': {
                            'total_cost': buy_exchange['price'] * 1000 * 1.01
                        },
                        'risk_score': random.randint(20, 60),
                        'execution_time_estimate': 300,
                        'liquidity': min(buy_exchange['liquidity'], sell_exchange['liquidity'])
                    })
        
        return opportunities

# Instância global do coletor
data_collector = SimpleDataCollector()

