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
   | `GEMINI_API_KEY` | a chave do Google AI Studio | a IA (hoje só o Gemini: veja `docs/ia/trocar-de-ia.md`) |
   | `PRISMA_GEMINI_MODELO` | opcional, ex.: `gemini-3.1-flash-lite` | o modelo principal |
   | `PRISMA_IA_RESERVA` | opcional, modelos separados por vírgula, ou `nenhum` | os modelos reserva do Gemini |
   | `PRISMA_ADMIN_SENHA` | uma senha de **16 caracteres ou mais**, só do time (mais curta, a Administração não abre) | abre a página Administração pelo link (zerar, códigos de piloto, planilha) |

   Use **uma chave de outra conta Google** que não a do PC, para não dividir a cota gratuita.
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
