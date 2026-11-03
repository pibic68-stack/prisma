# Ideia: modo sem internet

## O problema

Muitas escolas têm internet fraca ou nenhuma na sala. O aluno que mais precisa da versão adaptada pode ser o que
menos tem internet em casa. Hoje, o aluno precisa entrar no site para abrir os materiais.

## Como funcionaria

Três partes, que podem vir separadas:

1. **Baixar a aula** (a mais simples): no painel, o professor clica em **Baixar para usar sem internet** e recebe um
   `.zip` com as versões em HTML. Cada versão já é uma página só, que abre com dois cliques, sem internet. Dá para
   passar por pen drive ou WhatsApp.
2. **Guardar no celular do aluno**: na biblioteca, um botão **Guardar neste aparelho**. A página fica no celular e
   abre depois, sem internet (tecnologia: *service worker*). As estrelas e a sugestão são enviadas quando a
   internet voltar.
3. **PRISMA na escola**: o `publicar.bat` já roda o PRISMA no computador da escola e mostra o endereço no Wi-Fi
   (`http://IP:8000`). Os alunos abrem pelo Wi-Fi da escola, mesmo sem internet. Só a produção com IA precisa de
   internet.

## O que já existe para aproveitar

- As versões já são páginas HTML com o estilo dentro do próprio arquivo (as imagens ficam na pasta `imagens/` ao lado). O site também abre sem internet.
- A voz do Ouvir é a do próprio aparelho (funciona sem internet na maioria dos celulares).
- O `publicar.bat` já liga o servidor na rede local.

## O que NÃO funciona sem internet

- Gerar as versões (a IA está na nuvem). O professor gera antes, com internet, e leva pronto.
- VLibras (precisa baixar o avatar).

## Riscos

- Material guardado no celular pode ficar velho se o professor corrigir. Mostrar a data e um aviso "tem versão
  nova" quando a internet voltar.
- O zip passado de mão em mão sai do controle da escola. Não pôr dado de aluno nele (hoje as versões não têm).

## Perguntas para o time

1. Qual parte primeiro? (Sugestão: a 1, o zip, é a mais rápida e já ajuda.)
2. Alguma escola do piloto tem esse problema de verdade? Vale perguntar no questionário.
3. O zip leva todas as versões ou só as que a turma usa?
