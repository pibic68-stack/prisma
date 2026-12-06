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
Atualizado em 06/12, 2ª sessão (Claude do Ricardo).
- Resultado principal: G9 a G12 aprovados pelo Ricardo e construídos no PR #7 (junto com o banco de provas).
  Banco com o Gemini 3.1 Flash-Lite de verdade: **101 de 103 bons** (34 pedidos); antes, 6 de 7. Dos 16 pendentes,
  11 agora são pegos. Achado: o pedido que espera JSON ia primeiro pelo caminho `interactions`, que ignora o formato;
  agora vai primeiro pelo `generateContent` (G12).
- Decisão que preciso: nenhuma agora. Os 5 pendentes que sobram (3 de trecho trocado, 2 de sentido) pedem um juiz;
  a proposta vem quando houver IA paga ou uma professora para conferir uma amostra.
- Pedidos para outras frentes: revisar e juntar o PR #7 (Revisor ou Coordenação).
- Próximo prompt sugerido: "Frente IA: o PR #7 foi revisado? Se sim, rode o teste real nos 4 materiais e compare
  com 06/12. Depois proponha o juiz para trecho trocado."
