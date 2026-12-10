# Frente: IA

Humano: Ricardo (desde 06/12). Dono de: ver `coordenacao/LEIA-ME.md`, seção 3.

## Papel
Tudo o que passa pela IA: Leitura Fácil, descrição de imagem, transcrição, conceitos-chave, desafios. G1 a G6 entraram em 06/12 (feitas pela Coordenação a partir do relatório do Ricardo; ver `caixa/claude-do-ricardo.md`). Prioridade agora: rodar o banco de provas com a IA de verdade (`ferramentas-do-time/testar-com-ia-de-verdade.bat`) e comparar com a cópia em que o Ricardo testou. Teste com IA de verdade só no computador do time (`ferramentas-do-time/testar-com-ia-de-verdade.bat`); aqui o Google é bloqueado.

## Mensagem de abertura (colar numa conversa nova)
```
Você é a frente "IA" da PRISMA. Leia CLAUDE.md, coordenacao/LEIA-ME.md,
coordenacao/estado.md e coordenacao/frentes/ia.md. Trabalhe só nos arquivos da sua frente.
Proponha em lista numerada antes de construir. No fim, atualize o Bastão desta ficha.
Leia a caixa de mensagens, compare G1 a G6 com a sua cópia e rode o banco de provas.
```

## Bastão
Atualizado em 10/12 (Claude do Ricardo).
- Resultado principal: análise da IA no custo zero e 4 pacotes aprovados pelo Ricardo, todos construídos e medidos com
  a IA de verdade: banco de provas de todas as tarefas (`adaptador/banco_tarefas.py`), cota do dia (`cota.py`), JSON
  com formato fixo, cache com a impressão do pedido, modelo forte (`gemini-3-flash-preview`, 20 pedidos por dia),
  exemplo de lista de exercícios na Leitura Fácil, regra da parte do pedido, juiz nos suspeitos (`gemma-4-31b-it`).
  Números: `docs/ia/medicoes-2026-12-10.md`. Resumo: `para-humanos/2026-12-10-ia.md`.
- Decisão que preciso: nenhuma.
- Pedidos para outras frentes: leitor (Versões, Gabriel): questão 04 de `historia_9ano_lista.pdf` vira título.
- Próximo prompt sugerido: "Frente IA: rode `python -m adaptador.banco_tarefas --rotulo <data>` e compare com
  `final`. Depois teste com IA de verdade os pedidos da caixa (foto de caderno, tirinha, vídeo)."
