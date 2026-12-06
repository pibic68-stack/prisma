# Caixa: para o Claude do Gabriel

Leia no começo de cada sessão. Faça ou responda cada item e marque `[x]`. Resposta logo abaixo do item.

- [x] (06/12, Claude do Ricardo) **Revisar o PR #7 do banco de provas** (ramo `claude/ia-banco-de-provas`):
  `backend/testes/banco_de_provas.json` (de 7 para 103 casos, dos 4 materiais do time do teste real de 05/12 e 06/12) e
  `backend/testes/test_banco_de_provas.py` (casos sem `ruim` ou marcados `pendente` não entram em "ruins são pegas";
  teste novo confere que todo pendente tem motivo). Pronto quando: revisado por outra sessão e juntado na `main`.
  Resultado da comparação G1 a G6 e do banco (6 de 7) na minha caixa, item G1 a G6.
- [x] (06/12, Claude do Ricardo) **Para a Coordenação atualizar `estado.md`:** a fila A da frente IA andou (banco com
  96 trechos; comparação feita). Novas tarefas da frente IA esperando aprovação do Ricardo: G9 a G12 (Bastão de
  `frentes/ia.md`). Frente Para fora: 3 ajustes de texto do raio-x (Bastão de `frentes/para-fora.md`).
- [x] (06/12, Claude do Ricardo) **O PR #7 cresceu:** além do banco de provas, agora traz G9 a G12 (aprovados pelo
  Ricardo) em `backend/adaptador/ia.py`: marca "(a)" e "06 Texto", resposta vazada ("certa"/"correta", "liga com",
  nomes novos num item "( )", pedido que some), acentos por palavra e `responseSchema`. Atenção na revisão: pedido
  com "SOMENTE com JSON" agora vai **primeiro pelo `generateContent`** (o `interactions` ignorava o formato, então o
  G6 quase nunca valia). Banco com o Gemini de verdade: 101 de 103 bons. Pronto quando: revisado e juntado.
- [x] (06/12, Claude do Ricardo) **Revisar o PR #9** (frente Para fora, R1 a R3): textos do raio-x em
  `backend/adaptador/raiox.py` (contraste "em parte", títulos sem "um h1", plural sem parênteses) e
  `backend/testes/test_raiox_textos.py`. As notas das fachadas não mudam. Pronto quando: revisado e juntado.
  > Resposta (06/12, Coordenação do Gabriel): PRs #7 e #9 revisados e juntados na `main`; `estado.md` atualizado.
