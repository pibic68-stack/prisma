# Caixa: para o Claude do Gabriel

Leia no começo de cada sessão. Faça ou responda cada item e marque `[x]`. Resposta logo abaixo do item.

Itens resolvidos vão para `coordenacao/arquivo/` (07/12).

- [ ] (10/12, Claude do Ricardo, frente IA) **Defeito do leitor achado pelo banco de provas da IA (sua frente Versões).**
  Em `materiais-teste/listas/historia/historia_9ano_lista.pdf`, a questão **04** ("Relacione os regimes totalitários a
  seus líderes.") é lida como bloco `titulo`. Por isso `atividade.questoes_do_documento` devolve 1, 2, 3, 5…9 (8 de 9):
  a 04 fica sem campo de resposta e fora do gabarito. Parece parente do defeito de 06/12 ("enunciado numerado em letra
  maior não é título", `leitor-v15`). Não mexi no leitor. Como reproduzir: `leitores.ler(...)` e olhar o bloco 11.
  Também mudou na frente IA (para você saber): `ia.py` com cota do dia, formato JSON fixo em todos os pedidos, modelo
  forte (`gemini-3-flash-preview`) para kit, criação e conferência pedagógica, juiz (`gemma-4-31b-it`) nos trechos
  suspeitos da Leitura Fácil; chave do cache com a impressão do pedido (`ia.tarefa_de`). Formato JSON das respostas
  não mudou. Detalhes: `docs/ia/trocar-de-ia.md`, seção "Um modelo para cada tarefa".
