# Conversa com IA · sessão `4b2d1a6a`

- **Início:** 10/12 17:41
- **Mensagens do time:** 1
- **Exportado em:** 10/12/2026 17:47
- **Ferramenta:** Claude (Anthropic)

> Exportação automática. Raciocínio interno e saídas brutas de ferramentas foram omitidos.


---

## 🧑 Time · 10/12 17:41

Baixei duas novas skills, ponytail e security audit. Com base nelas e em todo o seu conhecimento sobre otimização e segurança, quero que faça uma varredura completa da parte de segurança do nosso site, avaliando formas de vazamento de dados, informações que estão públicas que não eram para ser, fraquezas de senhas e login, entre outros problemas. Após essa análise, quero que me fale de forma simples os pontos fracos e proponha um plano para resolver esses problemas.

<details><summary>Ações executadas pelo Claude (8)</summary>

- 🔧 `ccd_turn / update_plan`
- 🔧 `Skill`
- 🔧 `Skill`
- 🔧 `ccd_turn / update_plan`
- 🔧 `Bash`: Fetch remote and list repository structure
- 🔧 `Bash`: Read security doc, deploy config and module sizes
- 🔧 `ccd_turn / update_plan`
- 🔧 `Read`: C:\Users\Ricardo Coelho\Desktop\prisma\.claude\worktrees\website-security-audit-bb79d1\backend\adaptador\contas.py

</details>


## 🤖 Claude · 10/12 17:41

Até agora li a documentação de segurança, o deploy e o módulo de contas (login, senhas, códigos). Agora vou ler o servidor principal (`api.py`), que decide quem pode ver o quê.

<details><summary>Ações executadas pelo Claude (7)</summary>

- 🔧 `Read`: C:\Users\Ricardo Coelho\Desktop\prisma\.claude\worktrees\website-security-audit-bb79d1\backend\adaptador\api.py
- 🔧 `Read`: C:\Users\Ricardo Coelho\Desktop\prisma\.claude\worktrees\website-security-audit-bb79d1\backend\adaptador\api.py
- 🔧 `Grep`
- 🔧 `Read`: C:\Users\Ricardo Coelho\Desktop\prisma\.claude\worktrees\website-security-audit-bb79d1\backend\adaptador\api.py
- 🔧 `Bash`: Read admin and external API modules
- 🔧 `Grep`
- 🔧 `Bash`: Read raio-x fetch and badge code

</details>


## 🤖 Claude · 10/12 17:42

Agora estou checando o raio-x (que busca sites de fora), o selo e a API de parceiros. Em seguida: segredos no Git e o código das páginas.

<details><summary>Ações executadas pelo Claude (6)</summary>

- 🔧 `Bash`: Read cloud state and backup modules
- 🔧 `Bash`: Check gitignore and grep tracked files for secret patterns
- 🔧 `Bash`: Search full git history for leaked API keys (redacted)
- 🔧 `Bash`: Search tracked files for admin passwords, codes and links
- 🔧 `Bash`: Search tracked files for personal emails, phones and local paths
- 🔧 `Bash`: Read hook config and search conversation exports for codes

</details>


## 🤖 Claude · 10/12 17:43

Revisando agora a varredura antiga (05/11) e as decisões do time, para não repetir o que já foi recusado e ver o que continua aberto.

<details><summary>Ações executadas pelo Claude (6)</summary>

- 🔧 `Bash`: List post-event reports and security decisions
- 🔧 `Bash`: Read security section of the 05/11 sweep generator
- 🔧 `Bash`: Inventory front-end scripts and innerHTML usage
- 🔧 `Bash`: Show innerHTML sinks in key scripts
- 🔧 `Bash`: Inspect raio-x result rendering and login error rendering
- 🔧 `Bash`: Check HTML escaping and link insertion in renderer

</details>


## 🤖 Claude · 10/12 17:43

Estou na última parte da leitura: como as versões dos materiais viram páginas (risco de código malicioso dentro delas). Depois escrevo o relatório.

<details><summary>Ações executadas pelo Claude (10)</summary>

- 🔧 `Bash`: Inspect VLibras script and sign-link rendering
- 🔧 `Bash`: Check sign links escaping, external scripts and dependencies
- 🔧 `Bash`: Inspect demo accounts and installed web library versions
- 🔧 `Bash`: Check which image extensions the readers save
- 🔧 `Bash`: Test cross-site admin access against an isolated local instance
- 🔧 `Bash`: Rerun isolated admin access test
- 🔧 `Bash`: Run raw ASGI test of cross-site admin access in temp data dir
- 🔧 `Bash`: Read uvicorn trusted proxy host selection logic
- 🔧 `Bash`: Locate trust logic in uvicorn proxy middleware
- 🔧 `Bash`: Verify zip path check on Windows and local usernames in Git

</details>


## 🤖 Claude · 10/12 17:47

Fiz a varredura. Li o servidor (login, contas, Administração, raio-x, API de parceiros, cópias, nuvem), as páginas que mostram dados e o Git inteiro, incluindo o histórico. As falhas mais graves eu confirmei numa cópia isolada, com dados falsos numa pasta temporária. O site de verdade não foi tocado.

**O que o site faz:** professores enviam aulas e a PRISMA gera versões acessíveis. Os alunos veem essas versões, e escolas e famílias têm painéis próprios. Considerei o uso de hoje: o computador do time com o link público da Cloudflare, poucos professores no piloto e o site da Vercel congelado.

## Precisa corrigir

**1. Qualquer site aberto no computador do time consegue usar a Administração** (`backend/adaptador/api.py:62` e `api.py:396-401`)
- **O que é:** a Administração abre sem senha quando o pedido vem do próprio computador.
- **Problema:** o servidor aceita pedidos de qualquer site. Se alguém do time abrir um site malicioso com a PRISMA ligada, esse site fala com a PRISMA pelo navegador e passa por "o próprio computador". **No teste**, um site de fora leu os e-mails dos professores e gerou um código de "esqueci a senha". Com esse código, trocou a senha do professor pelo link público e entrou na conta.
- **Correção:** aceitar pedidos de outros sites só na API de parceiros e no raio-x. Na Administração, recusar pedidos vindos de outro site, ou pedir a senha sempre. São umas 15 linhas e um teste.
- **Se não corrigir:** dá para tomar a conta de qualquer professor, baixar todas as cópias de segurança ou apagar tudo. Somado ao item 7, dá até para gravar arquivos no Windows do time. Essa última parte eu não testei de ponta a ponta.

**2. A senha da Administração aceita tentativas sem fim** (`admin.py:43-47`)
- **Problema:** esse é o S1 da varredura de 05/11 e continua aberto. **No teste**, 30 senhas erradas seguidas não travaram nada, e a 31ª, a certa, entrou.
- **Correção:** usar o mesmo limite do login (8 erros em 15 minutos) e uma senha de 20 caracteres ou mais.
- **Se não corrigir:** pelo link público, quem adivinhar a senha leva todos os dados.

**3. O limite de tentativas do login conta só por endereço de internet** (`contas.py:457-466`)
- **Problema:** **no teste**, 8 erros trancam um endereço, mas outro endereço ganha mais 8. Quem usa muitos endereços tenta senhas sem fim contra o e-mail de um professor. A senha "12345678" é aceita. No Docker, o atacante consegue até inventar um endereço novo a cada tentativa (`PRISMA_PROXY_CONFIAVEL=*`).
- **Correção:** limitar também por conta (por exemplo, 20 erros por hora por e-mail). Senha mínima de 10 caracteres, recusando as mais comuns.
- **Se não corrigir:** a senha fraca de um professor é descoberta.

**4. Qualquer pessoa cria uma conta grátis e gasta a IA sem limite** (`api.py:1405-1477`)
- **Problema:** o plano Grátis não pede código. O Avaliador e o "Criar com a PRISMA" usam a IA sem passar pelo limite de 20 por hora. Um robô cria várias contas e acaba com a cota gratuita do Gemini.
- **Correção:** pôr o mesmo limite nessas rotas e limitar contas novas por endereço por dia.
- **Se não corrigir:** a IA para no meio do piloto.

## Deveria corrigir

**5. Dá para testar códigos de turma sem limite, e uma turma inteira pode ser trancada** (`contas.py:471-487`)
- **Problema:** a mensagem de erro revela quando um código de turma existe. Cada código novo ganha tentativas novas, então os cerca de 108 mil códigos podem ser varridos. Achada a turma, as figurinhas têm só 504 combinações, e 8 erros trancam a turma toda (o S3, ainda aberto).
- **Correção:** a mesma mensagem para os dois erros, um limite total por endereço e um botão "destravar turma" para o professor.
- **Se não corrigir:** um estranho vê os materiais da turma, ou alguém tranca a aula de propósito.

**6. O mapa do ataque está no repositório público** (`docs/pos-evento/varredura-plataforma-2026-11-05.pdf` e `prompts/conversas/`)
- **Problema:** o PDF e as conversas exportadas explicam a falha do item 2, que continua aberta. As conversas também mostram o caminho das pastas de usuário do Windows (`C:\Users\Ricardo…`, `adler`) mais de 600 vezes. Esse caminho é justamente o que o item 7 precisa.
- **Correção:** não pôr este relatório no Git até corrigir. Daqui para frente, publicar só um resumo, sem o passo a passo. O exportador de conversas pode trocar `C:\Users\<nome>` por `~`.

**7. Restaurar uma cópia pode gravar arquivos fora da pasta da PRISMA** (`copia.py:113-120`)
- **Problema:** a conferência barra "..", mas não barra uma letra de disco dentro do zip. **No teste**, um zip com o caminho `saida/C:/Users/Public/x.txt` virou o arquivo `C:\Users\Public\x.txt`.
- **Correção:** recusar nomes com ":" ou "\" e conferir que o destino final fica dentro da pasta.

**8. A demonstração pública é uma conta só para todo mundo** (`api.py:428-439`)
- **Problema:** com a demonstração ligada (Vercel e Docker), todos os visitantes entram na mesma professora. O que um envia, os outros veem. Se alguém mandar uma prova com nome de aluno, isso vaza (LGPD).
- **Correção:** na demonstração, não aceitar envios, ou apagar os envios a cada hora.

**9. Na Vercel, dois pedidos ao mesmo tempo podem apagar dados** (`estado_nuvem.py:117-155`)
- **Problema:** cada pedido regrava todos os dados de uma vez. Se dois professores salvam juntos, o segundo apaga o que o primeiro fez.
- **Correção:** resolver antes de reabrir o site da nuvem. Até lá, deixar escrito em `docs/deploy.md` que esse site é só demonstração.

**10. A lista de todas as rotas do servidor está aberta a qualquer pessoa** (`/docs`)
- **Problema:** **no teste**, `/docs` responde para qualquer um e mostra todas as rotas, inclusive as da Administração.
- **Correção:** desligar `/docs` fora do computador do time. É uma linha.

## Bom ter

**11. O raio-x pode ser enganado para abrir um endereço da rede interna** (`raiox.py:45-75`)
- **Problema:** um site que muda de endereço entre a conferência e a busca passa pela proteção. O dano é pequeno, porque o raio-x só lê páginas e devolve um resumo.
- **Correção:** buscar a página no endereço que já foi conferido.

**12. As bibliotecas não têm versão fixa** (`requirements*.txt`)
- **Problema:** cada instalação pode trazer uma versão diferente. Também não chequei falhas conhecidas nelas, porque isso manda os nomes e as versões para um serviço público. Faço se você autorizar.
- **Correção:** fixar as versões e rodar `pip-audit` uma vez por mês.

**O que já está bom:** as senhas são guardadas embaralhadas (scrypt). O cookie de sessão é protegido e o banco guarda só a impressão digital da sessão. Trocar a senha derruba as sessões abertas. Os caminhos de arquivo são conferidos. As páginas geradas tratam o texto da aula como texto, não como código. Nenhuma chave de IA ou senha de banco está no Git, nem no histórico.

**Veredito:** os itens 1, 2 e 7 são a mesma porta, a Administração. Eles vêm primeiro: uma tarde de trabalho.

## Plano

| Quando | Itens | Frente |
|---|---|---|
| Esta semana, antes de qualquer piloto | 1, 2, 7, 10 e não subir este relatório para o Git | Gabriel (Administração e login); por ser grave, a Coordenação pode corrigir e avisar |
| Antes dos professores do piloto | 3, 4, 5, 8 | 3 e 5: Gabriel. 4 e 8: Ricardo (IA e Para fora) |
| Antes de reabrir o site da nuvem | 9, 11, 12, o `*` do Dockerfile e a revisão por alguém de fora (já prevista em `docs/seguranca.md`) | time |
| Todo mês | `pip-audit` e os testes | Gabriel |

**O que não verifiquei:** não testei o site no ar, nem na Vercel nem pelo link. Não li a fundo os leitores de PDF e PowerPoint, que podem travar com um arquivo feito para isso. Não chequei falhas conhecidas nas bibliotecas. Também não rodei a auditoria completa da skill security-audit, que usa uns 50 agentes e leva horas. Li eu mesmo os caminhos que mais importam.

Não alterei nenhum arquivo do projeto. Pelo protocolo, a maior parte das correções fica na frente do Gabriel.

Quer que eu corrija agora os itens 1, 2 e 7 neste ramo, com testes, ou prefere que eu deixe o recado para o Gabriel?
