import time
import threading
from collections import defaultdict, deque
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    """Sistema de rate limiting para APIs das exchanges"""
    
    def __init__(self):
        self.request_history = defaultdict(deque)  # exchange -> deque of timestamps
        self.weight_history = defaultdict(deque)   # exchange -> deque of (timestamp, weight)
        self.last_request = defaultdict(float)     # exchange -> last request timestamp
        self.error_count = defaultdict(int)        # exchange -> consecutive errors
        self.circuit_breaker = defaultdict(dict)   # exchange -> {active: bool, until: timestamp}
        self.lock = threading.Lock()
    
    def can_make_request(self, exchange: str, weight: int = 1) -> bool:
        """Verifica se pode fazer uma request para a exchange"""
        with self.lock:
            from src.api_limits_config import get_exchange_config
            
            config = get_exchange_config(exchange)
            if not config:
                return True
            
            current_time = time.time()
            
            # Verifica circuit breaker
            if self._is_circuit_breaker_active(exchange, current_time):
                return False
            
            # Limpa histórico antigo
            self._cleanup_history(exchange, current_time)
            
            # Verifica limite por minuto
            requests_per_minute = config.get('requests_per_minute', 600)
            if len(self.request_history[exchange]) >= requests_per_minute:
                return False
            
            # Verifica limite de weight por minuto
            max_weight = config.get('max_weight_per_minute', 3000)
            current_weight = sum(w for _, w in self.weight_history[exchange])
            if current_weight + weight > max_weight:
                return False
            
            # Verifica limite por segundo
            requests_per_second = config.get('requests_per_second', 10)
            recent_requests = sum(1 for t in self.request_history[exchange] 
                                if current_time - t <= 1.0)
            if recent_requests >= requests_per_second:
                return False
            
            # Verifica intervalo mínimo entre requests
            last_req = self.last_request[exchange]
            min_interval = 60.0 / requests_per_minute
            if current_time - last_req < min_interval:
                return False
            
            return True
    
    def record_request(self, exchange: str, weight: int = 1, success: bool = True):
        """Registra uma request feita"""
        with self.lock:
            current_time = time.time()
            
            # Registra a request
            self.request_history[exchange].append(current_time)
            self.weight_history[exchange].append((current_time, weight))
            self.last_request[exchange] = current_time
            
            # Atualiza contador de erros
            if success:
                self.error_count[exchange] = 0
            else:
                self.error_count[exchange] += 1
                self._check_circuit_breaker(exchange, current_time)
    
    def wait_if_needed(self, exchange: str, weight: int = 1) -> float:
        """Espera o tempo necessário antes de fazer a request"""
        from src.api_limits_config import get_exchange_config
        
        config = get_exchange_config(exchange)
        if not config:
            return 0.0
        
        max_wait = 60.0  # Máximo de 1 minuto de espera
        wait_time = 0.0
        
        while not self.can_make_request(exchange, weight) and wait_time < max_wait:
            sleep_time = min(1.0, max_wait - wait_time)
            time.sleep(sleep_time)
            wait_time += sleep_time
        
        return wait_time
    
    def _cleanup_history(self, exchange: str, current_time: float):
        """Remove entradas antigas do histórico"""
        # Remove requests mais antigas que 1 minuto
        while (self.request_history[exchange] and 
               current_time - self.request_history[exchange][0] > 60):
            self.request_history[exchange].popleft()
        
        # Remove weights mais antigos que 1 minuto
        while (self.weight_history[exchange] and 
               current_time - self.weight_history[exchange][0][0] > 60):
            self.weight_history[exchange].popleft()
    
    def _is_circuit_breaker_active(self, exchange: str, current_time: float) -> bool:
        """Verifica se o circuit breaker está ativo"""
        cb = self.circuit_breaker[exchange]
        if not cb.get('active', False):
            return False
        
        if current_time >= cb.get('until', 0):
            # Circuit breaker expirou
            cb['active'] = False
            self.error_count[exchange] = 0
            logger.info(f"Circuit breaker para {exchange} foi desativado")
            return False
        
        return True
    
    def _check_circuit_breaker(self, exchange: str, current_time: float):
        """Verifica se deve ativar o circuit breaker"""
        from src.api_limits_config import ERROR_CONFIG
        
        threshold = ERROR_CONFIG['circuit_breaker_threshold']
        timeout = ERROR_CONFIG['circuit_breaker_timeout']
        
        if self.error_count[exchange] >= threshold:
            self.circuit_breaker[exchange] = {
                'active': True,
                'until': current_time + timeout
            }
            logger.warning(f"Circuit breaker ativado para {exchange} por {timeout}s")
    
    def get_status(self, exchange: str) -> Dict:
        """Retorna o status atual do rate limiter para uma exchange"""
        with self.lock:
            from src.api_limits_config import get_exchange_config
            
            config = get_exchange_config(exchange)
            current_time = time.time()
            
            # Limpa histórico
            self._cleanup_history(exchange, current_time)
            
            # Calcula estatísticas
            requests_last_minute = len(self.request_history[exchange])
            weight_last_minute = sum(w for _, w in self.weight_history[exchange])
            requests_last_second = sum(1 for t in self.request_history[exchange] 
                                     if current_time - t <= 1.0)
            
            return {
                'exchange': exchange,
                'requests_last_minute': requests_last_minute,
                'requests_limit_minute': config.get('requests_per_minute', 600),
                'weight_last_minute': weight_last_minute,
                'weight_limit_minute': config.get('max_weight_per_minute', 3000),
                'requests_last_second': requests_last_second,
                'requests_limit_second': config.get('requests_per_second', 10),
                'consecutive_errors': self.error_count[exchange],
                'circuit_breaker_active': self._is_circuit_breaker_active(exchange, current_time),
                'last_request': self.last_request[exchange],
                'can_make_request': self.can_make_request(exchange)
            }
    
    def reset_exchange(self, exchange: str):
        """Reseta o estado de uma exchange"""
        with self.lock:
            self.request_history[exchange].clear()
            self.weight_history[exchange].clear()
            self.error_count[exchange] = 0
            self.circuit_breaker[exchange] = {'active': False, 'until': 0}
            logger.info(f"Rate limiter resetado para {exchange}")

class ExchangeHealthMonitor:
    """Monitor de saúde das exchanges"""
    
    def __init__(self, rate_limiter: RateLimiter):
        self.rate_limiter = rate_limiter
        self.health_status = defaultdict(dict)
        self.lock = threading.Lock()
    
    def update_health(self, exchange: str, success: bool, response_time: float = 0):
        """Atualiza o status de saúde de uma exchange"""
        with self.lock:
            current_time = time.time()
            
            if exchange not in self.health_status:
                self.health_status[exchange] = {
                    'success_count': 0,
                    'error_count': 0,
                    'total_requests': 0,
                    'avg_response_time': 0,
                    'last_success': 0,
                    'last_error': 0,
                    'status': 'unknown'
                }
            
            health = self.health_status[exchange]
            health['total_requests'] += 1
            
            if success:
                health['success_count'] += 1
                health['last_success'] = current_time
                # Atualiza média de tempo de resposta
                if health['avg_response_time'] == 0:
                    health['avg_response_time'] = response_time
                else:
                    health['avg_response_time'] = (health['avg_response_time'] * 0.9 + response_time * 0.1)
            else:
                health['error_count'] += 1
                health['last_error'] = current_time
            
            # Calcula taxa de sucesso
            success_rate = health['success_count'] / health['total_requests']
            
            # Determina status
            if success_rate >= 0.95:
                health['status'] = 'healthy'
            elif success_rate >= 0.8:
                health['status'] = 'degraded'
            else:
                health['status'] = 'unhealthy'
    
    def get_health_status(self, exchange: str) -> Dict:
        """Retorna o status de saúde de uma exchange"""
        with self.lock:
            if exchange not in self.health_status:
                return {'status': 'unknown', 'success_rate': 0}
            
            health = self.health_status[exchange]
            success_rate = (health['success_count'] / health['total_requests'] 
                          if health['total_requests'] > 0 else 0)
            
            return {
                'exchange': exchange,
                'status': health['status'],
                'success_rate': success_rate,
                'total_requests': health['total_requests'],
                'success_count': health['success_count'],
                'error_count': health['error_count'],
                'avg_response_time': health['avg_response_time'],
                'last_success': health['last_success'],
                'last_error': health['last_error']
            }
    
    def get_best_exchanges(self, min_success_rate: float = 0.8) -> list:
        """Retorna lista de exchanges ordenadas por saúde"""
        exchanges = []
        
        for exchange in self.health_status:
            health = self.get_health_status(exchange)
            if health['success_rate'] >= min_success_rate:
                exchanges.append((exchange, health['success_rate'], health['avg_response_time']))
        
        # Ordena por taxa de sucesso (desc) e tempo de resposta (asc)
        exchanges.sort(key=lambda x: (-x[1], x[2]))
        
        return [ex[0] for ex in exchanges]

# Instâncias globais
rate_limiter = RateLimiter()
health_monitor = ExchangeHealthMonitor(rate_limiter)

