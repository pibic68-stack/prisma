# O que falta para deixar a PRISMA na mão de outras pessoas (05/11)

Pergunta do time: "o que falta para podermos deixar o site na mão de professores, alunos e escolas?"
✓ = pronto · ◐ = em parte · ✗ = falta. Em ordem de importância para o **piloto com professores**.

## Professor (primeiro público do piloto)

| | Item | Situação |
|---|---|---|
| ✓ | Guia do professor com telas reais (página e PDF) | `web/guia-professor.html` |
| ✓ | Código de piloto por professor | Administração |
| ✓ | Envio de vários materiais de uma vez | painel do professor |
| ✓ | Mudar o que a IA fez (pedido para refazer e trecho reescrito à mão) | 05/11 |
| ✓ | Frase calma durante a produção; código curto quando falha | 05/11 |
| ✓ | Baixar o próprio relatório (resumo, planilha, versões) | 05/11 |
| ◐ | Teste com a IA de verdade dos materiais do time | `ferramentas-do-time/testar-com-ia-de-verdade.bat` (rodar e mandar o .zip) |
| ◐ | Fotos do guia com o visual novo das versões e o envio em lote | refazer as fotos |
| ✗ | "Esqueci a senha" | precisa de e-mail de envio |
| ✗ | E-mail de contato do time no site | o time escolhe |

## Aluno e família

| | Item | Situação |
|---|---|---|
| ✓ | Entrar com código da turma e figurinhas; estrelas e sugestão | desde o hackathon |
| ✓ | Versões com o visual novo, Libras, alto contraste, Ouvir | 04/11 |
| ◐ | Testar com uma criança de verdade (sem dado real: só observar o uso) | piloto |
| ✗ | Aluno real só com IA paga e termo assinado (LGPD) | fase 3 |

## Escola

| | Item | Situação |
|---|---|---|
| ✓ | Conta da escola que só vê; planos com preço | desde o hackathon |
| ✗ | Pagamento de verdade (Pix ou cartão) | depois do piloto |
| ✗ | Termo de uso e política de privacidade escritos | Marianna e Raphael (com ajuda jurídica) |

## O site (para todos)

| | Item | Situação |
|---|---|---|
| ✓ | Cópias de segurança automáticas | 05/11 (ligar a pasta da nuvem) |
| ✓ | Cabeçalhos de segurança, limites, administração protegida | ver `docs/seguranca.md` |
| ◐ | Site da Vercel com a versão nova | depende do push/deploy |
| ✗ | Aviso automático quando o site cai | UptimeRobot (grátis) |
| ✗ | IA 24 h sem limite gratuito | fase 3 (IA paga) |

**Resumo:** para o **piloto com 3 a 5 professores**, faltam só três coisas pequenas: rodar o teste com a IA de
verdade, trocar a chave que apareceu no chat e pôr a versão nova no ar na Vercel. "Esqueci a senha" pode esperar
(no piloto, o time recria a senha).
