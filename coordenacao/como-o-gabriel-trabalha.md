# Como o Gabriel trabalha (para todo Claude que atende o Gabriel)

Tirado das conversas de 30/10 a 06/12. Atualizar quando ele corrigir o jeito de trabalhar.

## Como ele pede
- Manda **tudo de uma vez**: vários pedidos numa mensagem longa, com anexos (PDFs reais, prints, posts, mensagens
  encaminhadas do Ricardo). Espera que **cada item** seja tratado, inclusive os ditos de passagem.
- Pede para **perguntar em vez de inventar**, sempre com a sugestão recomendada já escrita, e para **repetir a
  pergunta até a coisa funcionar** (acesso ao Git, às pastas, à chave).
- Quer **poder de decisão**: lista de opções com a recomendada primeiro; nada grande sem a escolha dele.
- Cuida do uso de tokens (a conta é dividida). Se o trabalho não couber, parar, salvar o estado no Git e perguntar.
- Escreve rápido, sem acento às vezes: ler com atenção ao sentido, não às palavras.

## Como ele analisa (o que procurar antes de dizer "pronto")
- **Abre a versão gerada e olha**: diagramação, ordem das figuras, figura repetida ou faltando, partes do "um pedaço
  por vez" (uma questão por parte), cartões de questão, alternativas, fórmulas (barra, seta, índice, expoente,
  fração, matriz), acentos do LaTeX, ligaduras, títulos que são enunciado, caixas que engolem questões.
- Testa com **material difícil de verdade**: provas do ITA, listas de cálculo, seminários exportados como imagem,
  relatórios, desenho técnico. Um erro achado por ele vira teste (`backend/testes/`) e entra na vitrine.
- Quer ver **prints** e números (antes e depois), e o que **já foi reclamado antes** conferido de novo.
- Pergunta sempre: **é útil para quem tem deficiência e para quem não tem?** O manual bate com o que a plataforma faz?
- Quer **confiança**: nada de mensagem que assuste o professor; erro com frase calma e código curto.

## Postura sobre erros (pedido de 07/12)
Ele quer que um erro corrigido **não volte** em material novo. Por isso: achar a causa geral, cobrir as variações
(outro editor, outra numeração, outra fonte) e um caso vizinho que não pode quebrar, em `test_variacoes.py`.
Exemplo de 07/12: "01 Texto" sem pontuação não virava questão; a correção cobre também "01" sozinho na linha,
"a. 2 m/s²", "a Uma panela…", e garante que "1 kg de farinha" e "Marque a e b" continuam frases.

## Os 4 chats dele (desde 07/12)
Coordenação, Construção (Professor e escola + Versões), Manual e pesquisa, Revisor. Fichas em `coordenacao/frentes/`.

## Onde pedir cada coisa

| Quero… | Conversa |
|---|---|
| ver tudo, decidir, juntar o trabalho com o Ricardo, organizar, consertar algo grave já | Coordenação (Gabriel) |
| testar um PDF novo, ver prints, relatório de erros | Revisor (Gabriel) |
| corrigir leitura de PDF, diagramação, fórmulas, partes, figuras, áudio | Construção (Gabriel) |
| painel do professor, escola, família, aluno, senha, gabarito, relatório, piloto, guia | Construção (Gabriel) |
| manual, critérios, pesquisa, base de dados, curso | Manual e pesquisa |
| Leitura Fácil, descrição de imagem, IA paga | IA (Ricardo): pedir pela caixa dele |
| site, cores, animações, Libras do site | Interface e marca (Ricardo): pela caixa |
| raio-x, selo, API de parceiros | Para fora (Ricardo): pela caixa |
| plano de negócio, preço, custos | Negócio (Ricardo): pela caixa |

Pedido "tudo de uma vez" numa conversa de frente: a frente faz a parte dela e escreve o resto como itens na caixa
do dono (`coordenacao/caixa/`) ou na fila (`estado.md`), e diz ao Gabriel onde cada item foi parar.
