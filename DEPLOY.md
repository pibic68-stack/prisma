# Colocar o PRISMA no ar

Há dois jeitos, com o mesmo código:

| Onde | Para quê | Como a IA é escolhida |
|---|---|---|
| **PC do time** (`publicar.bat`) | desenvolver, apresentar, comparar IAs | página **Administração** (grava em `backend/.env`) |
| **Nuvem (Vercel)** | link fixo para professores do piloto e para quem quiser experimentar | variáveis de ambiente do projeto |

Professores do piloto usam **sempre o link da nuvem**, nunca o zip.

## Vercel, passo a passo (uns 10 minutos)

1. Em **vercel.com**, entre com o GitHub › **Add New… › Project** › importe **`prisma`**.
   **Root Directory: deixe vazio** (a raiz do repositório). A Vercel reconhece o FastAPI pelo `app.py`.
2. **Storage › Create Database › Neon (Postgres)** › plano grátis › **Connect** ao projeto.
   A Vercel cria a variável `DATABASE_URL`. Sem ela, o login volta para a tela de Entrar (cada pedido cai numa cópia
   diferente do servidor; com o Postgres, todas enxergam as mesmas contas e materiais).
3. **Settings › Environment Variables**, crie:

   | Variável | Valor | Para quê |
   |---|---|---|
   | `PRISMA_IA` | `groq` (ou `gemini`, `cerebras`...) | a IA do texto |
   | `GROQ_API_KEY` | a chave | a chave da IA escolhida (o nome muda com a IA: veja `docs/ia/trocar-de-ia.md`) |
   | `PRISMA_IA_IMAGEM` | opcional, ex.: `gemini` | outra IA só para imagens |
   | `GEMINI_API_KEY` | opcional | se usar o Gemini em alguma tarefa |
   | `PRISMA_ADMIN_SENHA` | uma senha longa, só do time | abre a página Administração pelo link (zerar, códigos de piloto, planilha) |

   Use **chaves de outra conta** que não a do PC, para não dividir a cota gratuita.
4. **Deploy**. O link fixo é o `…vercel.app` do fim. Cada `git push` na `main` atualiza sozinho.
5. Abra `…vercel.app/admin.html`, digite a `PRISMA_ADMIN_SENHA` e:
   - clique em **Testar agora** (a IA responde?);
   - crie os **códigos do piloto** (um por professor);
   - se testou antes, use **Começar do zero** para entregar o site limpo.

O que muda na Vercel:
- envios de **até 4,5 MB** (vídeos maiores só no PC); cada pedido pode durar até 5 minutos;
- a escolha de IA da página Administração não grava lá: mude as variáveis e faça **Redeploy**;
- "Experimentar sem cadastro" cria as contas de demonstração e publica os 2 PDFs de teste no primeiro clique.

## Docker (qualquer serviço com disco fixo)

`Dockerfile` na raiz: volume em `/data`, porta na variável `PORT`, as mesmas variáveis de IA da tabela acima.
