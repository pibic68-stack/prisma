# Memória do projeto PRISMA (lida pelo Claude em toda sessão)

PRISMA = Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis. Uma aula entra e várias versões saem, para todos.
Time Carcará 3301 (alunos do IME). Nasceu no hackathon da LEPV (Liga de Empreendedorismo da Praia Vermelha; sempre
"LEPV", nunca "LEP"), out/2026: finalista entre 16 equipes, nota máxima em Educação (2,50 de 2,5).

Este repositório é a **continuação** do projeto. O repositório do evento (`pibic68-stack/hackathon-lep-carcara`) fica
congelado como registro: lá estão o vídeo, o pitch, as conversas do hackathon e o site da Vercel usado na final.

## Regras para o Claude
- Responder em português. Adler é o responsável pela pesquisa e pelo repositório.
- Registrar aqui toda decisão nova importante do time (com data).
- Toda conversa é exportada para `prompts/conversas/` pelos hooks em `.claude/settings.json`. Não remover.
- Nunca commitar segredos (chaves de IA, códigos de escola, senhas) nem dados reais de alunos.
- Nunca editar à mão arquivos gerados: PDFs do manual e do plano de negócio, `web/prisma-instrucoes/index.html`.
- A cada sessão: `git fetch` e revisar o que os colegas subiram; manter o repositório organizado.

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
- `docs/manual/padroes.json`: Manual PRISMA (10 padrões, 51 critérios), fonte única das regras. `build_manual.py` gera o PDF.
- `docs/pesquisa/`: fontes, lacunas, matriz de barreiras. `docs/pesquisa/acessibilidade-ampliada.md`: braille, Libras e outras.
- `docs/negocio/`: plano de negócio (modelo em `modelo.py`, PDF por `gerar_pdf.py`) e explicação dos passos.
- `docs/pilotos/`: tudo o que vai para pessoas de fora testarem (hoje: professores). Instruções, checklist, questionário.
- `docs/ia/`: como trocar de IA e como comparar as IAs.
- `materiais-teste/`: materiais do time (ciclo da água) e `listas/` (34 listas e fichas de 5 disciplinas, 6º ano ao EM,
  algumas escaneadas). Todos criados pelo time ou de domínio público.

## Decisões herdadas do hackathon (resumo)
- Contas: escola (vê tudo, assina o plano), professor (cria material, lê feedbacks), aluno (código da turma + 3
  figurinhas; avalia com 1 a 5 estrelas e sugestão), família (vê; pode tirar um material do painel do filho).
- Versões: Padrão, Letras grandes (abre em amarelo no preto), Ouvir (voz do navegador, lê fórmulas), Leitura Fácil (IA),
  símbolos sobre as cores das imagens só quando a turma tem aluno com "Cor sempre com símbolo".
- IA com rédea curta: lotes de até 6 trechos, fórmulas protegidas como [M1], conferência de cada resposta, nova tentativa,
  plano B sem IA com aviso ao professor. Painel de produção ao vivo.
- Planos de escola: Essencial até 200 alunos R$ 9.000/ano, Escola até 500 R$ 21.000, Ampliado até 1.000 R$ 45.000
  (semestral +10%). Pagamento ainda "em breve".
- Site público: Vercel com estado guardado num Postgres (`estado_nuvem.py`). Local: `publicar.bat`.

## Retorno da banca do hackathon (02/11)
- Fase 1: 7,32 (Tech 2,08 · Inovação 1,44 · Negócio 1,51 · Educação 2,29). Final: 6,23 (Apresentação 1,06 · Inovação
  1,62 · Negócio 1,04 · Educação 2,50).
- Pediram: definir quem paga e quanto (estava no plano, mas não foi dito na final); ensaiar a demo; contar a história de
  um aluno real; checar conceitos obrigatórios na Leitura Fácil ("condensação", "lençóis freáticos" sumiram); o seletor de
  aluno da demo abria a conta errada.

## Decisões de 02/11 (início do repositório novo)
- Repositório novo e privado `pibic68-stack/prisma`; o do hackathon fica congelado.
- Próximos passos curtos: (1) testar IAs gratuitas (Claude fica para quando houver receita); (2) melhorar as versões;
  (3) braille e Libras; (4) pilotos com professores reais.
- Planos de professor além dos de escola (porta de entrada para os primeiros clientes).
- Os professores do piloto usam um link na nuvem, não o zip.
