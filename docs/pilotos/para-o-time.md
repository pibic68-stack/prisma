# Piloto com professores: guia do time

## Zip ou link? (respondendo à dúvida do time)

**Link na nuvem.** Com o zip, o professor teria de extrair a pasta, instalar o Python, escolher a IA e colar uma chave,
e o PC dele viraria o servidor (os alunos só entrariam com o PC ligado). Isso derruba qualquer piloto. O zip fica
para o time (desenvolver, apresentar, comparar IAs). Então: **primeiro sobe a Vercel nova** (`docs/deploy.md`), depois
chama os professores.

## A conta de demonstração basta?

**Para olhar, sim. Para o piloto, não.** A professora de demonstração é uma só para todo mundo: os professores
veriam e apagariam os materiais uns dos outros, os feedbacks se misturariam e não daria para saber quem testou o
quê. Por isso cada professor do piloto **cria a própria conta com um código de piloto** (1 minuto, tudo liberado e
sem custo). A demonstração continua lá para quem quer só "dar uma olhada" antes.

## Antes (1 hora)

1. Subir a Vercel nova com a IA escolhida (`docs/deploy.md`) e testar na página Administração.
2. Na Administração, **Começar do zero** (guarda uma cópia do que havia) e **Criar códigos** (um por professor,
   `Para quem` = nome da escola).
3. Mandar a cada professor: o link, o código e os três arquivos `guia-do-professor.md`, `checklist-do-professor.md`
   e `questionario.md` (como PDF ou no corpo da mensagem). Questionário: copiar para um Google Forms.
4. Combinar prazo (sugestão: 2 semanas) e um canal para dúvidas.

## Durante

- Uma vez por semana, na Administração, **Baixar os dados do piloto (CSV)**: uma linha por material, com a IA que
  gerou, as versões abertas pelos alunos, as estrelas e as sugestões (sem nome de aluno).
- Erro relatado: anotar no repositório (issue no GitHub) com o print e o material, se o professor permitir.
- Não trocar a IA no meio de um professor sem anotar a data: cada material guarda a IA que o gerou, mas a
  comparação fica mais limpa por blocos.

## O que medir e como decidir a IA

| Pergunta | De onde vem | Bom sinal |
|---|---|---|
| A IA mantém o conteúdo? | questionário (14, 16) + conceitos ✗ na revisão + `ferramentas-do-time/comparar-ias.bat` | nenhum erro de conteúdo; 0 conceitos sumidos |
| A IA responde sem travar? | relatório do comparador (falhas, novas tentativas) | menos de 1 falha a cada 10 materiais |
| O texto ficou mais fácil de verdade? | comparador (palavras por frase, plano B) + nota da versão Texto mais direto | até 12 palavras por frase; pouco plano B |
| Os alunos gostam? | CSV (estrelas por IA, versões abertas) | média de estrelas maior que 3,5 |
| Pode treinar com o conteúdo? | catálogo da Administração | "não": obrigatório antes de usar com aluno real |

Regra simples para decidir: **elimine** as IAs que mudam o sentido (pergunta 14) ou que treinam com o conteúdo;
entre as que sobram, fique com a de **menos plano B e mais estrelas**. Se a melhor for paga, a conta de custo está em
`docs/negocio/README.md` (com o Claude Haiku, menos de R$ 0,05 por material).

## Depois

1. Baixar o CSV final e exportar as respostas do questionário.
2. **Começar do zero** (a cópia fica em `backend/arquivo/` no PC, ou só o resumo na nuvem).
3. Escrever o resultado em `docs/pilotos/resultados-AAAA-MM.md`: números, 3 a 5 citações, as histórias (sem nome) e
   as decisões. Registrar as decisões no `CLAUDE.md`.
