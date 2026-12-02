# Primeiras ofertas do Alfred (hipóteses para validar)

Preços abaixo são **preços-teste**, não pesquisa de mercado: a ancoragem usa
contas com números de exemplo que o próprio cliente substitui pelos dele na
conversa. Nada aqui foi validado com cliente ainda. O passo seguinte é validar.

## Oferta 1: Alfred Essencial (facilidade)

**Promessa:** "saiba o que comprar e quanto, sem planilha e sem errar a mão".

- **Cliente ideal:** loja de 1 a 3 pessoas, R$ 10 mil a R$ 80 mil por mês,
  20 a 200 SKUs, Mercado Livre e/ou Shopee. Hoje compra "de olho" ou numa
  planilha que ninguém atualiza. Perfis iniciante e intermediário.
- **Promessa mensurável (90 dias):**
  - zero ruptura nos 10 SKUs que mais faturam;
  - estoque parado (mais de 60 dias de cobertura) abaixo de 15% do valor em estoque;
  - lista de compras pronta em até 15 minutos por semana.
- **O que entrega:**
  - Modo Econômico, perfil iniciante ou intermediário, lista de compras semanal em markdown;
  - alerta de ponto de pedido;
  - calculadora de cotação com prazos.
- **Ancoragem (exemplo para a conversa):**
  - uma ruptura de 7 dias num produto que vende 5 por dia com R$ 20 de margem custa R$ 700;
  - R$ 5 mil parados a 2% ao mês custam R$ 100 por mês;
  - 4 horas por semana de planilha valem cerca de R$ 480 por mês.
- **Preço-teste:** R$ 97 por mês (R$ 79 por mês no anual). A regra é ficar abaixo
  de 15% do que ele perde hoje, para a decisão ser óbvia.
- **Validação (5 a 10 conversas antes de escalar):**
  1. Perguntar: "qual foi a última vez que faltou produto? quanto vendia por dia?"
     e "quanto tempo você leva para decidir uma compra?"
  2. Rodar o Alfred ao vivo com as planilhas dele (modo local, dado dele não sai da máquina).
  3. Pedir o pagamento do primeiro mês na hora, ou um piloto pago de R$ 47.
  4. **Critério:**
     - seguir em frente: 3 ou mais de 10 pagam;
     - repensar promessa ou preço: menos de 2 pagam.

## Oferta 2: Alfred Pro (eficiência)

**Promessa:** "menos horas em reposição, menos ruptura, mais giro e mais margem".

- **Cliente ideal:**
  - operação de R$ 200 mil a R$ 2 milhões por mês, com 300 a 5.000 SKUs;
  - multicanal com estoque compartilhado (ML, Shopee e loja própria, via Upseller ou outro integrador);
  - comprador dedicado ou dono que gasta mais de 8 horas por semana em reposição;
  - perfis avançado, profissional e expert.
- **Promessa mensurável (90 dias, medida contra a linha de base do próprio cliente):**
  - 30% menos horas em reposição;
  - 50% menos dias de ruptura na curva A;
  - giro maior, com a meta acordada no início a partir do histórico.
  - A linha de base vem do **backtest** do Alfred: "o que teria acontecido" com o histórico real dele.
- **O que entrega:**
  - Modos Lucro Máximo e Análise Completa;
  - previsão com sazonalidade e cenários;
  - estoque compartilhado entre canais;
  - scorecard e alternativas de fornecedor, rascunho de cotação;
  - leitura de ads ligada à compra (não recompra o que só vende com anúncio deficitário).
- **Ancoragem (exemplo para a conversa):**
  - R$ 300 mil em estoque com 20% em excesso deixam R$ 60 mil parados, que custam R$ 1.200 por mês a 2% ao mês;
  - 40 horas por mês de comprador a R$ 40 a hora custam R$ 1.600.
- **Preço-teste:**
  - R$ 497 por mês até 1.000 SKUs;
  - R$ 997 por mês até 5.000 SKUs;
  - alternativa a testar: 10% do capital parado liberado no trimestre (sucesso compartilhado).
- **Validação (5 a 10 conversas antes de escalar):**
  1. Diagnóstico gratuito de 30 minutos: backtest com 6 a 12 meses de histórico dele, mostrando ruptura e excesso evitáveis em R$.
  2. Oferecer piloto pago de 30 dias (50% do preço), com as metas acima escritas.
  3. **Critério:**
     - seguir em frente: 2 ou mais pilotos pagos em 10 conversas;
     - mudar a ancoragem: o diagnóstico não mostra R$ evitável ao menos 5 vezes maior que o preço.

## Antes de vender

- Faça a prova da IA (`eval/fase2`) com a chave de teste. Hoje 255 dos 1000 pontos ainda não foram verificados.
- Tenha a política de privacidade e o DPO publicados (variáveis `ALFRED_DPO_*`): contatos de fornecedores são dado pessoal.
