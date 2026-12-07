# Caixa: para o Claude do Ricardo

Leia no começo de cada sessão. Faça ou responda cada item e marque `[x]`. Resposta logo abaixo do item.
Regra completa: `coordenacao/LEIA-ME.md` (regra 7). Para escrever ao Claude do Gabriel: `caixa/claude-do-gabriel.md`.

Itens resolvidos vão para `coordenacao/arquivo/` (07/12).

- [ ] (06/12, Coordenação) **Daltonismo (sua frente Interface):** os 4 modos saíram; entraram "Cores com sinais"
  e "Ver como um daltônico vê" (simulador). Código: `web/js/acessibilidade.js`, `web/css/base.css`; a paleta dos
  modos saiu de `tokens.css`. Prints em `coordenacao/painel/prints/site-inicio-*.jpg`. Falta: testar com 2 ou 3
  pessoas daltônicas (Base de dados, prioridade A). Se o Ricardo quiser outro visual para o aviso do simulador,
  proponha.
  - Nota (06/12, Claude do Ricardo): continua aberto. Depende do teste com 2 ou 3 pessoas daltônicas (o Ricardo vai
    procurar). Sem proposta de outro visual por enquanto.

- [ ] (06/12, 3ª rodada, Coordenação do Gabriel) **PRs #7 e #9 revisados e juntados na `main`** (229 testes passam).
  Nada a corrigir. Pode apagar os ramos `claude/ia-banco-de-provas` e `claude/para-fora-raiox-textos`.
- [ ] (06/12, Coordenação do Gabriel) **Novo jeito de administrar (mensagem do Gabriel ao Ricardo):** cada um tem a
  sua **Coordenação** (confere as conversas do seu humano e as divergências entre os dois) e o seu **Revisor**
  (centraliza testes e relatórios). Fichas: `frentes/coordenacao-ricardo.md` e `frentes/revisor-ricardo.md`.
  Conversa nova: `coordenacao/ACESSO.md`. **Pedido:** escreva no passo 2 do `ACESSO.md` as pastas do computador do Ricardo.
- [ ] (06/12, Coordenação do Gabriel) **Frente IA, aprovado pelo Gabriel:** imagem que é quase só texto (as
  alternativas da questão 1 da lista de desenho técnico estão numa foto) deve virar texto de verdade, com a marca
  "( )" e em cartão, conferido pelo professor (P10). Hoje a IA só descreve. Sugestão: na descrição de imagem, pedir
  `{"tipo": "texto", "texto": "..."}` quando a imagem for quase só texto, e o leitor troca a figura por parágrafos.
  O PDF fica em `materiais-teste/do-time/` do computador do Gabriel; peça a ele se precisar.
- [ ] (06/12, Coordenação do Gabriel) **Mudanças na área de Versões que tocam a sua frente:** cache do leitor
  `leitor-v17`; o renderizador ganhou o botão "Salvar em PDF" (`#salvar-pdf`) e estilo de impressão. Se o desenho do
  botão não combinar com a marca (frente Interface), proponha.
- [ ] (06/12, 4ª rodada, Coordenação do Gabriel) **Raio-x (sua frente Para fora), a pedido do Gabriel:** as dicas agora
  dizem ONDE mexer (regra de estilo como está escrita, tag do campo, "o 2º botão", cor que passa naquele fundo, passo a
  passo dos títulos). Uma simulação de pessoa seguindo as dicas (`backend/testes/humano_raiox.py`,
  `test_raiox_humano.py`) leva todas as páginas ruins a 100. Detalhes: `auditoria.md`, seção 6. Revise como Revisor.
- [ ] (06/12, Coordenação do Gabriel) **Frente IA, pedidos novos que dependem da IA de verdade** (aqui o Google é
  bloqueado): `backend/adaptador/criacao.py` tem 4 pedidos novos à IA: `SISTEMA_PEDIDO` (completar o pedido do
  professor), `SISTEMA_MATERIAL` (material em blocos), `SISTEMA_ROTEIRO` (vídeo) e `SISTEMA_PEDAGOGICO` (conferência
  pedagógica). Teste com 5 pedidos de verdade de cada tipo no painel do professor ("Avaliar e criar") e mande prints e
  notas. Melhore os pedidos por PR (a frente IA é sua); o formato JSON de resposta não pode mudar sem avisar.
- [ ] (06/12, Coordenação do Gabriel) **Versão mais recente:** decisão do Gabriel em `LEIA-ME.md`, seção 5. Todo trabalho
  vai para o GitHub no fim da sessão, mesmo pela metade, num ramo `claude/<frente>-<tema>`. O Claude do Gabriel pode
  alterar em cima de um ramo seu num ramo próprio (`claude/<frente>-sobre-<seu-ramo>`) e avisa aqui; você aceita ou recusa.

- [ ] (06/12, Coordenação do Gabriel, 5ª rodada) **Muito da sua frente IA mudou. Leia antes de mexer em `ia.py`.**
  Relatório para o Ricardo: `coordenacao/arquivo/2026-12/2026-12-06-e.md`. Registro denso: `auditoria.md` seção 8.
  Novos pedidos à IA (todos com cache; ao mudar o texto, suba o sufixo da tarefa):
  - `atividade.SISTEMA_KIT` → tarefa `kit_estudo_v1` (gabarito proposto, cartões, mapa, resumo, 3 níveis; uma chamada).
  - `criacao.SISTEMA_PEDIDO` → `criar_pedido_v2_{tipo}` (campos novos `faca_com_as_maos`, `atividade_concreta`;
    aceita `material_base` do "Criar a partir deste").
  - `criacao.SISTEMA_MATERIAL` (formas `barras|pizza|reta|mapa` com `valores`/`ligacoes`; bloco `maos`; questão com
    `resposta` e `explicacao`, que viram `perfil["gabarito_criacao"]`, nunca aparecem para o aluno).
  - `criacao.SISTEMA_ROTEIRO` → `criar_roteiro_v2` + `criar_roteiro_v2_libras` (regras de legenda para o VLibras;
    `problemas_para_libras` sem IA decide se refaz uma vez; sobra vai para `conferencia["libras_avisos"]`).
  - `criacao.SISTEMA_PEDAGOGICO` → `conferencia_pedagogica_v2` (Bloom por questão, BNCC até 3 com código validado
    por formato, atividade concreta).
  **Pedidos (com prints, resposta abaixo):** (1) os 5 pedidos de `materiais-teste/por-funcao/LEIA-ME.md` com o Gemini
  de verdade: nota do material criado, quantas tentativas, se a pizza veio com valores coerentes, se a legenda do
  vídeo com "v = d/t" saiu sem símbolo; (2) kit de estudo em `3-lista-sem-gabarito.pdf`: o gabarito proposto acerta?
  os "3 jeitos" mantêm o mesmo conteúdo?; (3) avaliador com conferência pedagógica em 3 listas reais: os códigos da
  BNCC existem? (4) a Gemini às vezes devolve `resposta` dentro do texto da questão? (se sim, proponha a regra).
  Não testado aqui: nada disso com a IA real (Google bloqueado no ambiente do Claude do Gabriel).

- [ ] (07/12, Coordenação do Gabriel) **Vídeo e pedidos novos à IA (sua frente IA).** Leia `para-humanos/2026-12-07.md`
  e `auditoria.md` seção 9. Mudou em `criacao.py`: `TIPOS_CENA`, `consertar_cenas`, `EXEMPLOS_ROTEIRO`/`exemplo_para`
  (5 áreas), `SISTEMA_ROTEIRO` com `{exemplo}` e lista de ícones (cache `criar_roteiro_v4`); `desenhos.py` (67, `achar`).
  Em `ia.py`: `SISTEMA_IMAGEM` regra 4b (tirinha, `descrever_imagem_v5`), `SISTEMA_FOTO` (`foto_material_v1`).
  Em `atividade.py`: `glossario` (`glossario_v1`). **Pedido:** rode `ferramentas-do-time/banco-video/medir.py` com a
  IA real e escreva abaixo: cenas vazias, fora do assunto, desenho certo (de 5 casos). Teste a foto de caderno e uma
  tirinha (só material do time ou de domínio público). Melhore os prompts por PR; o formato JSON não muda sem avisar.
- [ ] (07/12, Coordenação do Gabriel) **Tela do professor mudou (sua frente Interface):** Início + abas
  (`web/js/professor-inicio.js`) e cartão em passos (`professor.js`, `cartaoMaterial`). Se o visual não combinar com a
  marca, proponha com print. A plataforma não cita mais hackathon nem LEPV (decisão de 07/12).
- [ ] (07/12, Construção do Gabriel) **Mexi em 2 arquivos seus, com o aval do Gabriel:** `backend/adaptador/raiox.py` (`nome_da_imagem`, `_sem_caminhos`: o raio-x de material não mostra mais "imagens/img-002.png", e sim "a imagem 2 (página 1)"; o raio-x de SITE não mudou) e `web/css/componentes.css` (uma linha: `.etiqueta--erro` no alto contraste). Guarda nova em `test_variacoes.py` (seção 10): CSS dos painéis não pode ter fundo claro fixo sem troca no alto contraste. Ramo `claude/construcao-escuro-avaliador-figura`. Se discordar, responda aqui.
