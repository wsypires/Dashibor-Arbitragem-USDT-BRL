## Pesquisa sobre APIs P2P de outras Exchanges (USDT/BRL)

Foi realizada uma pesquisa aprofundada sobre a disponibilidade e complexidade das APIs P2P para USDT/BRL em exchanges além da Binance, como OKX, KuCoin e Bybit. O objetivo é entender por que apenas a Binance P2P foi incluída no dashboard até o momento e se é viável integrar outras.

### 1. OKX P2P

*   **Disponibilidade de API Pública:** A OKX possui uma API robusta para o mercado Spot e Futures, mas **não oferece uma API pública oficial e documentada especificamente para seu mercado P2P**. O acesso aos dados P2P geralmente é feito através da interface web.
*   **Complexidade de Integração:** Para coletar dados do P2P da OKX, seria necessário implementar **web scraping**. Isso envolve:
    *   Analisar a estrutura HTML da página P2P da OKX.
    *   Simular requisições HTTP (GET/POST) para carregar as ofertas.
    *   Lidar com possíveis CAPTCHAs, proteções anti-bot (como Cloudflare), e mudanças frequentes na estrutura da página (o que quebraria o scraper).
    *   A maioria dos dados (preço, quantidade, métodos de pagamento, vendedor) está disponível na interface, mas extraí-los de forma programática e estável é um desafio.
*   **Conclusão:** A integração da OKX P2P via API oficial não é viável. A alternativa de web scraping é complexa, frágil e exige manutenção constante, além de levantar questões sobre os termos de serviço da OKX.

### 2. KuCoin P2P

*   **Disponibilidade de API Pública:** Similar à OKX, a KuCoin **não expõe uma API pública dedicada ao seu mercado P2P**. As operações P2P são realizadas diretamente na plataforma web.
*   **Complexidade de Integração:** A coleta de dados do P2P da KuCoin também exigiria **web scraping**. Os desafios são os mesmos da OKX: análise da página, simulação de requisições, contorno de proteções e alta suscetibilidade a quebras devido a alterações na interface.
*   **Conclusão:** A integração da KuCoin P2P via API oficial não é possível. O web scraping é a única alternativa, mas com as mesmas desvantagens de complexidade e fragilidade.

### 3. Bybit P2P

*   **Disponibilidade de API Pública:** A Bybit, assim como OKX e KuCoin, **não oferece uma API pública para seu serviço P2P**. O foco da API oficial da Bybit é o trading Spot e de Derivativos.
*   **Complexidade de Integração:** Novamente, a coleta de dados do P2P da Bybit dependeria de **web scraping**. A Bybit, em particular, pode ter proteções anti-bot mais sofisticadas, tornando o scraping ainda mais difícil e propenso a bloqueios de IP.
*   **Conclusão:** A integração da Bybit P2P via API oficial não é uma opção. O web scraping é tecnicamente desafiador e não recomendado para um sistema que exige dados em tempo real e alta estabilidade.

### Por que a Binance P2P foi incluída?

A Binance P2P foi incluída no dashboard porque, embora não possua uma API P2P *oficialmente documentada* para uso público irrestrito, foi possível identificar e utilizar um **endpoint de API interno** que a própria interface web da Binance P2P utiliza para carregar as ofertas. Este endpoint, embora não seja parte da API pública principal, se mostrou relativamente estável e acessível para requisições programáticas simples, sem a necessidade de web scraping complexo ou autenticação (para dados públicos de ofertas).

### Conclusão Geral sobre P2P

A maioria das plataformas P2P não oferece APIs públicas para seus mercados, pois a natureza dessas operações (interação direta entre usuários, métodos de pagamento variados, etc.) torna a padronização e exposição via API mais complexa e menos prioritária para as exchanges. O acesso a esses dados geralmente requer:

1.  **Web Scraping:** Altamente propenso a quebras, exige manutenção constante, pode violar termos de serviço e ser bloqueado por proteções anti-bot.
2.  **APIs Privadas/Não Documentadas:** Como no caso da Binance P2P, que podem ser instáveis ou ter seu acesso alterado/bloqueado a qualquer momento.
3.  **Autenticação Complexa:** Algumas APIs P2P podem exigir login e sessões ativas, o que adiciona uma camada de complexidade e risco de segurança.

Devido a essas dificuldades técnicas e à necessidade de manter a estabilidade e a confiabilidade do dashboard, a integração de outras plataformas P2P além da Binance P2P (que teve um endpoint mais acessível) não foi viável dentro do escopo atual do projeto. Para incluir mais P2P, seria necessário um esforço de desenvolvimento muito maior, focado em web scraping robusto e resiliente, ou a negociação de acesso a APIs privadas com as exchanges.

