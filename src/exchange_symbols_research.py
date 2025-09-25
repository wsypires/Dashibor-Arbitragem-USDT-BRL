#!/usr/bin/env python3
"""
Script para investigar os símbolos corretos das exchanges para USDT/BRL
"""

import ccxt
import requests
import json
from typing import Dict, List

def test_binance_endpoints():
    """Testa diferentes endpoints da Binance"""
    print("=== TESTANDO BINANCE ===")
    
    # Endpoint principal
    try:
        exchange = ccxt.binance()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"Binance pares BRL: {brl_pairs}")
    except Exception as e:
        print(f"Erro Binance principal: {e}")
    
    # Endpoint de dados
    try:
        response = requests.get('https://data-api.binance.vision/api/v3/exchangeInfo', timeout=10)
        if response.status_code == 200:
            data = response.json()
            brl_symbols = [s['symbol'] for s in data['symbols'] if 'BRL' in s['symbol']]
            print(f"Binance data-api símbolos BRL: {brl_symbols}")
    except Exception as e:
        print(f"Erro Binance data-api: {e}")

def test_kucoin_symbols():
    """Testa símbolos da KuCoin"""
    print("\n=== TESTANDO KUCOIN ===")
    
    try:
        exchange = ccxt.kucoin()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"KuCoin pares BRL: {brl_pairs}")
        
        # Testa símbolo específico
        if 'USDT/BRL' in markets:
            print(f"USDT/BRL existe: {markets['USDT/BRL']}")
        if 'USDT-BRL' in markets:
            print(f"USDT-BRL existe: {markets['USDT-BRL']}")
            
    except Exception as e:
        print(f"Erro KuCoin: {e}")

def test_mexc_symbols():
    """Testa símbolos da MEXC"""
    print("\n=== TESTANDO MEXC ===")
    
    try:
        exchange = ccxt.mexc()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"MEXC pares BRL: {brl_pairs}")
        
        # Verifica se existe BRL/USDT (invertido)
        if 'BRL/USDT' in markets:
            print(f"BRL/USDT existe: {markets['BRL/USDT']}")
            
    except Exception as e:
        print(f"Erro MEXC: {e}")

def test_gateio_symbols():
    """Testa símbolos da Gate.io"""
    print("\n=== TESTANDO GATE.IO ===")
    
    try:
        exchange = ccxt.gateio()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"Gate.io pares BRL: {brl_pairs}")
        
    except Exception as e:
        print(f"Erro Gate.io: {e}")

def test_okx_symbols():
    """Testa símbolos da OKX"""
    print("\n=== TESTANDO OKX ===")
    
    try:
        exchange = ccxt.okx()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"OKX pares BRL: {brl_pairs}")
        
    except Exception as e:
        print(f"Erro OKX: {e}")

def test_bitget_symbols():
    """Testa símbolos da Bitget"""
    print("\n=== TESTANDO BITGET ===")
    
    try:
        exchange = ccxt.bitget()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"Bitget pares BRL: {brl_pairs}")
        
    except Exception as e:
        print(f"Erro Bitget: {e}")

def test_coinex_symbols():
    """Testa símbolos da CoinEx"""
    print("\n=== TESTANDO COINEX ===")
    
    try:
        exchange = ccxt.coinex()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"CoinEx pares BRL: {brl_pairs}")
        
    except Exception as e:
        print(f"Erro CoinEx: {e}")

def test_bingx_symbols():
    """Testa símbolos da BingX"""
    print("\n=== TESTANDO BINGX ===")
    
    try:
        exchange = ccxt.bingx()
        markets = exchange.load_markets()
        brl_pairs = [symbol for symbol in markets.keys() if 'BRL' in symbol]
        print(f"BingX pares BRL: {brl_pairs}")
        
    except Exception as e:
        print(f"Erro BingX: {e}")

def test_alternative_apis():
    """Testa APIs alternativas para preços"""
    print("\n=== TESTANDO APIs ALTERNATIVAS ===")
    
    # CoinGecko
    try:
        response = requests.get(
            'https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=brl',
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"CoinGecko USDT/BRL: {data}")
    except Exception as e:
        print(f"Erro CoinGecko: {e}")
    
    # CoinMarketCap (free tier)
    try:
        response = requests.get(
            'https://api.coinmarketcap.com/data-api/v3/cryptocurrency/market-pairs/latest?slug=tether&start=1&limit=100&category=spot&centerType=all&sort=cmc_rank_advanced',
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            # Procura por pares BRL
            if 'data' in data and 'marketPairs' in data['data']:
                brl_pairs = [pair for pair in data['data']['marketPairs'] 
                           if 'BRL' in pair.get('marketPair', '')]
                print(f"CoinMarketCap pares BRL: {len(brl_pairs)} encontrados")
                for pair in brl_pairs[:3]:  # Mostra os 3 primeiros
                    print(f"  - {pair.get('marketPair')} em {pair.get('exchangeName')}")
    except Exception as e:
        print(f"Erro CoinMarketCap: {e}")

if __name__ == "__main__":
    print("Investigando símbolos das exchanges para USDT/BRL...")
    
    test_binance_endpoints()
    test_kucoin_symbols()
    test_mexc_symbols()
    test_gateio_symbols()
    test_okx_symbols()
    test_bitget_symbols()
    test_coinex_symbols()
    test_bingx_symbols()
    test_alternative_apis()
    
    print("\n=== INVESTIGAÇÃO CONCLUÍDA ===")

