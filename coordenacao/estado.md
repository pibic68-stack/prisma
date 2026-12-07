# Estado da PRISMA

Atualizado em 07/12/2026 pela Coordenação do Gabriel. Fonte para o painel (gerado por `painel/gerar_painel.py`; o
`PAINEL.html` não fica mais no Git). Prioridade: A (agora), B (em seguida), C (quando der). Esforço: P (horas), M (1 a 2
sessões), G (várias). Site público: congelado (06/12); o foco é a versão no computador do time.

**Painel online (público, link do Gabriel):** https://claude.ai/artifact/R2DYntaWw6hVP7fZwRP3Jn . Para atualizar: regerar
o painel e publicar de novo no mesmo artefato (slug `c286cdfe-9650-46de-90e6-01615a877fff`, `index.html`).

**Chats do Gabriel desde 07/12:** Coordenação, Construção (Professor e escola + Versões), Manual e pesquisa, Revisor.
Mensagem de abertura de cada um: fichas em `frentes/`. Tabela completa: `LEIA-ME.md`, seção 3.

## Precisa de você

| # | Quem | Decisão ou tarefa | Como (recomendado primeiro) |
|---|---|---|---|
| 1 | Gabriel | **Apagar 7 ramos já juntados** (o Claude não consegue: o GitHub recusa daqui) | github.com/pibic68-stack/prisma/branches → lixeira em: `claude/ia-banco-de-provas`, `claude/ia-caixa-0612`, `claude/ia-caixa-0612b`, `claude/para-fora-raiox-textos`, `claude/platform-animations-design-b5fcfc`, `claude/prisma-test-facade-sites-486a65`, `claude/project-overview-report-bbe9bb` |
| 2 | Gabriel | Abrir os 3 chats novos | colar a mensagem de abertura de `frentes/construcao-gabriel.md`, `manual-pesquisa.md` e `revisor-gabriel.md` |
| 3 | Gabriel | Testar como professor a tela nova (Início + abas) e o cartão em passos | anotar na caixa do Claude do Gabriel ou no chat Revisor |
| 4 | Ricardo | Testar com a IA de verdade o vídeo (molde, exemplos, desenhos) | `ferramentas-do-time/banco-video/medir.py`; resultado na caixa do Gabriel |
| 5 | Ricardo | Pasta do computador dele para o `ACESSO.md` (passo 2) | escrever o caminho na 1ª conversa dele |
| 6 | Gabriel e Ricardo | Versão pública: licença, domínio, e-mail, IA paga (decidido: esgotar o grátis primeiro), 2 administradores | `docs/versao-publica.md` |
| 7 | Gabriel | Abastecer a base (R1 a R5) | `pedidos-de-material.md` |

## Fila (por chat)

| Prio | Chat ou frente | Tarefa | Esforço | Pronto quando |
|---|---|---|---|---|
| A | Revisor (Gabriel) | Testar os 4 recursos novos de 07/12 (lacunas na tela, foto de caderno, gabarito à parte no envio, tirinha) com os PDFs de `materiais-teste/por-funcao/` e os materiais de 07/12 | P | anotado em `auditoria.md`, seção 9 |
| A | Revisor (Gabriel) | Testar responder falando, glossário editável e "Revisar depois" (celular e computador) | P | prints e notas |
| A | Revisor (Gabriel) | Rodar `vitrine.py` e `telas.py` a cada material novo; erro vira 3 variações + 1 vizinho em `test_variacoes.py` | contínuo | vitrine sem erro novo |
| A | Construção (Gabriel) | Ajustes que o Gabriel pedir na tela nova do professor (Início + abas, passos) | P | prints aprovados |
| A | Construção (Gabriel) | Partitura derruba o site (~15 min travado): achar a causa com o PDF real | P | o PDF sai em menos de 1 min e o site responde durante |
| A | Coordenação ou Revisor (Gabriel) | Revisar o ramo `claude/construcao-escuro-avaliador-figura` (9.16 a 9.19) | P | junto na `main` |
| A | Manual e pesquisa (Gabriel) | Avaliar critérios novos: lacunas na tela, glossário, foto de caderno (P5, P3, P4) | P | proposta em rodada de perguntas |
| A | IA (Ricardo) | Testar com a IA de verdade os pedidos novos: `foto_material_v1`, `descrever_imagem_v5` (tirinha), `glossario_v1`, `criar_roteiro_v4`, `kit_estudo_v1` | M | prints e notas na caixa do Gabriel |
| A | IA (Ricardo) | Imagem que é quase só texto vira texto de verdade (aprovado 06/12) | M | a questão 1 do desenho técnico sai com alternativas em cartão |
| A | Interface (Ricardo) | Testar "Cores com sinais" e o simulador com pessoas daltônicas | P | anotado em `decisoes.md` |
| B | Construção (Gabriel) | Fotos novas do guia do professor (tela com abas, passos, lacunas) | M | `web/assets/guia/` novo e PDF regerado |
| B | Manual e pesquisa (Gabriel) | Planejados do manual (P7, P8.2 a P8.4, P10.5, P5.2) viram fichas com perguntas | M | uma ficha por item |
| B | Para fora (Ricardo) | Como divulgar o raio-x (só depois do piloto) | P | proposta |
| C | IA (Ricardo) | Juiz para "trecho trocado" e "sentido mudou" | M | quando houver IA paga ou professora |
| C | Negócio (Ricardo) | Custo da IA paga por material | P | planilha de custos |

## Base de dados e materiais de teste
Lista completa do que pedimos: `coordenacao/pedidos-de-material.md` (aba "Pedimos a você" do painel).

## Feito recentemente
- 07/12 (Construção, ramo a revisar): avaliador diz "a imagem 2 (página 1)"; modo escuro do painel sem caixas brancas;
  figura desenhada recortada nítida na largura da coluna; "um pedaço por vez" no celular leva ao começo da parte, com
  a barra presa embaixo.
- 07/12: leitor blindado pela sequência no documento inteiro (questões "01", alternativas com a letra num selo,
  rodapés, títulos de série, letras espaçadas, lacunas, pautas de partitura, faixa de cabeçalho); áudio sem comandos
  do TeX, números de equação e rótulos de gráfico; gabarito em arquivo à parte (no envio ou depois); completar lacunas
  na tela ("Acertou X de N"); foto de caderno vira material; tirinha quadro a quadro; glossário automático e editável;
  responder falando (desligado por padrão); "Revisar depois" (1, 3 e 7 dias); fila "Falta conferir"; vídeo com
  molde fixo, exemplo por área, 67 desenhos e destaque na biblioteca; tela do professor em Início + abas e cartão em
  passos; turma nova aparece sem recarregar; hackathon e LEPV fora da plataforma; 4 chats; bateria por perfil
  (`test_perfis_0712.py`); `PAINEL.html` fora do Git e aba "O que mudou".
- 06/12 (5ª rodada): responder na tela e conferir (por questão, uma nova tentativa, resumo no fim); gabarito do
  professor (achado no arquivo, separado só ele, liberado aos alunos só se o professor quiser, testado contra
  vazamento); selo opcional (nota 90+); kit de estudo (cartões, mapa, resumo, 3 jeitos, uma chamada à IA); avaliador
  com mapa da página, ordem de leitura, simulador de daltonismo, tempo, Bloom, BNCC sugerida e comparação com a
  avaliação anterior; criar com gráficos (barras, pizza, reta, mapa), "Faça com as mãos", gabarito da criação e
  "Criar a partir deste"; vídeo com botão Libras e narração sem símbolos; acessibilidade dos materiais no painel da
  escola; materiais de teste por função; `docs/versao-publica.md`; manual 1.5 (61 critérios); 8 defeitos corrigidos
  (auditoria 8.3).
- 06/12 (4ª rodada): raio-x com dicas que uma pessoa consegue seguir (simulação: todas as páginas ruins chegam a 100
  seguindo as dicas uma vez); avaliador do professor (raio-x, nível de leitura, conferência pedagógica, histórico,
  consertar com um clique); criar material e criar vídeo com a PRISMA (pedido completo, aprovação, raio-x ≥ 90,
  desenhos próprios, vídeo em cartões); manual 1.4 (60 critérios, P10.7 e P10.8, versão "Vídeo"); painel com menu
  "Seções"; versão mais recente pelo Git + `baixar-versao-mais-recente.bat` (3 últimas); registro dos materiais testados.
- 06/12 (3ª rodada): PRs #7 e #9 do Ricardo revisados e juntados (banco de provas 103 casos, G9 a G12, textos do raio-x);
  provas do ITA e desenho técnico na vitrine: convenções em lista com a barra do segmento, lista em colunas na ordem
  do autor, "ê" de texto justificado, índice v_A e î perto da figura, seta ⇌ e letras da fonte Symbol, fórmula
  estrutural como figura, quadro de fotos sem repetir (20 figuras viraram 9), enunciado "2)" vira questão, parágrafo
  em maiúsculas vira frase, instrução curta junto da questão 1; botão "Salvar em PDF" com estilo de impressão
  (uma questão por página); Coordenação e Revisor para cada um; `ACESSO.md`; `como-o-gabriel-trabalha.md`;
  `pedidos-de-material.md`; painel com abas Manual, Acesso, Como pedir e Pedimos a você; cópia online do painel.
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
