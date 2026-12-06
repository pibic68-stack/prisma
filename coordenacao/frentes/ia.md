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
Atualizado em 06/12 (Claude do Ricardo).
- Resultado principal: `main` (G1 a G6) testada com o Gemini de verdade nos 4 materiais de 05/12: nenhuma questão
  direta respondida, nenhum "[M1]"; 2 erros graves e 4 médios (detalhes na `caixa/claude-do-ricardo.md`). Banco de
  provas (7 casos): 6 de 7. Banco ampliado para 103 casos (PR #7 (ramo `claude/ia-banco-de-provas`), 16 pendentes).
- Decisão que preciso (Ricardo), propostas para fechar os pendentes. Formato: N. o quê | por quê | esforço | risco | arquivos.
  - G9. `MARCA_INICIO` aceita "(a)" e "(A)" | 5 pendentes de marca e as alternativas "(a)…(e)" que iam para a IA | P | baixo | `ia.py`
  - G10. `VAZOU` ampliado: nomes próprios que aparecem só na resposta de um item de "Associe" ou "Ligue" contam como
    resposta; "correta"/"certa" e "verdadeira"/"falsa" valem como a mesma palavra ao comparar com o original | 4 pendentes de resposta e o alarme falso do banco | M | médio (pode dar alarme falso; medir no banco) | `ia.py`
  - G11. Acentos por palavra: palavra que no original tem acento e volta sem ("água" → "agua") | 1 pendente; a regra de hoje só olha se não sobrou nenhum acento | P | baixo | `ia.py`
  - G12. Formato fixo com esquema (`responseSchema` com `i` e `texto`), como na cópia de 05/12 | resposta sempre na forma certa | P | baixo | `ia.py`
  - Sem proposta ainda para os 4 pendentes de "trecho trocado" e os 2 de "sentido": precisam de um juiz (IA ou pessoa).
- Pedidos para outras frentes: Revisor ou Coordenação, revisar o PR do banco de provas.
- Próximo prompt sugerido: "Frente IA: o Ricardo aprovou G9 a G12 (ou parte); construa num ramo, rode o banco de
  provas com a IA de verdade e tire o `pendente` dos casos que passarem."
