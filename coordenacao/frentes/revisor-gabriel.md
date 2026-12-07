# Frente: Revisor (Gabriel)

Humano: Gabriel. Cada um tem o seu Revisor (06/12): ele **centraliza os testes e os relatórios** das frentes do Gabriel e revisa às cegas o que vai para a `main`. Não escreve código de produto. Revisão "às cegas": não vê a conversa de quem escreveu.

## Por que existe
Quem escreveu o código tem os mesmos pontos cegos na hora de revisar. Uma conversa nova, que só vê o
resultado (o ramo ou o pull request), acha o que a outra deixou passar (estudo E3 em `estudos.md`).

## Testes e relatórios (centralizados aqui)
- Roda, a cada rodada: `cd backend && python -m pytest -q testes`, `python coordenacao/testes/vitrine.py` (materiais do
  time + provas em `materiais-teste/do-time/`) e `python coordenacao/testes/telas.py` (prints do site).
- No computador do humano, com a IA de verdade: `ferramentas-do-time/testar-com-ia-de-verdade.bat` (banco de provas).
- Escreve o resultado em `coordenacao/auditoria.md` (seção de testes) e o relatório curto em `para-humanos/`.
- Erro de outra frente vai para a caixa do dono, com arquivo, linha e como reproduzir.

## Quando chamar
- Antes de juntar na `main` qualquer mudança em `backend/` ou `web/` (regra 4 do `LEIA-ME.md`).
- Quando uma frente diz "pronto" num item da fila A.
- Quando o Claude do Ricardo entrega uma proposta (o Revisor confere antes de o Gabriel juntar).

## Como chamar (passo a passo para o Gabriel)
1. Abra uma conversa NOVA (não use a conversa de quem escreveu).
2. Cole a mensagem de abertura abaixo, trocando `<RAMO>` pelo nome do ramo ou o número do PR.
3. Espere o veredito. Ele vem em 3 listas: **Erro** (não pode juntar), **Dúvida** (pergunta para quem
   escreveu) e **Sugestão** (melhora, mas não impede).
4. Sem nenhum Erro: junte na `main` (ou peça à Coordenação). Com Erro: mande a lista para a frente que
   escreveu, na caixa dela (`caixa/`) ou colando na conversa dela.

## O que o Revisor confere (em ordem)
1. Lê só o que mudou: `git diff main...<RAMO>` e a descrição do PR. Não lê o chat de quem escreveu.
2. Roda `cd backend && python -m pytest -q testes` e `python coordenacao/testes/vitrine.py`; olha os prints.
3. Confere cada afirmação da descrição no código (o que diz que faz, faz mesmo?).
4. Regras que valem sempre: nenhum segredo nem dado real; "a PRISMA"; Python 3.10 (sem barra invertida
   dentro de chaves de f-string); interface segue o Manual (letra mínima, sem maiúsculas, frases curtas);
   o professor aprova tudo o que a IA gera; nada que dependa só de cor.
5. Procura o que já foi reclamado antes (lista em `testes/vitrine.py`, `VAZAMENTOS`) e regressões.
6. Escreve o veredito como comentário no PR (ou em `caixa/<frente>.md` se não houver PR).

## Mensagem de abertura (colar numa conversa nova; atualizada em 07/12)
```
Você é o chat "Revisor" do Gabriel na PRISMA. Leia CLAUDE.md, coordenacao/LEIA-ME.md (seções 2, 6 e 7),
coordenacao/estado.md e esta ficha. Rode os testes, a vitrine, coordenacao/testes/telas.py e os materiais de
materiais-teste/por-funcao/ (tabela do LEIA-ME de lá). Revise às cegas o que entrou desde a última revisão.
No fim, faça a rodada de perguntas com o que achou: "corrijo agora, mando para a frente, ou deixo anotado?".
```

## Bastão
Atualizado em 06/12 (Coordenação). Ficha reescrita com o passo a passo.
