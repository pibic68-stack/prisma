# Segurança e cópias de segurança do PRISMA (para quem não é da área)

Escrito em 05/11 para o time. Ninguém aqui é de segurança, e tudo bem: a maior parte é **bom senso + poucos
hábitos**. Este arquivo diz o que o PRISMA já faz, o que falta e em que ordem fazer.

## 1. O que pode dar errado (e o que protege)

| Risco | Exemplo | O que já protege | Falta |
|---|---|---|---|
| Alguém entrar na conta de outro | adivinhar a senha de um professor | senha guardada embaralhada (scrypt); limite de tentativas; sessão em cookie que o JavaScript não lê (HttpOnly) | senha mínima mais forte; "esqueci a senha" por e-mail |
| Outro site fazer pedidos em nome de quem está logado | um link malicioso que aprova um material | todo pedido que muda algo exige o cabeçalho `X-Prisma: 1` | — |
| Vazar dado de aluno | IA gratuita treinando com dado real | regra do time: só alunos fictícios e material sem dado de aluno; perfil sem diagnóstico | IA paga, sem treino, antes de qualquer aluno real (fase 3) |
| Vazar chave da IA | chave no GitHub ou no chat | `.env` fora do Git; o exportador de conversas apaga chaves; a chave só se cola na Administração | trocar a chave se ela já apareceu num chat (**façam isso com a chave de 05/11**) |
| Usar o PRISMA para atacar outros | raio-x apontado para a rede interna | o raio-x recusa endereço interno, também depois de redirecionamento; limite por dia | — |
| Página do PRISMA dentro de um site falso | "clickjacking" | cabeçalho que proíbe o PRISMA dentro de outro site (só o link de leitura dos parceiros pode) | — |
| Perder tudo | computador quebra, atualização dá errado | **cópia automática** ao ligar e a cada 24 h (ver seção 3) | cópia fora do computador (PRISMA_COPIA_PASTA) |
| Site fora do ar | Vercel ou Google com problema | a IA tem plano B; o site mostra frase calma | aviso automático quando cair (seção 4) |
| Biblioteca com falha conhecida | uma versão velha do FastAPI | — | atualizar as bibliotecas a cada mês (seção 4) |

## 2. O que já está ligado no código

- Senhas com **scrypt** (o banco guarda só a "impressão digital"), códigos de escola também.
- **Cabeçalhos de proteção** em toda resposta (`api.py`, `_cabecalhos_de_seguranca`): nosniff, proibição de
  iframe de fora, referrer curto, sem câmera e microfone, HSTS no https.
- Administração **só no próprio computador**, pela própria página da PRISMA (outro site aberto no navegador não
  consegue usá-la, desde 10/12), ou com `PRISMA_ADMIN_SENHA` (16 caracteres ou mais; 8 erros trancam por 15 minutos).
- Desde 10/12: senha nova com 10 caracteres ou mais, sem as óbvias; 20 erros na mesma conta trancam por uma hora;
  `/docs` só no computador do time; códigos de turma não podem ser varridos e o professor destrava a turma.
- **Inspeção de arquivo** (`backend/adaptador/inspecao.py`, 10/12): antes de ler, confere se o arquivo é o que diz
  ser, recusa zip-bomba, macro, XML com entidades e imagem gigante, e faz uma leitura de ensaio em outro processo
  com tempo limite. Arquivo feito para travar é recusado e a PRISMA segue no ar. A recusa aparece em "Últimos
  problemas". Rodar à mão: `python -m adaptador.inspecao arquivo.pdf` (de dentro de `backend/`).
- Bibliotecas com versão fixa (`requirements.txt`); conferir falhas conhecidas uma vez por mês.
- Limites: tentativas de login (por endereço e por conta), 20 pedidos à IA por hora por professor (envio, criação e avaliador), 15 raio-x por dia, limite mensal por parceiro.
- Chave de parceiro guardada só como impressão digital; aparece uma vez.
- O professor vê só um **código** quando algo dá errado; o detalhe fica no diário (Administração, "Últimos
  problemas"). Isso também esconde de um curioso como o sistema funciona por dentro.

## 3. Cópias de segurança: como funciona

1. **Automática** (já ligada): ao abrir o PRISMA e a cada 24 h, um `.zip` vai para `backend/copias/` com o banco,
   os materiais, os envios, os raio-x e os parceiros. Ficam as 14 mais novas.
2. **Fora do computador** (recomendado, 5 minutos): instale o Google Drive ou o OneDrive no computador do time e
   ponha no `backend/.env` a linha `PRISMA_COPIA_PASTA=C:\Users\…\Google Drive\PRISMA-copias`. Cada cópia também
   vai para lá, e o programa da nuvem envia sozinho para a internet.
3. **Na mão**: Administração → Cópias de segurança → "Fazer cópia agora", "Baixar", "Restaurar". Restaurar guarda
   antes uma cópia do que existe (dá para desfazer).
4. **Na Vercel** os dados já ficam no Postgres (Neon). Quando o site virar "de verdade", ligar o histórico do Neon
   (ele volta o banco para qualquer momento dos últimos dias) e fazer uma cópia semanal baixando pela Administração.

**Regra de ouro:** antes de qualquer atualização grande, "Fazer cópia agora".

## 4. Em que ordem fazer o resto (sugestão)

| Quando | O quê | Quem | Custo |
|---|---|---|---|
| já | trocar a chave do Gemini que foi colada no chat | Gabriel | grátis |
| já | `PRISMA_COPIA_PASTA` apontando para o Drive | Gabriel | grátis |
| antes do piloto | ~~senha mínima de 10 letras~~ (feito 10/12); `PRISMA_ADMIN_SENHA` com 16+ na Vercel | Gabriel | grátis |
| antes do piloto | aviso quando o site cair (UptimeRobot ou similar, grátis, manda e-mail) | Gabriel | grátis |
| todo mês | atualizar as bibliotecas (`pip install -U -r requirements.txt`) e rodar os testes | Gabriel | grátis |
| antes de aluno real | IA paga sem treino; termo com a escola (LGPD); "esqueci a senha" | time todo | custo da IA |
| antes de escala | revisão de segurança por alguém de fora (colega de computação, um professor do IME) | time | grátis ou barato |

## 5. Hábitos que valem mais que qualquer ferramenta

- Chave, senha e código de escola **nunca** no chat, no WhatsApp ou no GitHub.
- Cada pessoa do time com a própria conta; ninguém compartilha senha.
- Se algo estranho acontecer (material que ninguém enviou, conta que ninguém criou): faça uma cópia, anote o código
  do erro e avise o time antes de apagar qualquer coisa.
