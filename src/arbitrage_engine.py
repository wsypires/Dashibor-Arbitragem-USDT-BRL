import math
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class ArbitrageEngine:
    """Motor de arbitragem inteligente que considera todas as taxas e riscos"""
    
    def __init__(self):
        # Configurações de taxas por exchange (valores aproximados)
        self.exchange_fees = {
            'binance': {'maker': 0.001, 'taker': 0.001, 'withdrawal': 1.0},
            'okx': {'maker': 0.0008, 'taker': 0.001, 'withdrawal': 1.0},
            'kucoin': {'maker': 0.001, 'taker': 0.001, 'withdrawal': 1.0},
            'bitget': {'maker': 0.001, 'taker': 0.001, 'withdrawal': 1.0},
            'coinex': {'maker': 0.002, 'taker': 0.002, 'withdrawal': 1.0},
            'bingx': {'maker': 0.001, 'taker': 0.001, 'withdrawal': 1.0},
            'gate': {'maker': 0.002, 'taker': 0.002, 'withdrawal': 1.0},
            'mexc': {'maker': 0.002, 'taker': 0.002, 'withdrawal': 1.0}
        }
        
        # Configurações de P2P
        self.p2p_fees = {
            'spread_cost': 0.005,  # 0.5% de custo de spread típico
            'time_risk': 0.002,    # 0.2% de risco de tempo
            'counterparty_risk': 0.003  # 0.3% de risco de contraparte
        }
        
        # Custos operacionais
        self.operational_costs = {
            'network_fees': 0.50,      # Taxa de rede em BRL
            'slippage': 0.001,         # 0.1% de slippage médio
            'price_impact': 0.0005,    # 0.05% de impacto no preço
            'execution_delay': 0.0002  # 0.02% de custo por delay de execução
        }
    
    def calculate_spot_arbitrage(self, buy_data: Dict, sell_data: Dict, amount: float) -> Dict:
        """Calcula arbitragem spot-to-spot com todas as taxas"""
        
        buy_exchange = buy_data['exchange'].lower()
        sell_exchange = sell_data['exchange'].lower()
        
        # Preços base
        buy_price = buy_data['price']
        sell_price = sell_data['price']
        
        # Taxas das exchanges
        buy_fee_rate = self.exchange_fees.get(buy_exchange, {}).get('taker', 0.001)
        sell_fee_rate = self.exchange_fees.get(sell_exchange, {}).get('taker', 0.001)
        withdrawal_fee = self.exchange_fees.get(buy_exchange, {}).get('withdrawal', 1.0)
        
        # Cálculo dos custos
        buy_cost = amount * buy_price * (1 + buy_fee_rate)
        sell_revenue = amount * sell_price * (1 - sell_fee_rate)
        
        # Custos operacionais
        network_cost = self.operational_costs['network_fees']
        slippage_cost = amount * buy_price * self.operational_costs['slippage']
        price_impact_cost = amount * sell_price * self.operational_costs['price_impact']
        execution_delay_cost = amount * buy_price * self.operational_costs['execution_delay']
        
        # Custo total
        total_cost = buy_cost + withdrawal_fee + network_cost + slippage_cost + price_impact_cost + execution_delay_cost
        
        # Lucro líquido
        gross_profit = sell_revenue - buy_cost
        net_profit = sell_revenue - total_cost
        
        # ROI e métricas
        roi = (net_profit / total_cost) * 100 if total_cost > 0 else 0
        profit_margin = (net_profit / sell_revenue) * 100 if sell_revenue > 0 else 0
        
        return {
            'type': 'spot_to_spot',
            'buy_exchange': buy_data['exchange'],
            'sell_exchange': sell_data['exchange'],
            'amount': amount,
            'buy_price': buy_price,
            'sell_price': sell_price,
            'costs': {
                'buy_cost': buy_cost,
                'buy_fee': amount * buy_price * buy_fee_rate,
                'sell_fee': amount * sell_price * sell_fee_rate,
                'withdrawal_fee': withdrawal_fee,
                'network_fee': network_cost,
                'slippage': slippage_cost,
                'price_impact': price_impact_cost,
                'execution_delay': execution_delay_cost,
                'total_cost': total_cost
            },
            'revenue': {
                'gross_revenue': sell_revenue,
                'net_revenue': sell_revenue - (amount * sell_price * sell_fee_rate)
            },
            'profit': {
                'gross_profit': gross_profit,
                'net_profit': net_profit,
                'roi': roi,
                'profit_margin': profit_margin
            },
            'execution_time': self._estimate_execution_time('spot_to_spot'),
            'risk_score': self._calculate_risk_score(buy_data, sell_data, 'spot_to_spot')
        }
    
    def calculate_p2p_arbitrage(self, p2p_data: Dict, spot_data: Dict, amount: float, direction: str) -> Dict:
        """Calcula arbitragem P2P-to-Spot ou Spot-to-P2P"""
        
        if direction == 'p2p_to_spot':
            buy_price = p2p_data['price']
            sell_price = spot_data['price']
            buy_platform = p2p_data['platform']
            sell_platform = spot_data['exchange']
        else:  # spot_to_p2p
            buy_price = spot_data['price']
            sell_price = p2p_data['price']
            buy_platform = spot_data['exchange']
            sell_platform = p2p_data['platform']
        
        # Taxas específicas
        if direction == 'p2p_to_spot':
            # P2P buy costs
            p2p_spread_cost = amount * buy_price * self.p2p_fees['spread_cost']
            p2p_time_risk = amount * buy_price * self.p2p_fees['time_risk']
            p2p_counterparty_risk = amount * buy_price * self.p2p_fees['counterparty_risk']
            
            # Spot sell costs
            spot_exchange = spot_data['exchange'].lower()
            sell_fee_rate = self.exchange_fees.get(spot_exchange, {}).get('taker', 0.001)
            spot_sell_fee = amount * sell_price * sell_fee_rate
            
            buy_cost = amount * buy_price + p2p_spread_cost + p2p_time_risk + p2p_counterparty_risk
            sell_revenue = amount * sell_price - spot_sell_fee
            
        else:  # spot_to_p2p
            # Spot buy costs
            spot_exchange = spot_data['exchange'].lower()
            buy_fee_rate = self.exchange_fees.get(spot_exchange, {}).get('taker', 0.001)
            spot_buy_fee = amount * buy_price * buy_fee_rate
            
            # P2P sell benefits (menos custos)
            p2p_spread_benefit = amount * sell_price * self.p2p_fees['spread_cost'] * 0.5  # Parcial
            p2p_time_risk = amount * sell_price * self.p2p_fees['time_risk']
            p2p_counterparty_risk = amount * sell_price * self.p2p_fees['counterparty_risk']
            
            buy_cost = amount * buy_price + spot_buy_fee
            sell_revenue = amount * sell_price - p2p_time_risk - p2p_counterparty_risk + p2p_spread_benefit
        
        # Custos operacionais adicionais para P2P
        additional_network_cost = self.operational_costs['network_fees'] * 2  # Dobrado para P2P
        additional_execution_delay = amount * buy_price * self.operational_costs['execution_delay'] * 3  # Triplicado
        
        total_cost = buy_cost + additional_network_cost + additional_execution_delay
        
        # Lucro líquido
        gross_profit = sell_revenue - buy_cost
        net_profit = sell_revenue - total_cost
        
        # ROI e métricas
        roi = (net_profit / total_cost) * 100 if total_cost > 0 else 0
        profit_margin = (net_profit / sell_revenue) * 100 if sell_revenue > 0 else 0
        
        return {
            'type': direction,
            'buy_platform': buy_platform,
            'sell_platform': sell_platform,
            'amount': amount,
            'buy_price': buy_price,
            'sell_price': sell_price,
            'costs': {
                'buy_cost': buy_cost,
                'additional_network_cost': additional_network_cost,
                'execution_delay': additional_execution_delay,
                'total_cost': total_cost
            },
            'revenue': {
                'gross_revenue': sell_revenue,
                'net_revenue': sell_revenue
            },
            'profit': {
                'gross_profit': gross_profit,
                'net_profit': net_profit,
                'roi': roi,
                'profit_margin': profit_margin
            },
            'execution_time': self._estimate_execution_time(direction),
            'risk_score': self._calculate_risk_score(p2p_data, spot_data, direction)
        }
    
    def optimize_amount(self, opportunity: Dict, max_amount: float = 10000) -> float:
        """Otimiza a quantidade para maximizar o lucro considerando liquidez e impacto no preço"""
        
        # Fatores que afetam a quantidade ótima
        available_liquidity = min(
            opportunity.get('buy_liquidity', max_amount),
            opportunity.get('sell_liquidity', max_amount)
        )
        
        # Limita pela liquidez disponível
        max_feasible = min(max_amount, available_liquidity * 0.8)  # 80% da liquidez
        
        # Considera o impacto no preço
        price_impact_threshold = 0.002  # 0.2% de impacto máximo aceitável
        
        # Quantidade que mantém o impacto no preço baixo
        price_impact_limit = max_feasible
        if opportunity.get('volume_24h', 0) > 0:
            # Estima que usar mais de 1% do volume diário causa impacto significativo
            volume_limit = opportunity['volume_24h'] * 0.01
            price_impact_limit = min(max_feasible, volume_limit)
        
        # Considera o ROI mínimo
        min_roi = 2.0  # 2% ROI mínimo
        
        # Testa diferentes quantidades para encontrar a ótima
        best_amount = 1000  # Quantidade padrão
        best_roi = 0
        
        test_amounts = [500, 1000, 2000, 5000, min(10000, price_impact_limit)]
        
        for amount in test_amounts:
            if amount > price_impact_limit:
                continue
            
            # Simula o cálculo de ROI para esta quantidade
            estimated_roi = self._estimate_roi(opportunity, amount)
            
            if estimated_roi > best_roi and estimated_roi >= min_roi:
                best_roi = estimated_roi
                best_amount = amount
        
        return min(best_amount, price_impact_limit)
    
    def _estimate_roi(self, opportunity: Dict, amount: float) -> float:
        """Estima o ROI para uma quantidade específica"""
        
        # Simplificação: assume que o ROI diminui com o aumento da quantidade
        # devido ao impacto no preço e custos fixos
        
        base_profit_rate = 0.01  # 1% de lucro base
        
        # Ajusta baseado no tipo de arbitragem
        if opportunity.get('type') == 'spot_to_spot':
            profit_rate = base_profit_rate * 0.8  # Menor margem para spot
        else:
            profit_rate = base_profit_rate * 1.2  # Maior margem para P2P
        
        # Considera custos fixos
        fixed_costs = 5.0  # R$ 5 de custos fixos
        variable_costs = amount * 0.003  # 0.3% de custos variáveis
        
        gross_profit = amount * profit_rate
        net_profit = gross_profit - fixed_costs - variable_costs
        
        roi = (net_profit / (amount + fixed_costs + variable_costs)) * 100
        
        return max(0, roi)
    
    def _estimate_execution_time(self, arbitrage_type: str) -> int:
        """Estima o tempo de execução em segundos"""
        
        base_times = {
            'spot_to_spot': 300,    # 5 minutos
            'p2p_to_spot': 900,     # 15 minutos
            'spot_to_p2p': 1200     # 20 minutos
        }
        
        return base_times.get(arbitrage_type, 600)
    
    def _calculate_risk_score(self, buy_data: Dict, sell_data: Dict, arbitrage_type: str) -> int:
        """Calcula score de risco (0-100, onde 0 é menor risco)"""
        
        base_risk = {
            'spot_to_spot': 25,
            'p2p_to_spot': 55,
            'spot_to_p2p': 60
        }.get(arbitrage_type, 50)
        
        # Ajustes baseados em liquidez
        buy_liquidity = buy_data.get('liquidity', 10000)
        sell_liquidity = sell_data.get('liquidity', 10000)
        
        min_liquidity = min(buy_liquidity, sell_liquidity)
        
        if min_liquidity < 1000:
            base_risk += 20
        elif min_liquidity < 5000:
            base_risk += 10
        elif min_liquidity > 50000:
            base_risk -= 10
        
        # Ajustes baseados em volume
        if arbitrage_type == 'spot_to_spot':
            buy_volume = buy_data.get('volume_24h', 100000)
            sell_volume = sell_data.get('volume_24h', 100000)
            
            min_volume = min(buy_volume, sell_volume)
            
            if min_volume < 50000:
                base_risk += 15
            elif min_volume > 500000:
                base_risk -= 5
        
        # Ajustes para P2P
        if 'p2p' in arbitrage_type:
            # Considera rating do trader P2P
            if 'rating' in buy_data:
                rating = buy_data.get('rating', 95)
                if rating < 95:
                    base_risk += 10
                elif rating > 99:
                    base_risk -= 5
            
            if 'rating' in sell_data:
                rating = sell_data.get('rating', 95)
                if rating < 95:
                    base_risk += 10
                elif rating > 99:
                    base_risk -= 5
        
        return max(0, min(100, base_risk))
    
    def filter_opportunities(self, opportunities: List[Dict], filters: Dict) -> List[Dict]:
        """Filtra oportunidades baseado em critérios específicos"""
        
        filtered = []
        
        min_profit = filters.get('min_profit', 0)
        max_risk = filters.get('max_risk', 100)
        min_roi = filters.get('min_roi', 0)
        max_execution_time = filters.get('max_execution_time', 3600)  # 1 hora
        
        for opp in opportunities:
            profit = opp.get('profit', {})
            
            # Filtros de lucro
            if profit.get('net_profit', 0) < min_profit:
                continue
            
            if profit.get('roi', 0) < min_roi:
                continue
            
            # Filtros de risco
            if opp.get('risk_score', 100) > max_risk:
                continue
            
            # Filtros de tempo
            if opp.get('execution_time', 0) > max_execution_time:
                continue
            
            filtered.append(opp)
        
        # Ordena por score combinado (lucro/risco)
        def calculate_score(opp):
            profit = opp.get('profit', {}).get('net_profit', 0)
            risk = opp.get('risk_score', 100)
            roi = opp.get('profit', {}).get('roi', 0)
            
            # Score combinado: favorece alto lucro, baixo risco, alto ROI
            score = (profit * roi) / (risk + 1)
            return score
        
        filtered.sort(key=calculate_score, reverse=True)
        
        return filtered

# Instância global do motor de arbitragem
arbitrage_engine = ArbitrageEngine()

