# Materiais já usados nos testes (registro, sem os arquivos)

Para a IA: antes de testar uma mudança no leitor ou na IA, rode os que estão marcados "na vitrine" e peça ao Gabriel os
que estão "só no computador" se a mudança mexer no tipo de material deles. Arquivo de terceiros nunca entra no Git:
fica em `materiais-teste/do-time/` (no computador do time) e só o registro fica aqui.

| Material | Origem | Onde está | Tipo e dificuldade | Erros que achou (e onde foram corrigidos) | Teste automático |
|---|---|---|---|---|---|
| Ciclo da água (texto, imagem de cores, áudio, vídeo) | time (hackathon) | `materiais-teste/` | 5º ano; texto, cores, mídia | conceitos que sumiam na Leitura Fácil ("condensação"); símbolos nas cores | `test_materiais_teste.py`, vitrine |
| 34 listas e fichas (Português, Matemática, História, Geografia, Química, Física) | time | `materiais-teste/listas/` | 6º ano ao EM; algumas escaneadas | duas colunas, tabela, ligaduras, "Hoje vamos" engolindo questões, título com "_" | `test_materiais_teste.py`, vitrine |
| Materiais novos de 04/11 | time | `materiais-teste/novos/` | fórmulas, tabelas, caixas | visual das versões | vitrine |
| Lista de Cálculo II | Gabriel (curso, 31/10) | só no computador | LaTeX: integrais, frações empilhadas, raízes | fórmulas montadas (leitor-v4 a v13) | não (fora do Git) |
| Fotossíntese | Gabriel (31/10) | só no computador | texto de aula com figuras | descrição de imagens | não |
| Relatório A1, Prática 2 | Gabriel (curso, 31/10) | só no computador | relatório acadêmico LaTeX: sumário, seções, tabelas | sumário saiu, "2.1 Título" vira subtítulo, parágrafo cortado pela página | não |
| Seminário de Química (slides exportados como imagem) | Gabriel (05/11) | só no computador | slide = imagem; foto escondida sob o texto | a IA lia só o fundo; fotos não entravam (pagina_escaneada_v2) | não |
| Provas do ITA (prints, 06/11) | Gabriel | prints no chat | LaTeX sem T1, matrizes, ∑, segmento com barra | fontes do LaTeX (leitor-v13), títulos, itens a)–i) | `test_leitura_0611.py` |
| ITA Química 2019, Física 2021, Matemática 2024 (PDF) | Gabriel (06/12), provas públicas | `materiais-teste/do-time/` (fora do Git) | provas inteiras | 9 erros (auditoria, seção 5): convenções, colunas, acento justificado, índice perto da figura, ⇌, estrutura química, maiúsculas | `test_leitura_0612.py` (pula sem os arquivos), vitrine com print |
| Exercícios de Desenho Técnico 2026 | Gabriel (06/12), lista de curso | `materiais-teste/do-time/` (fora do Git) | muitas figuras, quadro de desenhos, alternativas em imagem | figura repetida, questão lida como lista; **aberto:** alternativas em imagem | `test_leitura_0612.py`, vitrine sem print |
| 10 sites de fachada | time (05/11) | `web/teste-plataforma/fachadas/` | raio-x: nota alta, média, baixa, armadilhas | nota enganada pela "maquiada"; dicas sem lugar (06/12) | `test_fachadas.py`, `test_raiox_humano.py` |
| Banco de provas da Leitura Fácil (103 trechos) | time (05 e 06/12) | `backend/testes/banco_de_provas.json` | trechos de listas | resposta vazada, letra perdida, [M1] inventado, trecho trocado | `test_banco_de_provas.py`; IA real no computador |
| Listas de Física (9º ano, 1º, 2º e 3º EM) com gabarito em arquivo separado | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` (fora do Git) | alternativas com letra num selo, "01", fórmulas TeX, gabarito à parte | 1 parte só, ∫ como "Z", gabarito com números das contas (auditoria 9.1, 9.3, 9.8, 9.10) | `test_0712.py` (pula sem os arquivos), vitrine |
| Exercícios de partitura | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` | pautas finas, títulos em caixa, rodapé repetido | pauta sumia, títulos viravam imagem (9.5) | `test_0712.py`, vitrine |
| Notas de termodinâmica, PRISMA-slides | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` | apostila com faixa de cabeçalho; slides | faixa do cabeçalho virou figura (9.6), capa de slide | `test_0712.py` |
| Seminário (com nomes reais) | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` (nunca no Git) | slides exportados | sem erro novo | não |
| Print de exercício de completar, foto de caderno (tonicidade), tirinha | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` | lacunas, foto de celular, quadrinho | lacunas sumiam (9.7); viraram recursos: completar na tela, foto vira material, tirinha quadro a quadro | `test_0712.py`, `test_variacoes.py` |
| Prompt de animação (modelo do time) | Gabriel (07/12) | `materiais-teste/do-time/novos-0712/` | referência para o roteiro do vídeo | base do molde fixo e dos exemplos por área (9.12) | `banco-video/medir.py` |
