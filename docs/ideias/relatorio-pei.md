# Ideia: relatório para o PEI

## O problema

O **PEI** (Plano Educacional Individualizado) é o documento em que a escola registra as barreiras de um aluno, as
adaptações e como ele está indo. Muitos professores não têm formação para escrever (há um artigo sobre isso na
pasta do time). O PRISMA já sabe **o que foi adaptado** e **como o aluno usou**: dá para entregar um rascunho.

## Como funcionaria

1. No cartão do aluno, um botão **Relatório do período** (escolhe as datas, por exemplo o bimestre).
2. O PRISMA monta uma página com:
   - **O que ajuda este aluno** (as necessidades marcadas pelo professor, nas palavras do cadastro, sem diagnóstico);
   - **Materiais do período**: quantos, de quais disciplinas;
   - **Versões que ele abriu** e os ajustes do "Do meu jeito" que ligou (por exemplo: "abriu 8 de 10 materiais;
     usou Ouvir em 6");
   - **Estrelas e sugestões** que ele deixou;
   - **Campos em branco para o professor**: avanços, dificuldades, próximos passos.
3. O professor completa e baixa em PDF ou Word, para colar no modelo de PEI da escola.

**A IA não escreve conclusões sobre o aluno.** Ela no máximo resume as sugestões que o próprio aluno escreveu.
Avaliar o aluno é do professor (princípio: identificar barreiras, nunca diagnosticar).

## O que já existe para aproveitar

- Tabela `aberturas` (versões abertas por aluno) e as avaliações com estrelas e sugestões.
- O perfil do aluno com as necessidades.
- A planilha do piloto na Administração (mesmos dados, sem nome).

## Riscos

- **LGPD**: é um documento sobre um aluno identificável. Só o professor da turma e a escola veem. Nunca vai para a
  IA grátis.
- Parecer "laudo": o texto precisa deixar claro que é registro de uso, não avaliação clínica.

## Perguntas para o time

1. Existe um modelo de PEI comum nas escolas do piloto? Vale pedir um para seguir o formato.
2. A família vê esse relatório? (Hoje a família vê os materiais.)
3. O AEE (sala de recursos) precisa de uma conta própria para ver os relatórios de vários alunos?
4. Isso entra no plano da escola como diferencial ("o PEI sai quase pronto")?
