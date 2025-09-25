# Dashboard de Arbitragem USDT/BRL

Este projeto consiste em um dashboard de arbitragem para o par USDT/BRL, coletando dados em tempo real de diversas exchanges (Spot e P2P) e identificando oportunidades de arbitragem.

## Pré-requisitos

Para executar este projeto localmente, você precisará ter instalado:

*   **Python 3.8+** (Recomendado Python 3.11)
*   **pip** (gerenciador de pacotes do Python)

## Configuração e Execução

Siga os passos abaixo para configurar e executar o backend do dashboard:

1.  **Navegue até o diretório do projeto:**

    ```bash
    cd /home/ubuntu/dashboard/crypto-arbitrage-backend
    ```

2.  **Crie e ative um ambiente virtual (recomendado):**

    ```bash
    python3 -m venv venv
    source venv/bin/activate  # No Linux/macOS
    # venv\Scripts\activate    # No Windows
    ```

3.  **Instale as dependências do projeto:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Execute o aplicativo Flask (backend):**

    ```bash
    python src/main.py
    ```

    O servidor Flask será iniciado e estará acessível em `http://127.0.0.1:5000` (ou `http://localhost:5000`).

    *Nota: O console exibirá logs da coleta de dados e do funcionamento do servidor.*

## Acessando o Dashboard

Após iniciar o servidor Flask, abra seu navegador de internet e acesse:

```
http://localhost:5000
```

O dashboard carregará e começará a exibir os preços em tempo real e as oportunidades de arbitragem.

## Estrutura do Projeto

*   `src/main.py`: Ponto de entrada do aplicativo Flask.
*   `src/routes/market_data.py`: Define as rotas da API para dados de mercado (preços Spot, P2P, oportunidades de arbitragem).
*   `src/data_collector_enhanced.py`: Módulo principal de coleta de dados, integrando APIs diretas de exchanges e APIs de terceiros para contornar bloqueios geográficos.
*   `src/third_party_apis.py`: Contém a lógica para coletar dados de APIs de terceiros (CoinMarketCap, CryptoCompare, etc.) para exchanges como Binance, Bybit e NovaDAX.
*   `src/rate_limiter.py`: Implementa um sistema de controle de rate limiting para evitar bloqueios das APIs das exchanges.
*   `src/fixed_symbol_mapping.py`: Mapeamento de símbolos e configurações específicas para cada exchange.
*   `src/static/index.html`: O frontend do dashboard (HTML, CSS e JavaScript), que consome os dados do backend Flask.
*   `requirements.txt`: Lista de todas as bibliotecas Python necessárias.

## Observações Importantes

*   **Dados Reais:** Todos os dados exibidos no dashboard são coletados em tempo real das APIs das exchanges ou de agregadores confiáveis. Não há dados simulados.
*   **Taxas e Liquidez:** O motor de arbitragem considera as taxas de trading e a liquidez disponível para calcular as oportunidades.
*   **Contorno de Bloqueios:** Para exchanges como Binance Spot, Bybit e NovaDAX, foram implementadas soluções inteligentes usando APIs de terceiros ou endpoints alternativos para contornar bloqueios geográficos e garantir a inclusão de dados.
*   **P2P:** Atualmente, o monitoramento P2P foca na Binance P2P devido à dificuldade de acesso via API a outras plataformas P2P.

