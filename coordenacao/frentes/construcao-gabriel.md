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
Atualizado em 07/12 (Coordenação, na criação da ficha).
- Resultado principal: ficha criada; o que a Coordenação fez em 07/12 está em `auditoria.md`, seção 9.
- Decisão que preciso: nenhuma.
- Próximo prompt sugerido: o da mensagem de abertura.
