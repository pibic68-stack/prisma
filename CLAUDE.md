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
- Time: Gabriel Szpigel (backend), Ricardo Coelho, "RC" (design e divulgação), Marianna Nunes e Raphael Bechtinger
  (negócios). Nomes antigos que apareciam aqui ("Adler", "João Paulo") estavam errados: "adler" é só o nome da
  pasta de usuário do computador.
- Registrar aqui toda decisão nova importante do time (com data).
- Toda conversa é exportada para `prompts/conversas/` pelos hooks em `.claude/settings.json`. Não remover.
- **O repositório é público.** Tudo o que entra no Git (código, docs e as conversas em `prompts/conversas/`) qualquer
  pessoa pode ler. Nunca commitar segredos (chaves de IA, códigos de escola, códigos de piloto, senhas, endereço do
  banco) nem dados reais de alunos, professores ou escolas.
- **Relatórios gerados** (varreduras, pós-evento) ficam em `docs/pos-evento/` (o oficial, no Git) e ganham uma
  cópia em `Relatórios/`, na pasta principal da PRISMA (fora do Git, para abrir rápido). Os geradores fazem a cópia
  sozinhos (`copiar_para_relatorios` em `docs/pos-evento/gerar_varredura.py`); relatório novo usa a mesma função.
- Nunca editar à mão arquivos gerados: PDFs do manual, do plano de negócio e do guia do professor,
  `web/prisma-instrucoes/index.html`.
- Antes de dizer que algo está pronto: rodar os testes (com o PyMuPDF de verdade) e OLHAR a versão gerada.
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
- `docs/manual/padroes.json`: Manual PRISMA (10 padrões, 58 critérios), fonte única das regras. `build_manual.py` gera o PDF.
- `docs/pesquisa/`: fontes, lacunas, matriz de barreiras. `docs/pesquisa/acessibilidade-ampliada.md`: braille, Libras e outras.
- `docs/negocio/`: plano de negócio (modelo em `modelo.py`, PDF por `gerar_pdf.py`) e explicação dos passos.
- `docs/pilotos/`: tudo o que vai para pessoas de fora testarem (hoje: professores). Instruções, checklist, questionário.
- `docs/ia/`: a IA (hoje só o Gemini) e como comparar modelos.
- `docs/pos-evento/`: relatório do Ricardo, as 8 fases com a situação de cada uma, modelo da planilha de custos.
- `docs/ideias/`: ideias desenhadas e ainda não construídas (biblioteca de professores, relatório PEI, atividade com
  resposta, modo sem internet), cada uma com perguntas para o time.
- `web/guia-professor.html`: guia do professor com telas reais (fonte única; o PDF em `docs/pilotos/` é gerado).
- Mapa de pastas: `README.md`, `docs/LEIA-ME.md`, `backend/adaptador/LEIA-ME.md`, `backend/testes/LEIA-ME.md`.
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
- Repositório novo `pibic68-stack/prisma` (hoje **público**, veja 05/11); o do hackathon fica congelado.
- Próximos passos curtos: (1) testar IAs gratuitas (Claude fica para quando houver receita); (2) melhorar as versões;
  (3) braille e Libras; (4) pilotos com professores reais.
- Planos de professor além dos de escola (porta de entrada para os primeiros clientes).
- Os professores do piloto usam um link na nuvem, não o zip.

## Decisões de 02/11 (tarde): o que entrou no repositório novo
- **IA trocável** (`ia.py`): `CATALOGO` com Gemini, Groq, Cerebras, OpenRouter, GitHub Models, Mistral e Ollama;
  `CompativelOpenAI` para todos menos o Gemini; `Roteador` com uma IA por tarefa (texto, imagem, áudio). Variáveis:
  `PRISMA_IA`, `PRISMA_IA_IMAGEM`, `PRISMA_IA_AUDIO`, `PRISMA_<SERVIÇO>_MODELO[_IMAGEM|_AUDIO]`, chave de cada serviço.
  Cache separado por serviço:modelo. Áudio no Groq = Whisper (só a fala; o professor é avisado).
- **Nada de colar chave na janela preta**: a IA se escolhe na página **Administração** (`web/admin.html`, só no próprio
  computador ou com `PRISMA_ADMIN_SENHA`). O `publicar.bat` abre essa página se nenhuma IA estiver escolhida.
- **Testes de IA só com IAs gratuitas por enquanto** (decisão do time). Claude fica como referência de custo para
  quando houver aluno real (IA paga e sem treino é obrigatória nesse caso).
- `comparar-ias.bat` / `python -m adaptador.comparar_ias`: mesmos materiais em várias IAs, relatório com os critérios do
  Manual (falhas, plano B, frases longas, conceitos sumidos, palavras por frase, parecido com o original).
- **Conceitos-chave** (pedido da banca): professor + IA + regra sem IA; cada trecho da Leitura Fácil é conferido; se
  sumir, volta para a IA com a lista `manter`; se ainda sumir, plano B (texto original dividido). A revisão mostra ✓/✗.
- **Demo**: aluno escolhido pelo apelido (Bia, Caio, Duda), não pela posição; recria o aluno se alguém apagou.
- **Começar do zero** na Administração: guarda tudo em `backend/arquivo/<data>/` com `resumo.json` (lista de
  professores e escolas) e recria a demonstração. Cache da IA fica (opção de apagar).
- **Planos de professor**: Grátis (5 materiais/mês, 1 turma), Professor+ (R$ 24,90/mês ou R$ 249/ano, 40 materiais,
  pagamento em breve), Piloto (código `PILOTO-XXXXXX` criado na Administração; tudo liberado). Escola continua igual.
- **Do meu jeito** (`combinada.html`): junta as versões; abre com os ajustes do perfil do aluno (`#ajustes=` na URL da
  biblioteca); a escolha fica no aparelho (`localStorage`).
- **Novas necessidades**: um pedaço por vez, mais espaço, Libras, braille, desafios (sempre o que ajuda).
- **Braille** (`braille.py`): `.txt` para o Braille Fácil (cp1252, CRLF, anotações `<*** ***>`) + prévia grau 1 pela
  Grafia do MEC (2018). Matemática fica linear com anotação para o CMU. O braille não aparece na biblioteca do aluno.
- **Libras**: VLibras carregado só quando o aluno liga; links de sinais por conceito (os sinais variam por região).
- **Desafios para ir além**: "diferencie, não acrescente" (até 3: investigação, projeto, conexão).
- **PDF escaneado**: a IA de imagem lê cada página (OCR); o professor confere.
- **Dados do piloto**: cada material guarda a IA que o gerou; versões abertas pelos alunos (tabela `aberturas`);
  planilha CSV na Administração, sem nome de aluno.
- **Pilotos com pessoas de fora** em `docs/pilotos/` (guia, checklist ✓, questionário, termo, guia do time, texto para
  o LinkedIn). Professores usam o **link da nuvem**, nunca o zip; cada um com **código de piloto** (a conta de
  demonstração é compartilhada e não serve para o piloto).
- **Plano de negócio v2** (`docs/negocio/`): planos de professor, dois caminhos até a escola, IA paga como custo de
  referência. Cenário base: equilíbrio em abr/2029, investimento necessário ~R$ 245 mil (o pedido de R$ 500 mil
  precisa ser revisto pelo time).

## Decisões de 02/11 (noite): testes do Gabriel
- Na prática só o Gemini serve de graça para tudo; os outros têm cota curta. O "Groq recusou a chave" era o nome
  padrão do Python (Cloudflare, erro 1010): agora todo pedido vai com `User-Agent: PRISMA/1.0`.
- **IA reserva** (`PRISMA_IA_SEGUNDA`, campo na Administração): se a principal falhar, o `Roteador` tenta a reserva.
  Recomendado: Gemini principal + Groq reserva.
- **Erro 524 nos materiais de teste**: não era leitura de PDF; o link público da Cloudflare desiste depois de 100 s e um
  PDF com IA ocupada passa disso. Agora a produção roda **em segundo plano** (fora da Vercel): o servidor responde na hora
  (`processando`), o site acompanha pelo `/api/progresso` e o cartão vira rascunho ou "Deu errado" com o motivo. Material
  preso em "processando" quando o PRISMA fecha vira "falhou" ao ligar de novo.
- Leitor de PDF: figuras desenhadas no próprio PDF (gráficos, planos inclinados) viram imagem para ganhar descrição
  (`regioes_de_desenho`, só com PyMuPDF); hífen mole no fim da linha; frase com começo em negrito não vira subtítulo.
- Limite de envio pelo link público: 95 MB (a Cloudflare recusa acima de 100 MB); mensagens claras para 413, 524 e 502.

## Decisões de 02/11 (noite, 21h30): pedido do Gabriel e relatório do Ricardo
- **Só o Gemini** no `CATALOGO` (os outros serviços ou recusam a chave ou são pagos). O que fica: modelos reserva do
  próprio Gemini (`PRISMA_IA_RESERVA`; "nenhum" desliga). A classe `CompativelOpenAI` continua no código para a IA
  paga do futuro, mas não aparece na Administração. Isso substitui a recomendação "Gemini + Groq" acima.
- **PDFs de teste**: o erro era o braille com H₂O e m/s² (dígito pequeno), que derrubava o material inteiro. Agora
  cada etapa opcional (Do meu jeito, braille, desafios, conceitos, cada versão menos a Padrão) falha sozinha, com
  aviso. Erros completos vão para `backend/dados/erros.log` (`diario_erros.py`).
- **Rede de segurança**: `backend/testes/test_materiais_teste.py` passa TODOS os materiais de teste por TODAS as
  versões com uma IA de mentira. Rodar antes de qualquer entrega.
- Acessibilidade (auditoria automática com Playwright em 320 px): nada estoura a tela no painel do aluno, na
  Administração e no Compartilhar; caixas de marcar com 24 px; títulos das versões sem pular nível (h1 → h2).
- **Quem paga** (relatório do Ricardo): a escola particular paga; professor, aluno e família usam sem pagar. O
  Professor+ continua como porta de entrada (decisão do Gabriel).
- **Fases do relatório** (Ricardo, 02/11): 0 arrumar a casa → 1 custos (Nunes, Bechtinger) → 2 base, login e
  segurança (Szpigel) → 3 IA paga 24 h (Szpigel) → 4 piloto em escolas → 5 propaganda → 6 escala → 7 rede de
  professores. Regras: nada de gastar antes de saber os custos; nada de propaganda antes de 24 h no ar; nada de rede
  social antes do piloto. Relatório em `docs/pos-evento/`.

## Decisões de 02/11 (noite, 22h–23h): leitor de PDF testado de verdade e guia do professor
- O PyMuPDF (2.1) foi instalado aqui a partir do arquivo baixado pelo Gabriel (`hack/pymupdf-linux/`). Os testes com
  ele mostraram erros que o pdfminer escondia. Corrigido e coberto por testes em `test_materiais_teste.py`:
  caixas tracejadas viravam "figura" e o texto das questões virava imagem; **duas colunas** eram lidas linha a linha
  misturando as questões; tabela virava fração; sublinhado virava fração; ligadura "fi" trocava letras ("fci a");
  pauta em imagem pedia descrição; fundo de papel pautado; circuito sumia (fios longos); número de página "1 / 2".
- `pdfminer.six` e `Pillow` entraram nas dependências (o segundo leitor não existia na instalação do time).
- Na biblioteca do aluno, **uma** versão sugerida só (a "Do meu jeito", quando existe).
- Guia do professor com 15 telas reais em `web/guia-professor.html` (+ PDF para o WhatsApp e mensagem pronta).
- Repositório organizado: README novo com mapa, LEIA-ME por pasta, `docs/pos-evento/`, `docs/ideias/`.

## Decisões de 04/11 (pedido do time: versões bonitas, Libras, "para fora", inovar)
- **Visual das versões** (escolha do time: "misturar" editorial e pixel): capa com rótulo de disciplina e série
  (Departure Mono) e faixa do prisma; títulos com quadradinho pixel; **fórmulas como LaTeX** (MathML com a fonte
  Latin Modern Math, `web/assets/fontes/latinmodern-math.woff`, licença GUST/livre); **questões em cartões** com selo do
  número e alternativas em caixas; **caixas** de Definição, Exemplo, Atenção, Dica (com a preguiça) e Dados;
  **tabelas de verdade**; figuras numeradas; rodapé "Feito com a PRISMA". Nos temas de alto contraste, todo enfeite
  vira a cor do texto. Código: `backend/adaptador/tipografia.py` + `renderizador.py`. Regra: na dúvida, não mexe.
- Linha das versões: `0,47em` por letra (o "60ch" dava 68 letras na Atkinson).
- **Leitor**: tabela (PyMuPDF `find_tables`, texto pelo nosso leitor; Associe, linha do tempo e "Nome:" não são
  tabela); faixa do cabeçalho e linha de disciplina/série viram `Documento.rotulo`; ligadura dentro da letra;
  acento solto de LaTeX sem T1 ("Fra¸c˜oes"); "Atenção:" e equação centralizada abrem bloco próprio; subtítulo menor
  vira nível 3; índice da legenda pequena; PowerPoint com tabela e capa. Cache de leitura: `leitor-v9`.
- **Libras no site inteiro**: botão "Libras" na barra de acessibilidade e na barra de cada versão; carrega o VLibras só
  quando a pessoa liga; a escolha vale para as próximas páginas. O avatar ajuda, mas não substitui intérprete.
- **Página inicial**: seção "É isso que fazemos" com o **prisma animado** (a aula entra, seis versões saem) e uma
  produção de verdade (o PDF de Física e a versão padrão). Sem movimento quando a pessoa pede menos movimento.
- **Para fora da escola** (o time quer estudar isso como foco): **Raio-x** grátis como vitrine (página ou material,
  15 por dia, sem conta, endereço interno recusado), **selo** do raio-x (nota 80 ou mais; diz que é automático, com
  data), **API de parceiros** (`/api/v1/…`, chave criada na Administração, limite por mês, versões como rascunho) e
  **envio em lote** no painel do professor (um de cada vez). Páginas `raio-x.html` e `parceiros.html`.
  O e-mail de contato para parceiros ainda falta (o time decide).
- **Manual v1.2**: 58 critérios (P2.8 fórmulas, P4.6 tabelas, P5.5 Libras, P5.6 braille, P5.7 Do meu jeito, P5.8
  desafios, P6.5 questões em cartões). O curso continua com 10 passos (o certificado não muda); os passos 3 e 5
  falam de fórmulas, tabelas, Libras e braille.
- **"Banco de dados"** = fontes de pesquisa e materiais de teste (resposta do time). Terceira rodada de fontes em
  `docs/pesquisa/fontes.md` (VLibras, MathML, Lei 15.263, WebAIM 2026). Materiais novos em `materiais-teste/novos/`.
- Serviço de IA que saiu do catálogo (Groq escolhido em 02/11) não derruba mais o PRISMA: vira Gemini ou sem IA.

## Decisões de 05/11 (seminário do Gabriel, confiança, relatório, cópias)
- **Slides exportados como imagem** (seminário de química): a IA lia só a imagem de fundo, onde havia o texto
  "[INSERIR IMAGEM: …]" escondido sob a foto, e a foto nunca entrava. Agora a IA lê a página como o aluno vê, e cada
  foto do slide entra na versão no lugar da figura, com a descrição da IA para o professor conferir; figura sem foto
  separada é recortada pela caixa que a IA dá. Cache: `leitor-v10`, `pagina_escaneada_v2`.
- **O professor muda o que a IA fez**: "Pedido para a IA" (refaz o texto mais direto) e "Trecho por trecho"
  (reescreve à mão; vale em toda nova geração). `POST /api/materiais/{id}/ajustes`. A lista do painel guarda caixas
  abertas e rascunhos quando se redesenha.
- **Confiança**: quem usa vê frase calma e código curto ("código E4F2A1"); o detalhe (IA ocupada, 503, modelo) vai
  para o diário. Administração: "Diagnóstico do time" (Últimos problemas + "Modo do time neste navegador");
  `PRISMA_DETALHES_TECNICOS=1` liga para todos. "Testar a IA agora" só no modo do time. Desafios com pouco texto:
  aviso amigável, não erro.
- **Relatório do professor** (.zip: resumo, planilha, versões): botão no painel e, para o time, por professor na
  Administração.
- **Cópias de segurança** (`copia.py`): automática ao ligar e a cada 24 h em `backend/copias/` (14 últimas),
  `PRISMA_COPIA_PASTA` para Drive/OneDrive, baixar e restaurar na Administração. Guia: `docs/seguranca.md`.
- **Segurança**: cabeçalhos de proteção em toda resposta; a API `/api/v1/` não exige `X-Prisma` (usa a chave);
  link de leitura dos parceiros `/api/v1/abrir/{id}/{acesso}/…` (sem chave, pode ir em iframe).
- **Cursinho Exemplo** (`web/teste-plataforma/`): plataforma de mentira para testar a API e o raio-x (nota 4 x 100).
- **Teste com IA de verdade**: `testar-com-ia-de-verdade.bat` (o ambiente do Claude bloqueia o Google). Arquivos do
  time em `materiais-teste/do-time/` (fora do Git).
- Raio-x e guia à vista no topo da página inicial e no menu; exemplo repetido não aparece mais no raio-x.
- `renderizador.py` não rodava em Python 3.10/3.11 (barra invertida em f-string, desde o hackathon): corrigido e
  coberto por `test_compatibilidade.py`.
- A chave do Gemini foi colada no chat em 05/11: o exportador de conversas apaga chaves; o time deve **trocar a chave**.

## Decisões de 05/11 (Ricardo)
- **Todos do time usam o Claude**, não só o Gabriel. As regras acima valem para qualquer um.
- **O repositório `pibic68-stack/prisma` é público** (não privado, como dizia 02/11). Conferido em 05/11: nenhuma
  chave de IA, senha real, código de escola ou endereço de banco no histórico; o `.env` e `backend/dados/` ficam fora
  do Git. As senhas que aparecem em `backend/testes/` são de mentira.
- **Varredura da plataforma** em `docs/pos-evento/varredura-plataforma-2026-11-05.pdf` (gerador ao lado): 24 itens,
  plano em ordem. Decisões do RC sobre ela: a demonstração da página inicial **continua** com os nomes conhecidos
  (TEA, Protanopia) porque ajudam quem já sabe da própria condição; sugestão é mostrar a necessidade ao lado. A
  **fonte pixel nos botões fica** (o modo "Fonte para dislexia" já troca tudo para OpenDyslexic).
- **Sites de fachada para avaliar o raio-x** (`web/teste-plataforma/fachadas/`, pedido do Ricardo): 10 sites
  fictícios em 4 grupos (nota alta, meio, baixa e armadilhas), nota esperada em `fachadas.json`, conferida por
  `test_fachadas.py`. Achados: separa bem os extremos (100 e 9), mas a lista toda em foto ganha 58, a página
  "maquiada" (alt="imagem", letra em rem, contraste) ganha 100, app em JavaScript ganha 75 e uma página boa com
  detalhes perde o selo (74). Ideias de ajuste no `LEIA-ME.md` da pasta, para o time decidir.

## Decisões de 05/11 (Ricardo): proposta de design e animações
- **Mudanças de design vão como proposta pronta** (código testado num ramo) e quem aplica no `main` é o Gabriel,
  para não embaralhar o trabalho. Proposta e guia em `docs/design/LEIA-ME.md`.
- Proposta de 05/11: prisma com mais vida; fundo bege contínuo no "Como funciona"; laptop da Coruja em grafite com
  teclas; legendas de "Para quem" sem cobrir a animação; **cena do topo animada** (nuvens, brisa, ciclo de dia e
  noite de **12 minutos**; o carcará fica pousado, sem balão de fala). O voo do carcará foi
  testado e **tirado por enquanto** (Ricardo: ainda não estava no ponto); guardado em `docs/design/voo-do-carcara/`. Camadas geradas de `escola.jpg` por
  `docs/design/gerar_cena.py` (a imagem original não muda). "Pausar animações" deixa a cena de tarde, parada.
- Varredura de visual resolvida na mesma proposta: **um menu só** nas páginas públicas (Entrar fica com "Voltar ao
  site"), "a PRISMA" no site, ilustrações no Raio-x e em Parceiros, índice fixo no Guia, títulos e topo no celular,
  cena animada também na tela de Entrar. Falta: PDF do guia, fotos do guia e "o PRISMA" no `backend/` e em `docs/`.

## Decisões de 06/11 (prints do time: provas do ITA, revisão bibliográfica, Aprestamento)
- **Leitor de PDF** (cache `leitor-v13`): fontes do LaTeX sem tabela de letras (cmmi, cmsy, cmex, msbm e as
  "ComputerModernSans-Math") são traduzidas por documento: α, β, ℝ, ≠, |log|, matrizes (`\mat{1 & b ¦ b & 1}`, MathML
  `<mtable>`), frações dentro de frações, limites de ∑, segmento com traço (`\bar{AB}`, não vira fração). Também:
  hífen no fim da linha, palavras grudadas, espaço falso antes de acento, "Filosofia" (ligadura), figuras com fundo
  branco e com os rótulos, colunas calculadas só com letra de tamanho normal.
- **Títulos**: o título da versão é a disciplina ou o assunto (instituição, vestibular e fase vão para o rótulo);
  subtítulo em maiúsculas vira frase comum; seção numerada em negrito ("3. A camada…") é título.
- **Itens**: a) até i) viram uma lista só (múltipla escolha a–e continua em cartões); lista que já traz o número não
  ganha bolinha. Partes do "um pedaço por vez": uma por questão, ou a cada 320 palavras.
- **IA**: descrição de imagem didática (diz o tipo, as relações, os eixos e todos os rótulos; não resolve), com o
  enunciado de antes como contexto (`descrever_imagem_v4`); espaço reservado "[INSERIR IMAGEM]" sai da versão;
  PDF escaneado com fórmulas em LaTeX (`latex_para_marcacao`, `pagina_escaneada_v3`). Fórmula repetida em duas
  frases curtas não é mais erro da Leitura Fácil.
- **Mensagens para o professor passam confiança**: nada de "a IA não conseguiu" nem "IA indisponível"; diz o que
  aconteceu e o que fazer, com código curto (`diario_erros.para_pessoa`). `pipeline.mensagem_legivel`: fórmula legível
  (x⁴, a₁, √2) e plural certo. No painel, os avisos ficam agrupados por assunto, sem o código do Manual na frente.
- **Libras**: o VLibras 7 cria o botão em `#vlibras-access-wrapper` e o avatar em `#vlibras-app-root`; desligar fecha e
  esconde tudo. **"Pausar animações"** só aparece onde há animação.
- **Link público** (`tunel.py`): só cria link novo quando o túnel cai de verdade; a PRISMA ocupada ou a internet
  piscando não trocam o endereço.
- Raio-x das nossas versões geradas: 88 a 100. Página com login dá aviso claro no raio-x (antes, "erro 401").
- "a PRISMA" também no `backend/adaptador/` (relatório do professor incluído). Testes novos: `test_leitura_0611.py`.
- **Versões no computador** (Ricardo): a coluna continua com até 60 letras (P2.4), mas a letra cresce na tela
  grande (14% a partir de 1024 px, 26% a partir de 1440 px), e a coluna cresce junto; figura e tabela soltas passam da
  coluna; o cartão da questão cresce a própria borda. Celular e versão Letras grandes não mudam.
- Falta: "Convenções" das provas como lista; seta sobre AB (reta) se perde; testar com a IA de verdade
  (`testar-com-ia-de-verdade.bat`) e regerar o PDF do guia.

## Decisões de 05/12 (Ricardo): um mês depois, a IA testada de verdade
- Relatório `docs/pos-evento/a-prisma-um-mes-depois-2026-12-05.pdf` (gerador ao lado): resumo de tudo o que o time
  fez, situação da varredura de 05/11 (21 de 24 itens abertos; nada mudou desde 06/11) e teste da Leitura Fácil com
  o Gemini de verdade (4 materiais do time, 96 trechos, lidos um a um). 206 testes; 204 passam no Windows.
- **Achado principal:** no texto corrido a IA vai bem; em listas de exercícios só 51% dos trechos saem bons. Ela
  responde a questão ou dá o gabarito (11), tira a letra da alternativa ou o "( )" (12), troca trechos (8) e muda o
  sentido (5). 17% caem no plano B porque a IA **inventa "[M1]"** (o pedido de nova tentativa sempre fala dos
  marcadores) e a conferência recusa.
- **Correções grátis testadas numa cópia** (G1 a G4: dizer à IA que é exercício e que não responde; item curto
  fora da IA; "[M1]" só com fórmula e marcador inventado apagado; conferências de marca, números, trecho trocado,
  resposta vazada e acentos): 97% bons, 0 erros graves, 9 pedidos em vez de 63. Ainda não entraram na plataforma.
- IA paga para testes (preços de 05/12): ligar o faturamento do Gemini com limite de US$ 5 a 10 por mês (não treina
  com o conteúdo); depois testar o Claude Haiku 5.5 (US$ 0,10 e 0,50 por milhão de tokens) no banco de provas.
