# Configuração de Proxies (Simulado para demonstração)
# Em um ambiente de produção real, aqui estariam as credenciais e lista de proxies rotativos.

PROXIES = {
    "http": "http://user:pass@your_proxy_ip:port",
    "https": "http://user:pass@your_proxy_ip:port",
}

# Para fins de demonstração no sandbox, vamos usar um proxy placeholder.
# Em um ambiente real, você usaria um serviço de proxy residencial ou datacenter.
# Como não podemos configurar um proxy real no sandbox, esta é uma simulação.

# Exemplo de como seria um proxy real (não funcional aqui):
# PROXIES = {
#     "http": "http://br.proxy.example.com:8080",
#     "https": "http://br.proxy.example.com:8080",
# }

# Flag para ativar/desativar o uso de proxy no coletor de dados
USE_PROXY = False

# Lista de IPs de saída para simular diferentes localidades (apenas para explicação)
SIMULATED_IPS = [
    "187.1.2.3", # Brasil
    "54.3.2.1",  # EUA
    "92.8.7.6"   # Europa
]

# Função para obter um IP simulado (para fins de explicação)
def get_simulated_ip():
    import random
    return random.choice(SIMULATED_IPS)


