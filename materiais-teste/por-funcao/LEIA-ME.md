# Materiais de teste por função (06/12; 6 e 7 em 07/12)

Cada arquivo testa uma função da PRISMA. Todos foram escritos pelo time, sem dados reais: podem ir para a IA gratuita.
Para refazer os PDFs: `python materiais-teste/por-funcao/gerar.py`.

Os testes automáticos (`backend/testes/test_atividade.py` e `test_criacao_ideias.py`) usam estes mesmos arquivos.
Os humanos usam a tabela abaixo: abra o painel do professor, faça o passo e confira o resultado.

## Arquivos e o que conferir

| Arquivo | Função que testa | Faça assim | Deu certo se… |
|---|---|---|---|
| `1-lista-com-gabarito.pdf` | Achar e separar o gabarito; responder e conferir na tela; selo | Envie para a turma. No cartão, abra **Respostas, gabarito e estudo**. Marque "Tirar o gabarito", "Os alunos podem conferir" e "Mostrar o selo". Salve e aprove. Entre como aluno. | A prévia mostra só "Gabarito · 1) b 2) …". O **Exemplo resolvido** (com "Resolução") continua na versão do aluno. O aluno não vê o gabarito nem na lista nem pelo endereço. Errar a questão 1 mostra "Ainda não"; errar de novo mostra a resposta. Imprimir (Salvar em PDF) mostra "( )" e linhas, sem caixas de tela. |
| `2-lista-resposta-inline.pdf` | "Resposta:" logo depois da questão; "Justifique suas respostas" não é gabarito | Envie e abra a caixa do gabarito. | O gabarito tem as questões 1 e 2. A frase "Justifique suas respostas" continua no material. A questão 3 continua inteira. |
| `3-lista-sem-gabarito.pdf` | Kit de estudo e gabarito proposto pela IA (precisa da IA) | Envie, ligue "Gerar o kit de estudo", salve. | Aparece a versão **Estudar** (cartões, mapa, resumo, 3 jeitos). O gabarito diz "proposto pela IA, confira" e o painel pede para conferir antes de aprovar. Nada no kit fala de dificuldade ou deficiência. |
| `4-material-com-barreiras.pdf` | Avaliador: nota, mapa da página, simulador de daltonismo, tempo | Em **Avaliar e criar**, avalie o arquivo. Abra "Mapa da página". Troque para "Deuteranopia". | Nota baixa (cerca de 40). Marcas em: título e aviso em maiúsculas, observação em letra miúda, parágrafo claro, gráfico. Tocar numa marca mostra a dica. Na deuteranopia, vermelho e verde do gráfico ficam parecidos (é por isso que só cor não basta). |
| `5-ordem-trocada.pdf` | Avaliador: ordem de leitura | Avalie e abra "Ordem de leitura". Use os dois botões de ouvir. | Avisa 1 trecho fora do lugar. "Como o leitor de tela lê" começa pela Parte 2; "na ordem da PRISMA" começa pela Parte 1. |
| `6-completar-lacunas.pdf` | Lacunas de completar (traço desenhado, inclusive grudado na palavra) | Envie e aprove. Entre como aluno e abra a versão Padrão. Depois, a Ouvir. | As 4 frases têm o espaço "______" (nenhuma some, nenhuma gruda na palavra: "na ______"). Na tela, cada lacuna é um campo; "Conferir as lacunas" mostra "Acertou X de 4". O Ouvir diz "lacuna" no lugar do traço. |
| `7-lista-gabarito-separado.pdf` + `7-lista-gabarito-separado-gabarito.pdf` | Gabarito em arquivo à parte (no envio ou depois) | Envie os dois juntos no mesmo envio (o nome liga um ao outro). Outra vez: envie só a lista e, no passo "Respostas e gabarito", envie o gabarito. | O cartão mostra 4 respostas: 01 b, 02 c (com a conta como explicação), 03 F, 04 a frase inteira. O gabarito nunca aparece para o aluno. A questão 02 não ganha "60" nem "10" como resposta. |
| foto de caderno (`.jpg` ou `.png`, do time) | Foto vira material (precisa da IA) | Tire uma foto de uma página de caderno escrita pelo time e envie. | Sai um material em blocos com o texto da foto; o cartão pede para conferir ("Textos da IA"). Sem IA, entra a imagem com um aviso. |
| tirinha (imagem, do time ou de domínio público) | Descrição quadro a quadro (precisa da IA) | Envie a tirinha num PDF ou como imagem. | A descrição diz "Quadro 1… Quadro 2…" com quem fala e o que diz, na ordem. |

## Pedidos para testar "Criar com a PRISMA" (precisam da IA)

Cole no campo "O que você quer?". Confira o que está em "Deu certo se".

| Pedido | Testa | Deu certo se… |
|---|---|---|
| "Uma ficha sobre frações com pizza, para o 4º ano, com 3 questões." | Material, desenho de pizza, gabarito da criação, "Faça com as mãos" | O pedido completo vem com "Incluir uma atividade com as mãos" marcado (fundamental). O PDF tem até 2 páginas, um desenho com número em cada fatia, "( )" nas alternativas e linhas na questão aberta. O gabarito aparece no cartão como "proposto pela IA ao criar, confira". |
| "Gráfico de barras com as chuvas de cada estação, para o 6º ano." | Desenho de barras | Barras com o número em cima de cada uma. |
| "Revisão de função do 1º grau para o 1º ano do ensino médio." | Fundamental × médio | "Faça com as mãos" vem desmarcado (médio). O professor pode marcar. |
| "Um vídeo curto explicando velocidade média com a fórmula v = d/t, para o 9º ano." | Vídeo e legenda para Libras | A narração fala por extenso ("distância dividida pelo tempo"), sem "=" ou "/". Se sobrar algo, aparece o aviso "A legenda pode ficar difícil para o avatar de Libras". No vídeo, o botão **Libras** abre o avatar (precisa de internet). |
| No cartão de um material pronto: **Criar a partir deste** → "5 questões parecidas" | Criar a partir de um material | O pedido mostra "A partir do material: …" e o conteúdo novo é do mesmo assunto. |

## Como a IA (o Claude) testa e como as pessoas testam

- **O Claude** roda os testes automáticos, abre as páginas num navegador sem tela, clica (errar, acertar, imprimir)
  e olha os prints. Faltou testar com a IA de verdade: o Google é bloqueado no ambiente do Claude.
- **Uma pessoa qualquer** (familiar, colega) faz a tabela de cima como aluno: consegue achar onde responder? entende
  "Ainda não. Leia de novo"? sabe que a resposta fica só no aparelho?
- **Um professor** (piloto) avalia: a prévia do gabarito deixa claro o que sai? o tempo estimado bate com a turma?
  as habilidades da BNCC sugeridas fazem sentido? (Confira o código no documento da BNCC: a IA pode errar.)
- **Quem usa leitor de tela** (NVDA no Windows, gratuito): na página do aluno, as alternativas são lidas com o texto
  ("a) 2")? o resultado do "Conferir" é anunciado?
