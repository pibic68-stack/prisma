# Memória do projeto PRISMA (lida pelo Claude em toda sessão)

PRISMA = Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis. Uma aula entra e várias versões saem, para todos.
Time Carcará 3301 (alunos do IME). Nasceu no hackathon da LEPV (Liga de Empreendedorismo da Praia Vermelha; sempre
"LEPV", nunca "LEP"), out/2026: finalista entre 16 equipes, nota máxima em Educação (2,50 de 2,5).

Este repositório é a **continuação** do projeto. O repositório do evento (`pibic68-stack/hackathon-lep-carcara`) fica
congelado como registro: lá estão o vídeo, o pitch, as conversas do hackathon e o site da Vercel usado na final.

## Regras para o Claude
- **É "a PRISMA"** (a plataforma), nunca "o PRISMA": "da PRISMA", "na PRISMA", "pela PRISMA", "à PRISMA", e a
  concordância também ("a PRISMA tenta sozinha"). Vale para site, mensagens, documentos e pitch (Ricardo, 05/11).
  `docs/design/trocar_o_prisma.py <pasta> --gravar` troca e aponta concordâncias para revisar.
- Responder em português. Todos do time usam o Claude, cada um na sua frente. Se não der para saber quem está
  falando e isso mudar a resposta, perguntar.
- Time: Gabriel Szpigel (backend) e Ricardo Coelho, "RC" (design e divulgação). Marianna Nunes e Raphael
  Bechtinger (negócios) estão fora do trabalho com o Claude por enquanto (06/12). Frentes: Gabriel = Professor e
  escola, Versões, Manual e pesquisa; Ricardo = IA, Interface e marca, Para fora, Negócio. Cada um tem a sua
  Coordenação (confere as conversas e as divergências entre os dois) e o seu Revisor (testes e relatórios).
  Conversa nova: seguir `coordenacao/ACESSO.md`. Como o Gabriel pede e analisa: `coordenacao/como-o-gabriel-trabalha.md`. Nomes antigos que apareciam aqui ("Adler", "João Paulo") estavam errados: "adler" é só o nome da
  pasta de usuário do computador.
- Decisão nova vai para `coordenacao/decisoes.md` (uma linha, com motivo). Este arquivo guarda só regras e mapa.
- Toda conversa é exportada para `prompts/conversas/` pelos hooks em `.claude/settings.json`. Não remover.
  Exceção (10/12): conversa que descreve falha de segurança ainda aberta leva a marca `#privado` (o Claude escreve
  numa resposta assim que o assunto aparecer) e não é exportada (`prompts/README.md`).
- **O repositório é público.** Tudo o que entra no Git (código, docs e as conversas em `prompts/conversas/`) qualquer
  pessoa pode ler. Nunca commitar segredos (chaves de IA, códigos de escola, códigos de piloto, senhas, endereço do
  banco) nem dados reais de alunos, professores ou escolas.
- **Relatórios gerados** (varreduras, pós-evento) ficam em `docs/pos-evento/` (o oficial, no Git) e ganham uma
  cópia em `Relatórios/`, na pasta principal da PRISMA (fora do Git, para abrir rápido). Os geradores fazem a cópia
  sozinhos (`copiar_para_relatorios` em `docs/pos-evento/gerar_varredura.py`); relatório novo usa a mesma função.
- Nunca editar à mão arquivos gerados: PDFs do manual, do plano de negócio e do guia do professor,
  `web/prisma-instrucoes/index.html`.
- Antes de dizer que algo está pronto: rodar os testes (com o PyMuPDF de verdade) e OLHAR a versão gerada.
- **Início de toda sessão:** seguir `coordenacao/LEIA-ME.md` (seção 2): `git fetch`, ver o que os colegas subiram,
  ler `coordenacao/estado.md` e a ficha da sua frente em `coordenacao/frentes/`. Trabalhar só na sua frente.
- **Propor antes de construir**, como **rodada de perguntas** (AskUserQuestion: opções explicadas, a recomendada
  primeiro; ritmo de cada chat em `coordenacao/LEIA-ME.md`, seção 6). Recusas ficam em `coordenacao/decisoes.md` e
  não são repropostas sem fato novo.
- **Postura sobre erros** (07/12): corrigir a causa geral, não o caso; escrever 3 variações + 1 caso vizinho em
  `backend/testes/test_variacoes.py`; rodar testes + vitrine e olhar os prints (`coordenacao/LEIA-ME.md`, seção 7).
- O Gabriel usa 4 chats: Coordenação, Construção (Professor e escola + Versões), Manual e pesquisa, Revisor. A
  Coordenação conserta defeito grave de qualquer frente e avisa a dona (decisão de 07/12).
- Relatório para humanos: curto, no chat (cópia em `coordenacao/para-humanos/`). No Git: denso, para IA.
- Evo (`pibic68-stack/Evo`, privado, do Gabriel): na sessão do Gabriel, se não estiver anexado, anexar só para
  leitura e olhar `aprendizado/ideias.md`. Ideias úteis vão para `coordenacao/estudos.md`. Nada do PIBIC entra aqui.

## Princípios (não mudam)
- Identificar barreiras, nunca diagnosticar. Mesmo conteúdo para todos. O aluno escolhe a versão, sem rótulo.
- O professor aprova tudo o que a IA gera (P10). A interface também segue o Manual (letra mínima 14 pt, sem maiúsculas,
  linhas de até 60 caracteres, frases de até 20 palavras, sem abreviações).
- LGPD: IA gratuita só com material de domínio público ou do time e alunos fictícios. Dado real de aluno só com IA paga
  que não treina com o conteúdo e acordo com a escola.

## Onde está cada coisa
- `backend/adaptador/`: servidor FastAPI. Leitores por formato → `Documento` → regras do Manual → IA (só Leitura Fácil,
  descrição de imagens, transcrição) → HTML acessível + `revisao.json`. Guia: `backend/README.md`.
- `web/`: site em HTML/CSS/JS puros (abre sem internet). Identidade visual em `web/css/tokens.css`: Pixelify Sans (títulos;
  números nunca na fonte pixel), Atkinson Hyperlegible Next (texto e números), Departure Mono (rótulos); céu #1F6FB2,
  laranja-escuro #A3401F, papel #FBF7EE, tinta #1E2235. Mascotes: coruja = professor, preguiça = aluno, urso = família,
  carcará = mascote do time.
- `docs/manual/padroes.json`: Manual PRISMA (10 padrões, 61 critérios), fonte única das regras. `build_manual.py` gera o PDF.
- `docs/pesquisa/`: fontes, lacunas, matriz de barreiras. `docs/pesquisa/acessibilidade-ampliada.md`: braille, Libras e outras.
- `docs/negocio/`: plano de negócio (modelo em `modelo.py`, PDF por `gerar_pdf.py`) e explicação dos passos.
- `docs/pilotos/`: tudo o que vai para pessoas de fora testarem (hoje: professores). Instruções, checklist, questionário.
- `docs/ia/`: a IA (hoje só o Gemini) e como comparar modelos.
- `docs/pos-evento/`: relatório do Ricardo, as 8 fases com a situação de cada uma, modelo da planilha de custos.
- `docs/ideias/`: ideias desenhadas e ainda não construídas (biblioteca de professores, relatório PEI, atividade com
  resposta, modo sem internet), cada uma com perguntas para o time.
- `web/guia-professor.html`: guia do professor com telas reais (fonte única; o PDF em `docs/pilotos/` é gerado).
- Mapa de pastas: `README.md`, `docs/LEIA-ME.md`, `backend/adaptador/LEIA-ME.md`, `backend/testes/LEIA-ME.md`.
- `materiais-teste/`: materiais do time (ciclo da água), `listas/` (34 listas e fichas de 5 disciplinas, 6º ano ao EM,
  algumas escaneadas) e `por-funcao/` (um PDF por função, com o que conferir). Todos criados pelo time ou de domínio
  público. Material de terceiros fica em `materiais-teste/do-time/` (fora do Git).
- A plataforma não cita o hackathon nem a LEPV (decisão de 07/12); o histórico fica neste arquivo e no repositório do evento.

## Coordenação (desde 06/12)
- `PAINEL.html` (gerado por `coordenacao/painel/gerar_painel.py`): Precisa de você, fila, auditoria com prints,
  frentes, estudos, base de pesquisa, decisões. `COMECE-AQUI.txt`: passo a passo para abrir a PRISMA.
- `coordenacao/`: `LEIA-ME.md` (protocolo e frentes), `caixa/` (mensagens entre os Claudes; ler a sua no início), `estado.md`, `decisoes.md`, `estudos.md`, `auditoria.md`,
  `frentes/`, `base/` (catálogo dos PDFs que ficam fora do Git, em `Downloads\PRISMA_project\base`),
  `testes/vitrine.py` (erros já reclamados + prints).
- Histórico de decisões de 30/10 a 05/12: `docs/historico-decisoes.md` (motivos de tudo o que veio antes).
- Ferramentas só do time: `ferramentas-do-time/` (comparar IAs, teste com IA de verdade). Deploy: `docs/deploy.md`.
- Site público congelado por enquanto; foco na versão do computador do time (06/12).
