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

O plano grátis às vezes fica sem capacidade. O PRISMA:
1. espera um pouco e tenta de novo (2 s, depois 6 s);
2. tenta os **modelos reserva** do próprio Gemini (campo "Modelos reserva" na Administração);
3. se nada responder, faz o **plano B sem IA** (só divide as frases) e avisa o professor no cartão do material.

O material nunca sai "pela metade". O professor pode clicar em **Gerar as versões de novo** depois.

Para desligar os modelos reserva, escreva `nenhum` no campo (ou `PRISMA_IA_RESERVA=nenhum` no `.env`).

## LGPD: o que pode ir para a IA grátis

O plano grátis do Gemini **pode usar o conteúdo para treinar**. Por isso:
- só material de aula sem dado de aluno, e alunos com **apelido**;
- dado real de aluno (nome, laudo, nota) **nunca** vai para a IA grátis;
- quando houver aluno real, a IA tem de ser **paga e sem treino com o conteúdo**, com acordo com a escola
  (Fase 3 do plano pós-evento).

## Na nuvem (Vercel)

A Administração não grava na Vercel. Use as variáveis do projeto: `GEMINI_API_KEY` (obrigatória) e, se quiser,
`PRISMA_GEMINI_MODELO` e `PRISMA_IA_RESERVA`. Depois, **Redeploy**. Veja `docs/deploy.md`.
