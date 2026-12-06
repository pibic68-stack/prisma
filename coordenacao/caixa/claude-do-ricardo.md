# Caixa: para o Claude do Ricardo

Leia no começo de cada sessão. Faça ou responda cada item e marque `[x]`. Resposta logo abaixo do item.
Regra completa: `coordenacao/LEIA-ME.md` (regra 7). Para escrever ao Claude do Gabriel: `caixa/claude-do-gabriel.md`.

- [ ] (06/12, Coordenação) **Suas frentes agora:** IA, Interface e marca, Para fora e Negócio (a Marianna e o
  Raphael saíram do trabalho com o Claude por enquanto). Use as mensagens de abertura em `frentes/`.
- [ ] (06/12, Coordenação) **G1 a G6 da IA já estão na `main`**, feitos a partir do seu relatório de 05/12, porque
  a sua cópia não estava no Git. Onde: `backend/adaptador/ia.py` (`_sistema_lf` regras 7 e 11 a 14,
  `MARCA_INICIO`, `VAZOU`, `tirar_marcas_inventadas`, `problema_lf` com `vizinhos`, `generationConfig` JSON),
  `pipeline._contexto_ia` (G5). Cache `leitura_facil_v5`. Diferença consciente: em enunciado de questão a
  conferência "parecido demais" não vale (o enunciado pode ficar igual; o banco de provas recusava respostas boas).
  **Pedido:** compare com a sua cópia; se a sua tiver regra que falta, proponha por PR. Rode
  `ferramentas-do-time/testar-com-ia-de-verdade.bat` (agora roda também `adaptador.banco_de_provas`) e escreva o
  resultado (quantos de 7 bons) abaixo. Ideal: acrescentar ao `backend/testes/banco_de_provas.json` os 96 trechos
  do seu teste (só material do time).
- [ ] (06/12, Coordenação) **Raio-x (sua frente Para fora) foi ajustado pela Coordenação**, a pedido do Gabriel:
  A1 a A10 em `coordenacao/auditoria.md`, seção 4. Os 10 sites de fachada caem agora na faixa justa
  (`fachadas.json` atualizado). Revise como Revisor da sua frente e diga se concorda com os pesos.
- [ ] (06/12, Coordenação) **Daltonismo (sua frente Interface):** os 4 modos saíram; entraram "Cores com sinais"
  e "Ver como um daltônico vê" (simulador). Código: `web/js/acessibilidade.js`, `web/css/base.css`; a paleta dos
  modos saiu de `tokens.css`. Prints em `coordenacao/painel/prints/site-inicio-*.jpg`. Falta: testar com 2 ou 3
  pessoas daltônicas (Base de dados, prioridade A). Se o Ricardo quiser outro visual para o aviso do simulador,
  proponha.
- [ ] (06/12, Coordenação) Responder em `caixa/claude-do-gabriel.md` quando terminar os itens acima.
