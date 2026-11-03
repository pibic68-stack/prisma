# Ideia: biblioteca de professores

## O problema

Cada professor adapta a mesma aula sozinho. "O ciclo da água" do 5º ano é adaptado em milhares de escolas, toda
vez do zero. O relatório pós-evento colocou a **rede social de professores** como fase 7, a última. Esta ideia é a
**versão pequena** dela, que pode vir antes: compartilhar materiais **já aprovados**, sem feed nem conversa.

## Como funcionaria

1. Depois de **Aprovar e publicar**, o professor vê uma caixa: *"Compartilhar este material com outros professores
   do PRISMA?"* (desmarcada por padrão).
2. O professor escolhe a licença (sugestão: CC BY 4.0) e confirma que **o material é dele ou de domínio público**.
3. O material entra na **Biblioteca** com disciplina, ano, assunto e as versões geradas.
4. Outro professor busca ("ciclo da água 5º ano"), abre as versões e clica em **Usar na minha turma**. O PRISMA
   copia o material e **gera de novo** as versões para os alunos da turma dele (as necessidades mudam de turma
   para turma). Ele ainda revisa e aprova (P10).
5. Quem usou pode dar uma nota ao material. O autor vê quantas turmas usaram.

## O que já existe para aproveitar

- O material aprovado já guarda o original, as versões e o `revisao.json` (o que a IA fez e o que o professor
  conferiu).
- A conferência de conceitos e a revisão de imagens: o material compartilhado já passou por um professor.
- O cache da IA: o segundo professor que usa o mesmo material gasta menos IA (custo menor por escola, fase 6).

## Riscos

- **Direito autoral**: professor compartilhando PDF de livro didático. Precisa da confirmação no passo 2 e de um
  botão "denunciar".
- **Dado de aluno escondido** no material (nome numa lista de chamada). Conferir antes de entrar na biblioteca.
- **Qualidade**: um material ruim aprovado às pressas se espalha. As notas ajudam; a curadoria também.

## Perguntas para o time

1. A biblioteca é **aberta** (todos os professores do PRISMA) ou **por escola** primeiro?
2. Quem cuida da curadoria no começo? (Sugestão: o time aprova cada material antes de aparecer.)
3. Isso vira argumento de venda para a escola ("seus professores começam com 500 aulas prontas")?
4. O plano Grátis pode usar a biblioteca, ou ela é do Professor+ e da escola?
