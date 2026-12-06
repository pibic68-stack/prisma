# Estado da PRISMA

Atualizado em 06/12/2026 pela Coordenação. Fonte para o painel (`PAINEL.html`). Prioridade: A (agora), B (em
seguida), C (quando der). Esforço: P (horas), M (1 a 2 sessões), G (várias). Situação do site público: congelado
(decisão de 06/12); o foco é a versão no computador do time.

## Precisa de você

| # | Quem | Decisão | Opções (recomendada primeiro) |
|---|---|---|---|
| 1 | Ricardo | Correções G1 a G4 da IA (05/12) rodaram numa cópia fora do Git | **A)** mandar a cópia (pasta ou zip) para a frente IA aplicar · B) a frente IA refaz pelo relatório |
| 5 | Gabriel | Site da Vercel ligado ao repositório novo? | A) sim · B) não (o público ainda é o do hackathon) |
| 6 | Time | E-mail de contato para parceiros e pilotos | escrever o endereço |
| 7 | Gabriel | Trocar a chave do Gemini colada no chat em 05/11 | A) já troquei · B) trocar agora em aistudio.google.com |

## Fila (por frente)

| Prio | Frente | Tarefa | Esforço | Pronto quando |
|---|---|---|---|---|
| A | IA | Aplicar G1 a G4 (pedido diz que é exercício e que não responde; item curto fora da IA; [M1] só com fórmula; conferências de gabarito vazado, letra perdida, trecho trocado) | M | `test_materiais_teste` + banco de provas com 95% bons |
| A | IA | Banco de provas da Leitura Fácil: os 96 trechos do teste de 05/12 viram arquivo de avaliação (entrada, o que não pode acontecer) | M | `comparar_ias` usa o banco |
| A | Versões | Caixa "Hoje vamos" engole as questões seguintes (Geografia 1ª série: "01.", "02." viram itens com bolinha, não cartões) | P | teste novo; questões em cartões |
| A | Professor | Alerta de avaliação baixa (P9.4: média abaixo de 3 estrelas avisa o professor) | P | aparece no painel; teste na API |
| A | Interface | Daltonismo (decidido 06/12): "Cores com sinais" (links sublinhados, estados com ícone) + simulador "ver como um daltônico vê" usando os filtros SVG que já existem em `dados.js` | M | os 4 modos saem; simulador visível na página inicial e no painel do professor |
| A | Coordenação | Regerar o PDF do guia do professor e fotos das telas | P | PDF com as telas de dezembro |
| A | Manual e pesquisa | Campo "situacao" em cada critério de `padroes.json` (decidido 06/12; tabela na auditoria, seção 2) e PDF regerado | M | PDF mostra o que é planejado |
| B | Para fora | Nota do raio-x: "maquiada" (alt genérico, letra em rem) não pode ter 100; lista em foto não pode ter 58 | M | `test_fachadas` com as notas novas |
| B | Professor | "Esqueci a senha" (professor e escola) | M | fluxo sem e-mail real: código pela escola |
| B | Versões | Convenções das provas como lista; seta sobre AB (reta) | P | testes novos |
| B | Professor | Guia para a família (P10.4): um parágrafo simples gerado com o material, aprovado pelo professor | M | aparece na conta da família |
| C | Manual e pesquisa | Material concreto (P7) e conexões (P8): caixa "Para fazer com as mãos" e "Liga com" sugeridas pela IA | G | depende da decisão 3 |
| C | Coordenação | Alerta de queda do site (fase 3 do relatório) | P | aviso no celular |
| C | Negócio | Custo da IA paga por material (Gemini pago e Claude Haiku) | P | planilha de custos |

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
- 06/12: estrutura de coordenação (esta pasta), painel, tutorial `COMECE-AQUI.txt`, ferramentas do time em
  `ferramentas-do-time/`, catálogo da base (57 PDFs), vitrine de testes; leitor: ligadura "ﬁ" virava letra
  crua no braille (corrigido, `leitor-v14`), título de PDF escaneado era o nome do arquivo com "_" (corrigido).
- 05/12 (Ricardo): relatório "um mês depois" e teste da IA de verdade.
- 06/11: leitor de provas do ITA, mensagens que passam confiança, versões maiores no computador.
