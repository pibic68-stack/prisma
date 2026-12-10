# A IA do PRISMA (hoje: só o Gemini)

## O que a IA faz e o que ela NÃO faz

A IA entra em poucas tarefas, sempre conferida pelo PRISMA e aprovada pelo professor:

| Tarefa | Exemplo | Quem confere |
|---|---|---|
| Texto mais direto (Leitura Fácil) | reescrever um parágrafo em frases curtas | o PRISMA (frases, fórmulas, conceitos-chave) e o professor |
| Descrever imagens | "gráfico de barras: chuva por mês em Manaus" | o professor (sem descrição, não publica) |
| Ler PDF escaneado | foto da página vira texto | o professor |
| Transcrever áudio e vídeo | aula gravada vira texto | o professor |
| Achar conceitos-chave e desafios | "evaporação, condensação" | o professor pode editar a lista |

Todo o resto (ler o PDF, as regras do Manual, as cores, o braille, a página de cada versão) é feito **sem IA**.

## Por que só o Gemini (decisão de 02/11)

Testamos os serviços com plano grátis. Na prática:
- **Gemini (Google AI Studio)**: o único grátis que faz texto, imagem, PDF escaneado e áudio, sem cartão.
- Os outros ou recusaram a chave, ou só fazem texto, ou têm cota de poucos pedidos por dia, ou pedem cartão.

Por isso a Administração mostra só o Gemini. O código para outros serviços continua guardado (`CompativelOpenAI`
em `backend/adaptador/ia.py`) para o dia em que houver uma IA paga.

## Como ligar a IA (uma vez por computador)

1. Abra a chave em **aistudio.google.com/apikey** (conta Google; não pede cartão).
2. Clique em **Create API key** e copie a chave.
3. No PRISMA, abra a página **Administração** (`/admin.html`). O `publicar.bat` abre sozinho na primeira vez.
4. Cole a chave em **Chave** e clique em **Salvar**. Depois, **Testar agora**.

A chave fica só em `backend/.env`, que não vai para o GitHub. **Nunca cole a chave no chat nem num documento.**

## Quando o Gemini está ocupado (erro 503 ou 429)

O plano grátis às vezes fica sem capacidade. A PRISMA:
1. espera um pouco e tenta de novo (2 s, depois 6 s; no limite por minuto, o tempo que o Google pedir, até 30 s);
2. tenta os **modelos reserva** do próprio Gemini (campo "Modelos reserva" na Administração);
3. se nada responder, faz o **plano B sem IA** (só divide as frases) e avisa o professor no cartão do material.

**Cota do dia (desde 10/12).** O plano grátis tem limite por dia, e cada MODELO tem o seu. Quando o Google diz que a
cota do dia de um modelo acabou, a PRISMA pula esse modelo até o dia virar (meia-noite do Pacífico, por volta das 5 h
de Brasília), sem esperar à toa. Com a cota apertada, os extras (desafios, guia da família) só saem se já estiverem
guardados. A Administração mostra os pedidos de hoje por modelo. Contagem em `backend/dados/cota-ia.json` (só números).

O material nunca sai "pela metade". O professor pode clicar em **Gerar as versões de novo** depois.

Para desligar os modelos reserva, escreva `nenhum` no campo (ou `PRISMA_IA_RESERVA=nenhum` no `.env`).

## Um modelo para cada tarefa (10/12, medido)

A cota grátis é por modelo. Dividir as tarefas aumenta quanto cabe no dia e põe o modelo certo em cada uma.
Tudo foi escolhido pelo banco de provas com a IA de verdade (`backend/adaptador/banco_tarefas.py`):

| Papel | Modelo (padrão) | Tarefas | Por quê (medido em 10/12) | Trocar no `.env` |
|---|---|---|---|---|
| Principal | `gemini-3.1-flash-lite` | Leitura Fácil, imagens, página escaneada, transcrição, conceitos, glossário, desafios, família | empatou com o `gemini-3.5-flash-lite` em tudo (0,96 e 0,96) | `PRISMA_IA_MODELO` |
| Forte | `gemini-3-flash-preview` | kit de estudo, criar material, roteiro, pedido de criação, conferência pedagógica | gabarito do kit: 25 de 25, contra 21 a 23 de 25 no Flash-Lite | `PRISMA_IA_MODELO_FORTE` (`nenhum` desliga) |
| Juiz | `gemma-4-31b-it` (reserva `gemini-3.5-flash-lite`) | confere só os trechos SUSPEITOS da Leitura Fácil | pegou 24 de 24 respostas ruins e recusou 1 de 103 boas | `PRISMA_IA_JUIZ` (`nenhum` desliga) |
| Reservas | `gemini-3.5-flash-lite`, `gemini-3-flash-preview`, `gemini-flash-lite-latest` | quando o principal falha | o 3.5 é o que o Google indica no lugar dos modelos antigos | `PRISMA_IA_RESERVA` |

Outras proteções de 10/12:
- **Formato fixo do JSON** em todos os pedidos que respondem em JSON (menos material e roteiro, que têm blocos de
  tipos variados). Campo do pedido que falta no formato some da resposta: o teste `test_esquemas_cobrem_os_campos` barra.
- **Cache com a impressão do pedido** (`ia.tarefa_de`): mudou o texto do pedido, a resposta guardada deixa de valer
  sozinha. Não precisa mais subir o "_v5" à mão (pode subir; não atrapalha).
- **Suspeitas sem IA** (`ia.suspeita_lf`): nenhuma palavra do original ficou, negação sumiu, quantidade sumiu ("metade",
  "somente"). Só esses trechos vão ao juiz: no banco, 3 de 103 respostas boas viram suspeitas.
- **Raciocínio do modelo** nunca entra na resposta (o Gemma devolve o raciocínio em partes marcadas).

### Como medir de novo (rodar a cada mudança de pedido ou de modelo)
```
cd backend
python -m adaptador.banco_tarefas --rotulo hoje
python -m adaptador.banco_tarefas --comparar final hoje
python -m adaptador.banco_tarefas --rotulo teste --forte gemini-3.5-flash-lite --so kit,material
python -m adaptador.banco_tarefas --avaliar-juiz gemma-4-31b-it,gemini-3.5-flash-lite
```
Uma rodada completa gasta cerca de 90 pedidos (de vários modelos) e leva de 10 a 15 minutos. Resultados em
`backend/dados/banco-tarefas-<rotulo>.json`. Só usa materiais do time (`materiais-teste/`).

## LGPD: o que pode ir para a IA grátis

O plano grátis do Gemini **pode usar o conteúdo para treinar**. Por isso:
- só material de aula sem dado de aluno, e alunos com **apelido**;
- dado real de aluno (nome, laudo, nota) **nunca** vai para a IA grátis;
- quando houver aluno real, a IA tem de ser **paga e sem treino com o conteúdo**, com acordo com a escola
  (Fase 3 do plano pós-evento).

## Na nuvem (Vercel)

A Administração não grava na Vercel. Use as variáveis do projeto: `GEMINI_API_KEY` (obrigatória) e, se quiser,
`PRISMA_GEMINI_MODELO` e `PRISMA_IA_RESERVA`. Depois, **Redeploy**. Veja `docs/deploy.md`.
