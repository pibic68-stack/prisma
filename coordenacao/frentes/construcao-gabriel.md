# Chat 2 do Gabriel: Construção (Professor e escola + Versões)

Humano: Gabriel. Dono de: ver `coordenacao/LEIA-ME.md`, seção 3 (tabela "Chat do Gabriel").

## Papel
Construir e consertar o que o professor, a escola, o aluno e a família usam (painel, envio, aprovação, gabarito,
atividade, biblioteca) E o que a PRISMA lê e gera (leitor de PDF, partes, figuras, fórmulas, áudio, diagramação).
Pergunta-guia: isso economiza tempo do professor e chega inteiro a todo aluno?

## Como trabalha
- **Rodada de perguntas** no começo de cada pedido grande (LEIA-ME, seção 6).
- **Postura sobre erros** (seção 7): causa, 3 variações + 1 caso vizinho em `test_variacoes.py`, testes + vitrine.
- Material novo do Gabriel → `materiais-teste/do-time/` (fora do Git) e uma linha em `coordenacao/base/materiais-testados.md`.

## Mensagem de abertura (colar numa conversa nova)
```
Você é o chat "Construção" do Gabriel na PRISMA (Professor e escola + Versões). Leia CLAUDE.md,
coordenacao/LEIA-ME.md (seções 2, 3, 6 e 7), coordenacao/estado.md e coordenacao/frentes/construcao-gabriel.md.
Trabalhe só nos arquivos da sua frente. Antes de construir, faça a rodada de perguntas (seção 6).
Todo defeito: causa geral + variações em backend/testes/test_variacoes.py (seção 7).
No fim, rode os testes e a vitrine, olhe os prints e atualize o Bastão desta ficha.
Comece pela fila "Construção" de estado.md e me faça a rodada de perguntas.
```

## Fila inicial (07/12)
1. Testar a tela nova do professor (Início + abas, cartão em passos) com o Gabriel e ajustar o que ele achar.
2. Levar o jeito "Início + abas" para os painéis do aluno, da família e da escola (o Gabriel pediu "só o professor
   agora"; perguntar quando ele aprovar o do professor).
3. Partes e figuras: rodar os materiais que o Gabriel mandar na base (pedidos R1 a R5) e cobrir as variações.
4. Lista do 2º EM é foto: testar com a IA ligada (transcrição) e ver se as questões viram cartões.

## Bastão
Atualizado em 07/12 (Construção, 1ª sessão). Ramo `claude/construcao-escuro-avaliador-figura` (precisa de revisão da
Coordenação ou do Revisor antes da `main`: mexe em `backend/` e `web/`).
- Feito: 9.16 avaliador sem caminho de arquivo; 9.17 modo escuro do painel; 9.18 figura recortada nítida na coluna;
  9.19 "um pedaço por vez" no celular (print a 390 px conferido). Variações em `test_variacoes.py`, seções 10 a 13.
  Testes: 317 passaram, 61 pulados (sem FastAPI aqui); vitrine: 30 materiais, 0 com problema.
- **Travado, esperando o Gabriel:**
  1. Partitura que derrubou o site (~15 min): o PDF está em `materiais-teste/do-time/novos-0712/` no computador dele,
     fora das pastas que o Claude alcança. Partituras simuladas (7 páginas, notas como desenho e como letra) saem em
     7 a 23 s: a causa está em algo do arquivo real. Pedido: copiar o PDF para `Downloads\hack`.
  2. Prints do site (modo escuro do painel) e fotos novas do guia: precisam do FastAPI. O pedido de acesso ao
     `site-packages` foi barrado; pedido: copiar `fastapi` e `annotated_doc` para `Downloads\hack\fastapi-copia\`.
- Pedidos para outras frentes: Ricardo avisado na caixa (`raiox.py` e uma linha de `componentes.css`).
- Decisão que preciso: nenhuma nova.
- Próximo prompt sugerido: "Construção: coloquei a partitura e o FastAPI em Downloads\hack. Ache a causa do
  travamento, tire os prints do modo escuro e refaça as fotos do guia."
