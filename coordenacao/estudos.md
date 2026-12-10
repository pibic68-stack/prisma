# Base de estudos do time (IA, agentes, produto)

O que o time estuda e como isso vira prática na PRISMA. Status: **ideia** · **aceita** (falta fazer) ·
**feita** · **recusada** (com motivo em `decisoes.md`). Opinião de autor fica marcada como opinião.
Entrada nova: copie o modelo do fim.

## Como o time organiza o trabalho com IA

| # | Fonte (data) | O que diz | Na PRISMA | Status |
|---|---|---|---|---|
| E1 | Post "Tico" (Seazone, nov/2026) | Coluna única "Precisa de você", com as opções virando botões; agente central distribui tarefas; aprendiz lê as correções do dia e propõe melhorias; nada irreversível sem ok | Time: "Precisa de você" no topo do painel; Coordenação = agente central; regra "propor antes de construir". **Produto:** coluna "Precisa de você" no painel do professor (rascunhos para aprovar, avaliação baixa, versão que falhou), com botões | time: **feita** (06/12) · produto: **ideia** |
| E2 | Post sobre "sistema que gera os próprios prompts" (engenheira da Anthropic) | Do .md básico a agentes que escrevem a própria memória; memória no meio da conversa tem limite; "sonhar" = revisar sessões e aprender entre execuções; versionamento | `CLAUDE.md` curto + `estado.md` + bastão por frente = memória versionada; Aprendiz (abaixo) = sonhar. **Produto:** o "Pedido para a IA" e o "trecho por trecho" do professor viram preferências que a PRISMA lembra para os próximos materiais desse professor | time: **feita** · produto: **ideia** |
| E3 | Yudi Ganeko, vídeo "Daily" (nov/2026) | Esteira: ideia vira issue → um agente implementa → outro modelo revisa → junta sem humano. Motivo: quem escreveu tem os mesmos vieses e não deve revisar o próprio código (opinião dele, "pelo menos em novembro de 2026") | Frente Revisor e regra 4 (quem escreveu não revisa). **Diferença de propósito:** aqui o humano continua aprovando (princípio P10 e regra do time) | **feita** (06/12) |
| E4 | Yudi: segundo cérebro versionado, acessível por MCP (Cloudflare Workers) | Anotações num repositório na nuvem, acessíveis de qualquer IA e do celular | O repositório público é o cérebro comum do time. **Produto:** um MCP da PRISMA para o professor pedir versões de dentro do Claude ou do ChatGPT ("adapte esta lista para a minha turma") | **ideia** (frente Para fora, depois do piloto) |
| E5 | Yudi: Forward Deployed Engineer (FDE) | Engenheiro alocado no cliente, comunicação + técnica forte, soluções sob medida com IA (opinião e trajetória dele) | O piloto em escola é trabalho de FDE: alguém do time ao lado da professora, ajustando a PRISMA ao que ela precisa. Bom argumento de pitch: "não vendemos software parado" | **ideia** |
| E6 | Yudi: como estudar IA | Fontes de fora e recentes; "prompt engineering" envelhece rápido (opinião) | Toda entrada aqui tem data; preferir documentação oficial e testes nossos a "dicas de prompt" | **aceita** |
| E7 | Evo (sistema de agentes do Gabriel, nov/2026) | Documento com dono; bastão no fim da sessão; decisões com opções A/B/C; Revisor às cegas; Aprendiz sob demanda; arquivos grandes fora do Git com catálogo; "[CONFIRMAR]" em vez de inventar | Tudo isso adaptado em `coordenacao/` (LEIA-ME, frentes, base/catálogo) | **feita** (06/12) |
| E8 | Aprendiz (Evo + Tico) | Um agente lê as correções e recusas e propõe mudanças nas regras; só entra o que for aceito | Chamar a Coordenação com "rode o Aprendiz": lê `decisoes.md` e os bastões das últimas semanas e propõe mudanças em `LEIA-ME.md` e `CLAUDE.md` | **aceita** (sob demanda) |

## Arquitetura e engenharia

| # | Fonte (data) | O que diz | Na PRISMA | Status |
|---|---|---|---|---|
| E9 | Post "como sistemas distribuídos se comunicam" | Pedido e resposta (na hora), fila (depois), pub/sub (avisa muitos), streaming (sem parar), lote (de uma vez) | Pedido e resposta: a API. Fila: produção em segundo plano (02/11), mas é uma linha de execução por material, sem fila de verdade; o envio em lote do professor vai um por vez. Streaming: o progresso é lido a cada segundo (consulta repetida); dá para trocar por eventos do servidor (SSE; a biblioteca já existe no ambiente). Lote: `comparar_ias`, `preparar_demo`, vitrine. Pub/sub: candidato para "material publicado avisa alunos e famílias". **Entre os Claudes:** Git = quadro comum, `estado.md` = fila | **ideia** (fila de verdade só quando houver vários professores ao mesmo tempo) |
| E10 | Post "LLM + RAG + MCP + Skills + agente + engenharia de software" | Ligar ferramentas não basta: validação de parâmetros, permissões, recuperação de falha, observabilidade e testes | A PRISMA já tem: conferência de cada resposta da IA, plano B, códigos de erro, diário de erros, papéis (escola, professor, aluno, família), testes com IA de mentira. **Falta:** avaliação contínua com IA real (banco de provas) e alerta de queda | **aceita** (Fila) |
| E11 | Post "21 coisas para instalar no Claude Code" | Lista de plugins, skills e conectores | Só o que resolve problema nosso: **Skill-Creator** (rotinas repetidas viram comando: "rodar vitrine", "proposta de design", "consolidar estado"); **Frontend Design** (frente Interface); **MCP Builder** (ideia E4). Os de finanças, jurídico, LinkedIn e vídeo não servem agora | **ideia** |

## IA da PRISMA no custo zero (10/12, frente IA)

| # | Fonte (data) | O que diz | Na PRISMA | Status |
|---|---|---|---|---|
| E12 | Vídeos "Como integrar IA no seu backend" (Rocketseat, mai/2025) e "Agente de IA completo em 1 hora" (Carlos Viana, jul/2025) | Básico de API de IA: chave fora do código, papéis, temperatura, erro 429; servidor em camadas (API e serviço); dar contexto e documentação à IA, uma parte por vez. Um modelo no próprio computador custa zero por pedido | A PRISMA já fazia tudo isso e mais (lotes pequenos, conferência sem IA, cache, plano B). A ideia nova era o modelo local: ver E13 | **feita** |
| E13 | Estudo: modelo no próprio computador (Ollama) | Zero por pedido, sem internet, não treina com o conteúdo (abriria dado real de aluno sem IA paga) | Computador do Ricardo: 28 GB de memória, Ryzen 7 5825U, placa de vídeo integrada. Cabe um modelo de 4 a 12 bilhões de parâmetros, só no processador: estimativa de 30 s a 1 min por lote da Leitura Fácil, sem medir (o Gemini leva 7 s, medido). Serve como juiz ou plano B sem internet; não como IA principal (qualidade em português e tempo). Antes de construir: medir no `banco_tarefas.py` (basta uma classe `CompativelOpenAI` apontando para o Ollama) | **ideia** (medir quando houver um piloto sem internet ou com dado real) |
| E14 | Prática de avaliação de IA (evals) e "LLM como juiz" | Medir antes de otimizar; régua sem IA sempre que possível; um segundo modelo só onde a regra não alcança | `banco_tarefas.py` (13 tarefas, IA de verdade, régua sem IA) e juiz só nos trechos suspeitos | **feita** (10/12) |

## Modelo de entrada
```
| E<n> | <fonte, autor, data> | <o que diz, em 1 a 2 frases; opinião marcada> | <onde toca a PRISMA: time e/ou produto> | ideia |
```
