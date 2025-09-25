from flask import Blueprint, jsonify, request
from src.data_collector_enhanced import data_collector

market_bp = Blueprint('market', __name__, url_prefix='/api')

@market_bp.route('/status')
def status():
    """Endpoint de status da API"""
    system_status = data_collector.get_system_status()
    return jsonify({
        'status': 'online',
        'message': 'Dashboard de Arbitragem USDT/BRL - Sistema Aprimorado com APIs de Terceiros',
        'last_update': data_collector.last_update.isoformat() if data_collector.last_update else None,
        'active_sources': system_status['system']['active_sources'],
        'total_sources': system_status['system']['total_sources'],
        'direct_exchanges': system_status['system']['direct_exchanges'],
        'third_party_sources': system_status['system']['third_party_sources'],
        'system_info': system_status
    })

@market_bp.route('/prices')
def get_prices():
    """Retorna os preços spot das exchanges"""
    min_liquidity = float(request.args.get('min_liquidity', 0))
    prices = data_collector.get_spot_prices(min_liquidity)
    return jsonify(prices)

@market_bp.route('/p2p/summary')
def get_p2p_summary():
    """Retorna um resumo dos dados P2P"""
    min_liquidity = float(request.args.get('min_liquidity', 0))
    p2p_data = data_collector.get_p2p_data(min_liquidity)
    return jsonify(p2p_data)

@market_bp.route('/arbitrage/opportunities')
def get_arbitrage_opportunities():
    """Retorna as oportunidades de arbitragem"""
    min_liquidity = float(request.args.get('min_liquidity', 0))
    min_profit = float(request.args.get('min_profit', 10))
    
    opportunities = data_collector.get_arbitrage_opportunities(min_liquidity, min_profit)
    
    return jsonify({
        'opportunities': opportunities,
        'count': len(opportunities),
        'last_update': data_collector.last_update.isoformat() if data_collector.last_update else None,
        'data_source': 'enhanced_multiple_sources_with_third_party'
    })

@market_bp.route('/system/health')
def get_system_health():
    """Retorna informações detalhadas de saúde do sistema"""
    return jsonify(data_collector.get_system_status())

