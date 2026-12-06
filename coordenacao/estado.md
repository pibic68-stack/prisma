# Estado da PRISMA

Atualizado em 06/12/2026, 2ª rodada, pela Coordenação. Fonte para o painel (`PAINEL.html`). Prioridade: A (agora), B (em
seguida), C (quando der). Esforço: P (horas), M (1 a 2 sessões), G (várias). Situação do site público: congelado
(decisão de 06/12); o foco é a versão no computador do time.

## Precisa de você

| # | Quem | Decisão | Opções (recomendada primeiro) |
|---|---|---|---|
| 1 | Gabriel | PDF das provas do ITA (para "Convenções" em lista e a seta sobre AB) não está nesta sessão | **A)** anexar o PDF no chat da frente Versões · B) deixar o item parado |
| 2 | Gabriel | Trocar a chave do Gemini colada em 05/11 (ainda vale) | Trocar na página **Administração** (seção "A IA da PRISMA": cole a chave nova, "Salvar a escolha", "Testar agora"). A chave fica em `backend/.env`. Apague a antiga em aistudio.google.com |
| 3 | Time | E-mail de contato para parceiros e pilotos | escrever o endereço (fica para depois, decisão 06/12) |

## Fila (por frente)

| Prio | Frente | Tarefa | Esforço | Pronto quando |
|---|---|---|---|---|
| A | IA (Ricardo) | Rodar o banco de provas com a IA de verdade e comparar G1 a G6 com a cópia do Ricardo | P | resultado na caixa do Gabriel |
| A | IA (Ricardo) | Pôr os 96 trechos do teste de 05/12 no `banco_de_provas.json` | M | banco com 100 casos ou mais |
| A | Interface (Ricardo) | Testar "Cores com sinais" e o simulador com 2 ou 3 pessoas daltônicas | P | anotado em `decisoes.md` |
| A | Versões | "Convenções" das provas como lista; seta sobre AB (reta) | P | depende do PDF (Precisa de você 1) |
| B | Para fora (Ricardo) | Revisar os pesos A1 a A10 do raio-x | P | concorda ou propõe outro peso |
| B | Professor | Guia do professor: fotos novas das telas (estrelas, esqueci a senha, guia da família) | M | `web/assets/guia/` novo e PDF regerado |
| B | Manual e pesquisa | Planejados do manual (P7, P8.2 a P8.4, P10.5, P5.2) viram ideias com perguntas em `docs/ideias/` | M | uma ficha por item |
| C | Coordenação | Alerta de queda do site | P | quando o site público voltar (decisão 06/12) |
| C | Negócio (Ricardo) | Custo da IA paga por material | P | planilha de custos |

## Base de dados: o que falta conseguir

| Prio | O quê | Para quê | Como |
|---|---|---|---|
| A | 2 ou 3 pessoas daltônicas testando o site e os símbolos nas imagens | decidir a utilidade do modo (decisão 2) | conhecidos do IME; roteiro curto em `docs/pilotos/` |
| A | 1 professora de AEE (atendimento educacional especializado) olhando as versões | validar Leitura Fácil, Letras grandes e Ouvir | piloto com código |
| A | Banco de provas da IA (ver Fila) | medir cada mudança da IA | trechos dos materiais do time |
| B | Materiais novos: escaneado de celular torto, alfabetização, matemática do 5º ano, slide com foto | cobrir P7 e casos reais | time produz (sem direitos de terceiros) |
| B | Evidência brasileira de que a Leitura Fácil melhora a compreensão | pitch e manual | `001296397` (instrumentos de compreensão) mostra como medir |
| B | Norma brasileira de acessibilidade web (ABNT NBR 17225) [CONFIRMAR ano e acesso] | raio-x e manual | pesquisa |
| C | Sinais de Libras de ciências por região | P5.5 | sinalários (já na base) |

## Feito recentemente
- 06/12 (2ª rodada): IA G1 a G6 + banco de provas; alerta de estrelas baixas (P9.4); questões em letra maior não
  viram título ("Hoje vamos" não engole mais as questões); daltonismo: "Cores com sinais" + simulador; esqueci a
  senha (código da escola ou da Administração); guia para a família (IA + aprovação, P10.4); raio-x A1 a A10
  (sites de fachada na faixa justa); manual v1.3 com a situação de cada critério (45 na plataforma, 3 em parte,
  10 planejados) e PDF regerado; curso e guia do professor regerados; Revisor explicado; caixa de mensagens entre
  os Claudes; frentes divididas (Ricardo: IA, Interface, Para fora, Negócio); vitrine com prints de página inteira.
- 06/12: estrutura de coordenação (esta pasta), painel, tutorial `COMECE-AQUI.txt`, ferramentas do time em
  `ferramentas-do-time/`, catálogo da base (57 PDFs), vitrine de testes; leitor: ligadura "ﬁ" virava letra
  crua no braille (corrigido, `leitor-v14`), título de PDF escaneado era o nome do arquivo com "_" (corrigido).
- 05/12 (Ricardo): relatório "um mês depois" e teste da IA de verdade.
- 06/11: leitor de provas do ITA, mensagens que passam confiança, versões maiores no computador.
