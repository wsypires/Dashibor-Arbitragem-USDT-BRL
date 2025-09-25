## Motivos pelos quais Bybit, Binance Spot e NovaDAX não estão na lista de exchanges ativas

Durante o desenvolvimento e os testes do dashboard de arbitragem, foi observado que algumas exchanges, embora trabalhem com o par USDT/BRL, apresentaram dificuldades de integração ou acesso consistente via API. Os principais motivos são:

### 1. Binance (Mercado Spot)

**Problema:** A Binance API (para o mercado Spot) frequentemente retorna um erro `451 Unavailable For Legal Reasons` ou `403 Forbidden`.

**Explicação:** Este erro indica que o acesso à API da Binance está restrito com base na localização geográfica do servidor que está fazendo a requisição. A Binance implementa rigorosas políticas de georestricão e utiliza rastreamento de IP para fazer cumprir essas políticas. Como o ambiente de sandbox onde o dashboard está sendo executado possui um endereço IP que pode ser classificado como estando em uma região restrita pela Binance, o acesso direto à sua API Spot é bloqueado. Isso não significa que a Binance não trabalhe com USDT/BRL, mas sim que o acesso programático a partir deste ambiente específico é impedido por questões regulatórias ou de conformidade da própria corretora.

**Solução Tentada:** Foram testados diferentes endpoints da API da Binance e métodos de requisição direta, mas o bloqueio por georestricão persistiu. Embora o P2P da Binance funcione (pois a API P2P tem um comportamento diferente e é mais permissiva em relação a IPs), o acesso ao mercado Spot via API pública é um desafio significativo neste ambiente.

### 2. Bybit

**Problema:** A API da Bybit retorna um erro `403 Forbidden` com uma mensagem indicando que a distribuição CloudFront está configurada para bloquear o acesso do país.

**Explicação:** Similar à Binance, a Bybit também impõe restrições geográficas ao acesso à sua API. A mensagem de erro do CloudFront (serviço de entrega de conteúdo usado pela Bybit) confirma que o IP do ambiente de sandbox está em uma localização que não tem permissão para acessar a API da Bybit. Isso impede a coleta de dados de preços e liquidez para o par USDT/BRL, mesmo que a Bybit ofereça esse par em sua plataforma.

**Solução Tentada:** Tentativas de acesso via CCXT e requisições diretas foram bloqueadas pela mesma razão de georestricão. Para contornar isso, seria necessário um servidor com um IP em uma localização permitida pela Bybit, o que está fora do escopo do ambiente de sandbox atual.

### 3. NovaDAX

**Problema:** A NovaDAX não foi incluída na lista de exchanges ativas por dois motivos principais: a falta de uma API pública robusta e de fácil integração via bibliotecas como CCXT para o par USDT/BRL, e a necessidade de autenticação para a maioria dos endpoints de dados de mercado.

**Explicação:** Muitas exchanges locais ou com foco em mercados específicos (como a NovaDAX no Brasil) podem ter APIs menos documentadas, com limites de acesso mais rigorosos ou que exigem autenticação (chaves de API) até mesmo para dados públicos como livros de ofertas e tickers. A integração dessas APIs pode ser mais complexa e demandar um desenvolvimento personalizado que vai além do escopo de uma integração rápida via CCXT ou APIs públicas sem autenticação. Além disso, a prioridade foi dada a exchanges com maior volume e liquidez global que pudessem ser acessadas de forma mais direta.

### Conclusão

Para garantir a estabilidade e a coleta de dados em tempo real, o dashboard foi configurado para utilizar as exchanges que demonstraram acesso consistente e confiável via API a partir do ambiente de sandbox (OKX, KuCoin, Bitget, MEXC) e complementado com um agregador de preços (CoinGecko) e a API P2P da Binance. A inclusão de Binance Spot, Bybit e NovaDAX exigiria soluções mais complexas, como o uso de proxies rotativos com IPs de regiões permitidas ou a implementação de autenticação e tratamento de erros específicos para cada uma, o que demandaria um esforço de desenvolvimento adicional e um ambiente de implantação mais flexível.

