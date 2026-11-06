# `docs/`: tudo o que não é código

| Pasta | O que tem | Quem mais usa |
|---|---|---|
| [`manual/`](manual/) | **Manual PRISMA**: `padroes.json` (10 padrões, 58 critérios) é a fonte única das regras; o PDF é gerado por `build_manual.py` | todos; o código lê o JSON |
| [`pilotos/`](pilotos/) | o que vai para quem testa de fora: **guia do professor** (com imagens), checklist, questionário, termo, mensagem pronta | negócios, time todo |
| [`pos-evento/`](pos-evento/) | relatório do Ricardo sobre o hackathon, **as 8 fases e quem faz o quê**, modelo de planilha de custos | time todo |
| [`negocio/`](negocio/) | plano de negócio (preços, planos, projeção); o PDF é gerado por `gerar_pdf.py` a partir de `modelo.py` | Marianna e Raphael |
| [`design/`](design/) | propostas de visual e animação (05/11: cena animada do topo, prisma, laptop) com os geradores das imagens | Ricardo, Gabriel |
| [`ideias/`](ideias/) | ideias desenhadas, ainda não construídas, com perguntas para o time | time todo |
| [`ia/`](ia/) | como ligar a IA (hoje só o Gemini) e como comparar modelos | Gabriel |
| [`pesquisa/`](pesquisa/) | fontes lidas, lacunas, matriz de barreiras, braille e Libras | todos |
| `historico-divisao-tarefas-hackathon.md` | a divisão de tarefas do hackathon (só registro) | — |

**Arquivos gerados nunca se editam à mão** (PDF do manual, do plano de negócio, do guia do professor e a aba
Instruções do site). Mude a fonte e rode o gerador de novo.
