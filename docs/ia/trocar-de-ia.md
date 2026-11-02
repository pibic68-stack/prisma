# Trocar de IA (sem janela preta)

O PRISMA usa IA em quatro tarefas: Leitura Fácil e conceitos-chave (**texto**), descrição de imagens e leitura de PDF
escaneado (**imagem**) e transcrição de áudio e vídeo (**áudio**). Dá para usar uma IA diferente em cada tarefa.

## No PC do time (página Administração)

1. Abra o `publicar.bat`. Se nenhuma IA estiver escolhida, ele já abre a página **Administração**.
   (Ou abra `http://127.0.0.1:8000/admin.html`. Ela só abre no próprio computador.)
2. Em **Texto**, escolha o serviço. Clique em **Onde criar a chave**, crie a chave no site do serviço e cole no campo
   **Chave**.
3. (Opcional) **Buscar modelos** mostra os modelos que a sua chave pode usar; escolha um ou deixe vazio para o padrão.
4. Em **Imagens** e **Áudio e vídeo**, deixe "A mesma do texto" ou escolha outra (ex.: texto no Cerebras, imagens no
   Groq ou no Gemini, porque o Cerebras só faz texto).
5. **Salvar a escolha** e **Testar agora**. O teste mostra o tempo, uma amostra de Leitura Fácil (e se manteve o
   conceito "condensação") e a resposta sobre uma imagem.

A chave fica só em `backend/.env`, que nunca vai para o GitHub. A página nunca mostra a chave de novo.

## O que o time viu nos testes (02/11)

- **O Gemini é o único grátis de verdade para o uso todo** (texto, imagem, áudio e vídeo), com o defeito do erro 503
  quando o Google está cheio.
- **"O Groq recusou a chave" era um erro nosso, não da chave**: o Groq fica atrás da Cloudflare, que bloqueia
  pedidos com o nome padrão do Python. Corrigido: agora o PRISMA se apresenta com nome próprio. Vale testar de novo.
- Os outros têm cota pequena (OpenRouter: cerca de 50 pedidos por dia) ou pedem cadastro de pagamento.

**Configuração recomendada:** Gemini como IA principal e **Groq como IA reserva** (campo "IA reserva" na
Administração). Quando o Gemini der 503, o pedido vai para o Groq e o material não para.

## Serviços gratuitos que o PRISMA já conhece

| Serviço | Texto | Imagem | Áudio | Treina com o conteúdo? | Onde criar a chave |
|---|---|---|---|---|---|
| Groq | sim | sim (Llama 4 Scout) | sim (Whisper) | não | console.groq.com/keys |
| Cerebras | sim | não | não | não | cloud.cerebras.ai |
| OpenRouter | sim (modelos `:free`) | depende do modelo | não | não | openrouter.ai/keys |
| GitHub Models | sim | sim | não | não | token do GitHub com a permissão Models |
| Gemini | sim | sim | sim (inclusive vídeo com a tela) | **sim, no plano grátis** | aistudio.google.com/apikey |
| Mistral | sim | sim | não | **sim, no plano Experiment** | console.mistral.ai/api-keys |
| Ollama | sim | depende do modelo | não | não (roda no seu PC) | ollama.com/download, sem chave |

Os limites dos planos grátis mudam com frequência (abril/2026: Groq cerca de 1.000 pedidos por dia, OpenRouter
50 por dia). Os nomes de modelo também mudam: por isso existe o botão **Buscar modelos**.

**Áudio com Whisper (Groq):** transcreve só a fala. Num vídeo, o que aparece na tela (slides, fórmulas) não entra;
o professor é avisado. Para isso, use o Gemini na tarefa de áudio.

## Na nuvem (Vercel)

A página Administração não grava a escolha lá. Use as variáveis de ambiente (veja `DEPLOY.md`):
`PRISMA_IA=groq`, `GROQ_API_KEY=...`, e opcionalmente `PRISMA_IA_IMAGEM`, `PRISMA_IA_AUDIO` e
`PRISMA_<SERVIÇO>_MODELO` (ex.: `PRISMA_GROQ_MODELO=llama-3.3-70b-versatile`). Depois, **Redeploy**.

## Para programadores

Tudo está em `backend/adaptador/ia.py`: o `CATALOGO` (serviços), `CompativelOpenAI` (todos menos o Gemini falam o
formato da OpenAI), `Gemini` e o `Roteador` (uma IA por tarefa). Para pôr um serviço novo no formato da OpenAI
(inclusive o Claude, quando houver orçamento, pela camada compatível ou por uma classe própria), basta uma linha
no `CATALOGO`. As respostas guardadas (cache) levam o nome do serviço e do modelo: IAs diferentes nunca se misturam.
