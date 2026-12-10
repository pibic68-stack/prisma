# Auditoria da plataforma (06/12/2026, atualizada na 4ª rodada)

Feita pela Coordenação no `main` de 05/12 (commit 8cb71f7) com o PyMuPDF de verdade. Os testes com a IA
real não rodaram aqui (o Google é bloqueado neste ambiente); os números da IA vêm do teste do Ricardo de 05/12.

## 1. Utilidade de cada função

Nota: **alta** (resolve uma barreira real e é usada), **média** (útil, mas pouco usada ou com defeito),
**baixa** (pouco efeito hoje). Ação: manter, melhorar, congelar (não investir até ter usuário) ou decidir.

| # | Função | Utilidade | Por quê | Ação |
|---|---|---|---|---|
| U1 | Cores do **site** | média (era baixa) | **Feito 06/12:** os 4 modos (trocavam 7 de 21 cores) viraram "Cores com sinais" (sublinhado, ✓ ✗ !, borda dupla no escolhido, foco tracejado) e "Ver como um daltônico vê" (simulador da página inteira, com aviso e botão de voltar) | testar com pessoas daltônicas |
| U2 | Legenda de cores e símbolos nas **imagens dos materiais** | alta | É onde a cor carrega informação ("a seta vermelha é a evaporação") | melhorar: o xadrez de símbolos sobre a água fica carregado (print `2-imagem-cores-ampliada`); testar com daltônicos |
| U3 | Leitura Fácil | alta | Núcleo da proposta. **G1 a G6 entraram em 06/12** (o teste do Ricardo com essas regras deu 97% bons) | medir com o banco de provas e a IA real |
| U4 | Ouvir (voz do navegador, lê fórmulas) | alta | Sem custo, sem IA | manter |
| U5 | Letras grandes (amarelo no preto) | alta | Baixa visão | manter |
| U6 | Do meu jeito | média | Junta os ajustes; pouca gente sabe que existe | manter; explicar no guia do aluno |
| U7 | Braille (.txt para o Braille Fácil) | média | Só serve a quem tem impressora braille; matemática ainda linear | manter escondido do aluno; matemática pelo CMU (C) |
| U8 | Libras (VLibras) | média | O avatar ajuda em palavras soltas; não substitui intérprete | manter como opção; não prometer mais que isso |
| U9 | Desafios para ir além | média | Bom para altas habilidades; qualidade da IA não medida | medir no banco de provas |
| U10 | Questões em cartões, fórmulas, tabelas, caixas | alta | Visual que o time pediu; raio-x das versões 88 a 100 | manter |
| U11 | Estrelas e sugestão do aluno | alta | **Feito 06/12:** média abaixo de 3 gera aviso no painel do professor (P9.4) | manter |
| U12 | Envio em lote, relatório do professor (.zip) | alta | Economiza tempo do professor; relatório serve ao piloto | manter |
| U13 | Raio-x e selo | média | **Feito 06/12:** A1 a A10 (seção 4); as armadilhas caem na faixa justa | Ricardo revisa os pesos; selo continua congelado |
| U14 | API de parceiros | baixa | Nenhum parceiro ainda | congelar |
| U15 | Painel da escola e pagamento "em breve" | baixa | Ninguém paga ainda | congelar |
| U16 | Família tira material do painel do aluno | baixa | Ninguém pediu | congelar |
| U21 | Guia para a família | média (nova) | **Feito 06/12:** a IA propõe 3 a 5 frases, o professor confere e pode reescrever; só a família vê | medir no piloto |
| U23 | Salvar em PDF | média (nova) | **Feito 06/12:** botão em toda versão; o PDF sai com todas as partes, sem a barra, uma questão por página e figura sem cortar | manter; o HTML continua sendo o principal |
| U22 | Esqueci a senha | alta (nova) | **Feito 06/12:** código de uso único, 24 h, pela escola ou pela Administração; derruba as sessões antigas | manter |
| U17 | Cena animada (dia e noite) | média | Marca e encanto; tem "Pausar animações" | manter |
| U18 | Mini curso e certificado | média | Bom para formar o professor; texto precisa seguir o manual v1.2 | revisar junto com a decisão 3 |
| U19 | Modo do time e diagnóstico | alta (para o time) | Esconde detalhes técnicos do professor | manter |
| U20 | Cópias de segurança | alta | Sem isso, um erro apaga o piloto | manter; ligar `PRISMA_COPIA_PASTA` no OneDrive |

## 2. Manual × plataforma (fidelidade)

**Feito 06/12:** cada critério de `padroes.json` ganhou `situacao` (e às vezes `situacao_nota`). O PDF do manual
(v1.3) mostra a coluna "Hoje" (✓ na plataforma, ½ em parte, ○ planejado) e o título "O que a PRISMA vai fazer
(planejado)" nos padrões ainda não construídos. Hoje: **45 na plataforma, 3 em parte, 10 planejados.**

| Critério | Situação | Por quê |
|---|---|---|
| P9.4 alerta de estrelas | na plataforma (06/12) | construído |
| P10.4 guia para a família | na plataforma (06/12) | construído |
| P8.1 conexões | em parte | pelo desafio "conexão" |
| P9.3 histórico | em parte | só "Gerar de novo" |
| P4.3 mesmo ícone | em parte | ícones da PRISMA são fixos; os do professor não são conferidos |
| P7.1 a P7.4, P8.2 a P8.4, P10.5, P5.2, P3.8 | planejado | ver `docs/ideias/` (fila B) |

## 3. Testes de hoje (2ª rodada)

- **217 testes, todos passam, nenhum pulado** (o FastAPI veio do computador do Gabriel, então os testes da API
  rodaram aqui). Novos: `test_banco_de_provas.py`, `test_leitura_0612.py` (ligadura, questão em letra maior),
  `test_escola_avaliacao.py` (alerta de estrelas, esqueci a senha, guia da família), `test_fachadas.py` (faixas novas).
- **Vitrine:** 34 materiais (todas as listas, os do time e 4 PDFs reais desta conversa, sem print), todas as
  versões; 0 com os erros já reclamados.
- **Achado e corrigido:** na Geografia 1ª série as questões em letra maior viravam título; a caixa "Hoje vamos"
  listava as questões e elas não viravam cartões. Agora viram cartões (print `versao-geografia_1em_lista-universal`).
- **Banco de provas da IA:** 7 casos com a resposta ruim que a IA deu em teste real e uma resposta boa. A
  conferência pega as 6 ruins que dá para pegar (o marcador inventado é apagado) e aceita as 7 boas.
- **Prints do site de verdade** (servidor local, demonstração): página inicial normal, com sinais e no simulador;
  esqueci a senha; alerta de estrelas no painel do professor; guia na conta da família. Prints das versões com as
  fontes de verdade e a página inteira (rolar dentro da moldura; clique amplia).
- **Ainda sem conferência automática:** a IA real (Google bloqueado aqui). Rodar `testar-com-ia-de-verdade.bat`.

## 4. Raio-x: ajustes de 06/12

| # | Ajuste | Por quê |
|---|---|---|
| A1 | alt genérico ("imagem", "foto", nome de arquivo) conta como sem descrição | a maquiada passava com alt="imagem" |
| A2 | letra em rem e em também é conferida (abaixo de 12 px) | 0.65rem passava |
| A3 | novo item "Conteúdo em texto, não só em imagem" (peso 5) | a lista em foto ganhava nota média |
| A4 | pesos: imagem 3 → 5, vídeo com legenda 2 → 4, zoom 2 → 3, frases 2 → 3, justificado 1 → 2 | barreiras que impedem o acesso pesam mais que detalhes |
| A5 | contraste (peso 4), só quando a cor e o fundo estão na mesma regra de CSS (ou no body) | cinza-claro no branco passava; fundo herdado não dá para saber sem o navegador |
| A6 | zoom travado pelo CSS (`touch-action` sem pinch-zoom) | a maquiada travava o zoom assim |
| A7 | `font-variant: all-small-caps` conta como maiúsculas; `text-transform: uppercase` só reprova no texto corrido | a maquiada usava small-caps; a "injusta" perdia ponto por uma etiqueta |
| A8 | vídeo que toca pelo JavaScript (`.play()`) conta como autoplay | a maquiada fazia isso |
| A9 | link com `title` ou `aria-label` vago ("link") continua vago | "clique aqui" com title="link" passava |
| A10 | página quase vazia que depende de JavaScript: no máximo 40 e sem selo, com aviso | o raio-x não vê o conteúdo |
| + | mais de um h1 não reprova (a regra pede h1 e nenhum nível pulado) | a WCAG não exige um h1 só; a "injusta" perdia o selo |

Resultado nos sites de fachada (justa → nota): Girassol alta → 100; Trilha alta → 100; Blog alta → 97; Editora
média → 79; Colégio antigo baixa → 32; EAD baixa → 23; Lista em foto baixa → 48; Maquiada baixa → 40 (era 100);
App em JavaScript baixa → 40 (era 75); Injusta alta → 92 (era 74). Todas na faixa justa.

## 5. Provas do ITA e desenho técnico (3ª rodada, 06/12)

Materiais em `materiais-teste/do-time/` (fora do Git). Antes → depois, com o PyMuPDF de verdade:

| Material | Erro achado | Agora |
|---|---|---|
| Desenho técnico | o quadro com 6 desenhos virava 6 figuras **e** o quadro inteiro (20 figuras, ordem trocada, repetição) | o quadro é uma figura só (9 figuras no total) |
| Desenho técnico | "2)", "3)", "4)" lidos como lista: sem cartão de questão e sem parte própria | 4 questões em cartão, uma por parte |
| Desenho técnico | alternativas da questão 1 dentro de uma imagem | **aberto** (frente IA: transcrever, decisão 06/12) |
| ITA Matemática 2024 | "Convenções" lidas como tabela, e a barra de AB (segmento) se perdia | lista com 10 itens, com a barra |
| ITA Matemática 2024 | lista das pontes em 3 colunas lida linha por linha | lista na ordem das colunas (como o autor escreveu) |
| ITA Matemática 2024 | "seta sobre AB" (reta) | o próprio PDF não tem a seta (conferido na imagem); não é erro |
| ITA Física 2021 | "frequˆencia", "iminˆencia" (texto justificado: o acento não cobre a letra) | "frequência", "iminência" |
| ITA Física 2021 | v_A virava "v" e î virava "i" (o índice e o chapéu sumiam junto da figura ao lado) | ⟦\vec{v}⟧⟦_{A}⟧ e î |
| ITA Química 2019 | seta de equilíbrio (fonte MT Extra) sumia: "2A(g)  B(g)" | "2A(g) ⇌ B(g)"; também letras da fonte Symbol |
| ITA Química 2019 | fórmula estrutural do triacilglicerídeo virava letras soltas no enunciado | figura |
| ITA Química 2019 | parte 1 só com "AS QUESTÕES NUMÉRICAS…" em maiúsculas | frase comum, junto da questão 1 |

Testes novos: `test_leitura_0612.py` (classes `TestProvasDoITA` e `TestDesenhoTecnico`; pulam se os arquivos não
estiverem em `do-time/`). **229 testes passam.** Prints das provas do ITA na aba "Auditoria e testes" do painel
(provas públicas). A lista de desenho técnico não ganha print (não é nossa).

## 6. Raio-x: uma pessoa seguindo as dicas (4ª rodada, 06/12)

Simulação em `backend/testes/humano_raiox.py`: a pessoa entrega a página, lê o relatório e muda **só o que as dicas e os
exemplos mostram**, ao pé da letra. Teste: `test_raiox_humano.py`.

| Achado da simulação | Correção |
|---|---|
| Dica de zoom falava da meta viewport, mas a trava era `touch-action` no estilo: seguir a dica não resolvia | a dica diz onde está a trava (meta ou estilo) e mostra a declaração |
| "Letra de 10.4 px": a pessoa procura "10.4px" e não acha (estava escrito `0.65rem`) | mostra a regra como está escrita: `body { font-size: 0.65rem } (10,4 px)` |
| Maiúsculas por `font-variant: all-small-caps` apareciam como "0 trechos" | diz a regra de estilo e manda apagá-la |
| Contraste: a dica mandava usar #1E2235, que no fundo rosa (#FF2E63) dá 4,4:1 e continua reprovado | sugere, em cada combinação, a cor que passa NAQUELE fundo, com a razão |
| Vídeo que toca pelo JavaScript: "deixe apertar o play" sem dizer onde | mostra a linha do script com `.play()` |
| Campos e botões sem rótulo: exemplos "text", "<button>" (impossível achar) | a tag como está no código (`<input type="text" placeholder="Nome completo">`) e "o 2º botão da página" |
| Títulos: corrigir o pulo h3 → h5 criava um novo pulo h1 → h3 (precisava de duas rodadas) | passo a passo numa rodada só: "acrescente um h1", "troque h3 por h2", "troque h5 por h3" |
| Link sem texto: "(link vazio)" | `<a href="…"> (link sem texto)` |
| Página só de imagens era tachada também de "montada por JavaScript" | o item de JavaScript só vale quando não há imagens explicando o pouco texto |
| Números com ponto ("17.2", "1.7:1") | vírgula |

Resultado: seguindo as dicas uma vez, **todas as páginas ruins e armadilhas chegam a 100** (antes: 23 a 79). A única
que não sobe é a "montada por JavaScript", que exige mudar a tecnologia do site (a dica diz isso).

## 7. Avaliar e criar (4ª rodada, 06/12)

- **Avaliador do professor** (`/api/professor/avaliar`, painel do professor): raio-x do material, nível de leitura
  (Flesch adaptado ao português, com ajuste por palavras longas; é estimativa), palavras para o glossário, conferência
  pedagógica com a IA (questão ambígua, resposta no enunciado, pedido confuso), histórico do mesmo material e
  "consertar com um clique" (a nota da versão que a PRISMA gera e o arquivo posto em "Enviar material"). Print:
  `site-professor-avaliador`. Achado no print: a lista de Geografia do 1º EM saía "muito fácil (até o 5º ano)" porque
  as frases são curtas; agora as palavras longas puxam a faixa para cima e o texto diz que é estimativa.
- **Criar material**: pedido do professor → pedido completo (o que a PRISMA supôs, perguntas, o que ela não faz) →
  o professor confirma → a IA escreve em blocos → a PRISMA monta o PDF (até 2 páginas, desenhos próprios: ciclo,
  etapas, linha do tempo, comparação) → raio-x da própria PRISMA (do PDF e da versão Padrão) → abaixo de 90, a IA
  corrige os itens reprovados (até 3 vezes) → rascunho no painel. Achado: material sem título reprovava em
  "estrutura"; agora toda parte começa com título ("Para começar", "Para praticar").
- **Criar vídeo**: roteiro (até 60 s, 4 a 6 cenas) → vídeo em cartões (desenho, texto de tela, narração pela voz do
  aparelho, legenda, pausar, voltar, velocidade, sem animação para quem pede menos movimento) + o roteiro em PDF,
  que vira as versões de sempre (quem não assiste lê). Versão "Vídeo" no manual.
- **Ainda não testado com a IA de verdade** (o Google é bloqueado aqui): a qualidade do texto, das questões e do
  roteiro depende do Gemini. Pedido na caixa do Ricardo (frente IA).
- Testes: `test_criacao.py` (pedido, material com nota ≥ 90, vídeo, avaliador com histórico, limite de 2 páginas).

## 8. Atividade, gabarito e reanálise do site (5ª rodada, 06/12)

### 8.1 Funções novas (utilidade)

| # | Função | Utilidade | Por quê | Ação |
|---|---|---|---|---|
| U24 | Responder na tela + conferir (M1) | alta | Toda lista vira atividade sem papel; a resposta fica só no aparelho (nada guardado no servidor) | medir no piloto se o "tente de novo" ajuda ou irrita |
| U25 | Gabarito do professor (V5) | alta | Professor sempre tem; aluno só com liberação, **conferido no servidor** | manter; nunca relaxar o teste de vazamento |
| U26 | Kit de estudo (cartões, mapa, resumo, 3 jeitos) | média | Uma chamada à IA; só quando o professor liga | medir a qualidade com a IA real (Ricardo) |
| U27 | Selo opcional (V7) | baixa | Bonito, mas falsificável até ter link de conferência | manter opcional; link na versão pública |
| U28 | Acessibilidade dos materiais na escola (V8) | média | Mostra barreiras por mês e turma, nunca alunos | manter; congelado até a escola usar |
| U29 | Avaliador: mapa da página, ordem de leitura, daltonismo, tempo, Bloom, BNCC, comparação (V1 a V6) | alta | O professor vê ONDE está o problema e o que melhorou | conferir com professores de verdade |
| U30 | Criar: gráficos (barras, pizza, reta, mapa), faça com as mãos, gabarito da criação, criar a partir deste (D2, M1 a M3) | média | Só funciona com IA; sem teste real ainda | Ricardo testa com os pedidos de `materiais-teste/por-funcao/LEIA-ME.md` |
| U31 | Libras no vídeo (D3) | média | Avatar sinaliza a legenda; a IA escreve a narração sem símbolos e um verificador refaz uma vez | testar com uma pessoa surda antes de prometer |

### 8.2 Ponderação: o que ficou mais simples (pedido "coeso e prático")
- **Uma caixa só** no cartão do material: "Respostas, gabarito e estudo" (gabarito, conferir, PDF dos alunos, kit,
  selo). Antes eram 5 ideias soltas.
- **Uma chamada à IA** para o kit inteiro (gabarito proposto, cartões, mapa, resumo, 3 jeitos).
- **"Faça com as mãos" (M2)**: não é sempre. A IA sugere ligado no fundamental e desligado no médio; o professor
  confirma no pedido. No avaliador é só uma sugestão, sem botão. Motivo: atividade concreta em toda ficha de
  ensino médio vira ruído.
- O conferir **não dá nota**: diz "Certo", "Ainda não" e, na 2ª vez, a resposta. Questão aberta mostra a resposta
  esperada. Assim não vira prova escondida.

### 8.3 Defeitos achados e corrigidos nesta rodada (testando como IA e como pessoa)
1. "Resposta:" (singular) abria uma região de gabarito e **engolia as questões seguintes**. Agora só título, linha
   só com "Gabarito/Respostas" ou linha que já começa com "1)" abre região; o resto é a resposta da questão de cima.
2. "Resolução:" de um **exemplo resolvido** antes das questões continua no material (teste próprio).
3. Lista de questões numeradas ("1) … 2) …") virava lista comum, sem cartão; "Resposta:" grudava no enunciado.
   Agora cada questão vira cartão (`leitor-v18`).
4. Título "Lista de frações (6º ano)" em letra grande virava rótulo, e "Exemplo resolvido" virava o título. Agora a
   maior letra do topo é o título.
5. Na tela, as alternativas apareciam duas vezes; o resumo ficava depois do rodapé e saía na impressão; o "( )" da
   impressão entrava dentro da caixinha da letra. Corrigidos e olhados nos prints.
6. A biblioteca listava a versão Gabarito para o aluno. Agora some da lista e o endereço direto dá 404.
7. "Para praticar" saía duas vezes no material criado com "Faça com as mãos".
8. No mapa da página, marcas de linhas vizinhas se sobrepunham (não dava para tocar). Agora viram uma região só.

### 8.4 Manual × plataforma
- P10.9 novo (gabarito do professor); P10.8 descreve o avaliador completo; versões "Estudar" e "Gabarito" no Manual.
  Manual **v1.5, 61 critérios**; PDF e aba Instruções regerados.
- Divergência que continua: P8 (conexões entre disciplinas) e P9.2/P9.3 seguem "planejados". O kit de estudo ajuda
  P7 (do concreto ao abstrato, com "3 jeitos"), mas não muda a situação de P7 sozinho.

### 8.5 Acessibilidade por perfil (o que conferir com pessoas)
| Perfil | Bom hoje | Risco | Conferir |
|---|---|---|---|
| Aluno | Cartões grandes, alternativa com texto para o leitor de tela, retorno anunciado (`aria-live`), resposta guardada no aparelho | Página longa com caixa em cada questão; "Do meu jeito" com "um pedaço por vez" ainda não testado com as caixas | NVDA e celular a 390 px |
| Professor | Uma caixa com prévia do que sai; tudo pede confirmação; gabarito editável | Muitas caixas no cartão do material (já são 6 tipos) | professor do piloto acha tudo sem ajuda? |
| Família | Só vê gabarito se o professor liberar | Não sabe que a criança pode conferir na tela | frase no guia da família (B) |
| Escola | Tabela com legenda, nada de aluno, explicação do que a nota mede | Nota 100 em tudo pode parecer "não mede nada" | mostrar o que mais aparece para corrigir |
| Administração | Só no computador ou com senha | Na nuvem, ver `docs/versao-publica.md` | — |

## 9. Blindagem de 07/12 (postura nova: causa geral + variações)

Regra (07/12): todo defeito é corrigido pela causa geral; ganha 3 variações + 1 caso vizinho em
`backend/testes/test_variacoes.py` (66 casos) e os casos dos materiais novos em `test_0712.py` (23). Cache do leitor `leitor-v32`.

| # | Defeito (material) | Causa geral | Correção | Variações cobertas |
|---|---|---|---|---|
| 9.1 | Lista de Física em 1 parte só; "01 Texto" não virava questão | numeração decidida linha a linha | `leitores.normalizar_enumeracao`: decide pela sequência no documento inteiro (`_em_sequencia`) | "01", "1-)", "1.", "Questão 1", número sozinho na linha |
| 9.2 | Fórmula derrubava a produção | "²" passa por `isdigit` e a busca voltava vazia | `<mo>` + try/except em `para_html` | ², ³, ¹ isolados; `m` vazio |
| 9.3 | ∫ saía "Z"; "R₁ = 2 Ω" em minúscula | fonte TeX pelo nome exato; fórmula tratada como frase | `familia_tex` por papel (oml, oms, omx, msbm); `_palavras_de_verdade` | Latin Modern, CM, AMS; fórmula em linha de maiúsculas |
| 9.4 | Letras das alternativas em azul ganhavam "(■)"; cabeçalho espaçado ganhava legenda | cor como dado, não como estilo | `_cores_da_linha`: marcador colorido no começo = selo; faixa em maiúsculas/espaçada = estilo | a), (a), A –, faixa colorida |
| 9.5 | Partitura: pauta sumia; títulos viravam imagem; rodapé repetido | desenho baixo (< 40 pt) descartado; moldura da folha como figura | `regioes_de_desenho`: h ≥ 12 com n ≥ 8; moldura da folha fora; título em caixa não é figura; `_tirar_rodapes` | pauta, régua, linha de tempo, quadro de palavras (≤ 2 palavras em figura baixa) |
| 9.6 | Faixa do cabeçalho da apostila virou figura (regressão do 9.5) | escapava só pela altura | regra pela posição (y0 < 15% da altura, largura > 60%) | cabeçalho alto, baixo, colorido |
| 9.7 | Lacunas sumiam ("era o , considerado") | traço desenhado não é texto | `leitor_pdf._lacunas` → "______"; na tela, completar com "Acertou X de N"; no áudio, "(lacuna)" | traço, sublinhado, pontilhado; `\frac{.}{.}` não é fração |
| 9.8 | Alternativas com a letra num selo ("a Uma panela") | a letra vem separada do texto | `_alternativas_nuas`: âncora em b, c, d sozinhas, até 3 blocos depois da questão | maiúscula, minúscula, depois de figura; falso positivo "vitamina a e b e c" |
| 9.9 | Áudio lia gráfico e números soltos | rótulos de eixo e comandos do TeX iam para a fala | `ruido_falado`, `rotulos_de_figura`, `marca_trecho`, aviso RUIDO_FALADO | eixo, legenda, número de equação, `\cmd` |
| 9.10 | Gabarito em arquivo: números das contas viravam marcadores; "V" e "A" barrados; "b,"; artigo "A" em questão aberta; "(◇)" | leitura do gabarito confiava em toda linha com número | `ler_gabarito_arquivo` com `INICIO_RESPOSTA`, `MARCA_RESPOSTA`, `LETRA_RESPOSTA`, `VF_RESPOSTA`; corta antes de "gabarito"; tira símbolos de cor | 5 listas de Física com gabarito separado |
| 9.11 | Turma nova só aparecia depois de recarregar | cada seletor carregava uma vez | eventos `prisma:turmas`/`prisma:materiais`; seletores `seletor-turma-criar` se refazem e guardam a escolha | criar turma, apagar turma, trocar de aba |
| 9.13 | Lacuna sumia quando o traço encostava na última letra ("na____"); depois, "na______" grudado | a borda da letra sobre o traço contava como sublinhado | letra "em cima" = mais da metade sobre o traço; 1 letra na ponta com traço longo ainda é lacuna; espaço entre palavra e lacuna | traço dentro da letra, borda encostando, com espaço, vírgula depois; vizinho: palavra sublinhada continua palavra. Achado no material próprio `por-funcao/6-completar-lacunas.pdf` (bateria de 07/12) |
| 9.14 | Avaliador mostrava "5 questão(ões)"; 26 textos com plural entre parênteses (painel, progresso, relatório, braille) | cada texto improvisava o plural | um jeito só: `modelo.n_de` (Python) e `Prisma.n` (site, em `acessibilidade.js`); teste de guarda `test_plural_sem_parenteses_no_codigo` lê os textos entre aspas de todo o código | 0, 1, 2, 11; o guarda achou 1 que a busca manual não viu |
| 9.15 | Link para `professor.html#criar` (ou o botão voltar) não trocava a aba | a aba só era lida ao abrir a página | `hashchange` em `professor-inicio.js` | link, voltar, aba inválida no endereço (fica a atual) |
| 9.16 | **Aberto (Construção):** o avaliador mostra caminhos de arquivo ao professor ("imagens/img-002.png") | mensagem do raio-x usa o nome interno | trocar por "a imagem 2 (página 1)" | print `site-professor-avaliador.jpg` |
| 9.12 | Vídeo: cenas vazias e desconexas | IA simples sem molde | `TIPOS_CENA`, `consertar_cenas`, `EXEMPLOS_ROTEIRO` por área, `desenhos.py` (67), destaque na biblioteca | 5 áreas em `ferramentas-do-time/banco-video/casos.json` |

**Bateria por perfil (`test_perfis_0712.py`, 12 casos):** refazer e aprovar 2 vezes não duplica; refazer depois de
publicado não deixa meio-termo; ajuste não apaga outro ajuste; depois de publicado, mudar é recusado com motivo (409);
outro professor não vê nem apaga; aluno de outra turma não vê; aluno não lê revisão nem guia; família só tira do
próprio aluno; avaliar 2 vezes substitui; apagar material limpa biblioteca, avaliações e pasta; remover aluno fecha o
código da família; escola só lê; administração conta certo e não mostra senha. Nenhum defeito de produto achado
(1 erro era do próprio teste). Os materiais próprios 6 e 7 de `por-funcao/` acharam o 9.13.

**Não testado aqui:** nada com a IA de verdade (o Google é bloqueado no ambiente do Claude do Gabriel). Fica com o
Ricardo: `foto_material_v1`, `descrever_imagem_v5`, `glossario_v1`, `criar_roteiro_v4`, `kit_estudo_v1`.

## Segurança (varredura de 10/12, Claude do Ricardo)

Corrigido no ramo `claude/website-security-audit-bb79d1`. Variações em `backend/testes/test_variacoes.py`, seção
"segurança". O relatório completo, com o passo a passo de cada ataque, ficou fora do Git: o repositório ainda é público.

| # | Defeito | Causa geral | Correção | Variações cobertas |
|---|---|---|---|---|
| S1 | A Administração do PC confiava em "pedido sem cabeçalho de proxy" | o servidor aceitava pedidos de qualquer site (CORS aberto em tudo) e não conferia de onde vinha o pedido | CORS só nas rotas abertas (parceiros, raio-x, selo); "próprio computador" exige Host local, Origin local e Sec-Fetch-Site da própria página | Origin de fora, Sec-Fetch-Site cross-site, Host de fora (DNS rebinding), Origin null; vizinho: admin.html local e raio-x de parceiros |
| S2 | Senha da Administração sem limite | o limite de tentativas existia só no login | 8 erros por endereço e 40 no total em 15 min; senha com menos de 16 caracteres não abre | 8, 9 e 12 chutes; troca de endereço; senha curta; vizinho: senha certa de outro endereço |
| S3 | Login com limite só por endereço; senhas fracas aceitas | o limite não olhava a conta; no Docker o endereço vinha do cabeçalho que o visitante escreve | 20 erros por conta por hora; senha nova com 10+ e sem as óbvias; Docker confia só na rede interna | 20 endereços contra a mesma conta; 5 senhas fracas; vizinho: outra conta não tranca |
| S4 | Conta grátis + IA sem limite gastavam a cota do Gemini | o limite de 20 por hora valia só para o envio e ficava na memória | um contador no banco para envio, criação e avaliador; 10 contas sem código por dia por endereço | envio + criação + avaliador; grátis e Professor+; vizinho: contas com código da escola |
| S5 | Códigos de turma podiam ser varridos; a turma trancava | cada código novo ganhava tentativas novas; a resposta dizia se a turma existia | 30 códigos errados por hora por endereço; mesma resposta para código e figurinha; 40 erros por turma; botão "Destravar" | 30, 31 e 45 códigos; destravar; vizinho: outro professor não destrava |
| S6 | Restaurar cópia escrevia fora da pasta no Windows | a conferência barrava ".." mas não a letra de disco | recusa ":" e "\"; confere o destino final; zip-bomba recusada | C:, barra invertida, "..", caminho absoluto, zip-bomba |
| S7 | `/docs` mostrava todas as rotas a qualquer um | padrão do FastAPI | `/docs` e `/openapi.json` só no computador do time | /docs, /openapi.json, /redoc; vizinho: local abre |
| S8 | Demonstração pública misturava os envios de todos | uma conta para todos os visitantes | o que visitantes criam some depois de 1 hora; aviso na tela Entrar | material velho, aluno de visitante; vizinho: materiais de teste e alunos fictícios ficam |
| S9 | Na Vercel, pedidos ao mesmo tempo apagavam o que o outro gravou | cada pedido regravava a pasta inteira sem conferir a versão | pedido que muda dados: um por vez (trava do Postgres); leitura grava só se ninguém gravou no meio | leitura no meio de uma gravação; vizinho: grava quando ninguém gravou |
| S10 | Raio-x podia ser levado à rede interna | conferia o endereço e conectava de novo pelo nome | conecta no endereço conferido; recusa faixas que não são da internet (100.64/10, ::ffff:127…) | 4 endereços disfarçados; vizinho: endereço público |
| S11 | Arquivo feito para travar os leitores de PDF e PowerPoint | nenhuma conferência antes da leitura | `adaptador/inspecao.py`: assinatura, zip-bomba, macro, XML com entidades, bomba de pixels e leitura de ensaio em outro processo com tempo limite | 8 arquivos danosos e o que demora demais; vizinho: 2 PDFs, 1 PowerPoint e 1 texto do time passam |
| S12 | Bibliotecas sem versão fixa | requirements com ">=" | versões fixas; osv.dev em 10/12 sem falhas conhecidas | — |
