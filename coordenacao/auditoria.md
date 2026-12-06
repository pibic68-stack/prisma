# Auditoria da plataforma (06/12/2026)

Feita pela Coordenação no `main` de 05/12 (commit 8cb71f7) com o PyMuPDF de verdade. Os testes com a IA
real não rodaram aqui (o Google é bloqueado neste ambiente); os números da IA vêm do teste do Ricardo de 05/12.

## 1. Utilidade de cada função

Nota: **alta** (resolve uma barreira real e é usada), **média** (útil, mas pouco usada ou com defeito),
**baixa** (pouco efeito hoje). Ação: manter, melhorar, congelar (não investir até ter usuário) ou decidir.

| # | Função | Utilidade | Por quê | Ação |
|---|---|---|---|---|
| U1 | Modos de daltonismo do **site** | **baixa** | Trocam 7 das 21 cores da paleta; 138 cores escritas direto no CSS e a imagem da escola não mudam. E o site já não depende de cor para nada importante (regra P1), então o daltônico quase não precisa do modo | **decidir** (Precisa de você, 2) |
| U2 | Legenda de cores e símbolos nas **imagens dos materiais** | alta | É onde a cor carrega informação ("a seta vermelha é a evaporação") | melhorar: o xadrez de símbolos sobre a água fica carregado (print `2-imagem-cores-ampliada`); testar com daltônicos |
| U3 | Leitura Fácil | alta | Núcleo da proposta | melhorar: em listas de exercícios só 51% dos trechos saem bons (G1 a G4 levam a 97%) |
| U4 | Ouvir (voz do navegador, lê fórmulas) | alta | Sem custo, sem IA | manter |
| U5 | Letras grandes (amarelo no preto) | alta | Baixa visão | manter |
| U6 | Do meu jeito | média | Junta os ajustes; pouca gente sabe que existe | manter; explicar no guia do aluno |
| U7 | Braille (.txt para o Braille Fácil) | média | Só serve a quem tem impressora braille; matemática ainda linear | manter escondido do aluno; matemática pelo CMU (C) |
| U8 | Libras (VLibras) | média | O avatar ajuda em palavras soltas; não substitui intérprete | manter como opção; não prometer mais que isso |
| U9 | Desafios para ir além | média | Bom para altas habilidades; qualidade da IA não medida | medir no banco de provas |
| U10 | Questões em cartões, fórmulas, tabelas, caixas | alta | Visual que o time pediu; raio-x das versões 88 a 100 | manter |
| U11 | Estrelas e sugestão do aluno | média | Existe, mas o alerta de nota baixa (P9.4) não existe | melhorar (Fila A) |
| U12 | Envio em lote, relatório do professor (.zip) | alta | Economiza tempo do professor; relatório serve ao piloto | manter |
| U13 | Raio-x e selo | média | Vitrine boa, mas a nota engana (página "maquiada" ganha 100) | melhorar antes de divulgar; selo congelado |
| U14 | API de parceiros | baixa | Nenhum parceiro ainda | congelar |
| U15 | Painel da escola e pagamento "em breve" | baixa | Ninguém paga ainda | congelar |
| U16 | Família tira material do painel do aluno | baixa | Ninguém pediu | congelar |
| U17 | Cena animada (dia e noite) | média | Marca e encanto; tem "Pausar animações" | manter |
| U18 | Mini curso e certificado | média | Bom para formar o professor; texto precisa seguir o manual v1.2 | revisar junto com a decisão 3 |
| U19 | Modo do time e diagnóstico | alta (para o time) | Esconde detalhes técnicos do professor | manter |
| U20 | Cópias de segurança | alta | Sem isso, um erro apaga o piloto | manter; ligar `PRISMA_COPIA_PASTA` no OneDrive |

## 2. Manual × plataforma (fidelidade)

37 critérios são marcados como "automático" no manual; 21 aparecem no código pelo número. Conferindo à mão os
que não aparecem, a maioria existe (fórmulas, tabelas, Libras, Do meu jeito, cartões, estrelas). **Divergências
de verdade** (o manual diz, a plataforma não faz):

| Critério | O que o manual diz | Situação | Recomendação |
|---|---|---|---|
| P7.1 a P7.4 | Material concreto (Cuisenaire, material dourado) e sequência concreto → símbolo | não existe | marcar "planejado"; depois caixa "Para fazer com as mãos" sugerida pela IA (C) |
| P8.1 a P8.3 | Conexões com outras disciplinas e Temas Transversais da BNCC | só em parte (desafio do tipo "conexão") | escrever no manual que hoje é pelo Desafio "conexão" |
| P8.4 | Sala dos professores (ver materiais dos colegas) | não existe (ideia em `docs/ideias/biblioteca-de-professores.md`) | marcar "planejado" |
| P9.3 | Histórico de republicação | só "Gerar de novo", sem histórico | marcar "em parte" |
| P9.4 | Alerta com menos de 3 estrelas | não existe | **mudar a plataforma** (fácil, Fila A) |
| P10.4 | Guia para a família | só na demonstração da página inicial | mudar a plataforma (Fila B) |
| P10.5 | Exportar histórico para o PEI | não existe (relatório do professor é parecido) | marcar "planejado" |
| P5.2 | Duas formas de resposta em toda atividade | não existe | marcar "planejado" (ideia "atividade com resposta") |
| P3.8 | Texto testado com o público | depende do piloto | manter como meta do piloto |

Regra proposta: o manual pode prometer o futuro, mas tem que dizer que é futuro (decisão 3).

## 3. Testes de hoje

- **206 testes**: 155 passam e 51 ficam de fora aqui (os da API precisam do FastAPI, que não instala neste
  ambiente sem internet). No Windows do time, 204 de 206 passaram em 05/12 (as 2 falhas são de arquivo aberto
  na cópia de segurança, só no Windows).
- **Vitrine** (`coordenacao/testes/vitrine.py`): 30 materiais (todas as listas, os do time e 4 PDFs reais
  mandados nesta conversa, que não ganham print) passados por todas as versões, procurando os erros que o time
  já reclamou: marcador [M1] vazando, "[INSERIR IMAGEM]", LaTeX cru, acento solto ("Fra¸c˜oes"), ligadura
  trocada, "o PRISMA", pontilhado solto, número de página "1 / 2".
  - Achado e corrigido: a ligadura "ﬁ" escrita como um caractere só passava crua para o braille e para a busca
    ("topográﬁca", "ﬁctícia"). Teste novo `test_leitura_0612.py`.
  - Achado e corrigido: PDF escaneado sem título ganhava o nome do arquivo ("quimica_1em_lista").
  - **Achado, ainda aberto (frente Versões):** na lista de Geografia 1ª série (print `geografia_1em_lista-ampliada`)
    as questões "01. Às 10h em São Paulo…" e "02. A projeção de Mercator…" entram dentro da caixa "Hoje vamos",
    como itens com bolinha **e** número, em vez de virarem cartões de questão. A caixa engole o que vem depois.
  - Sem regressão nos outros itens.
- **Ainda sem conferência automática** (precisa da IA real, no computador do time): conceitos que somem
  ("condensação", "lençóis freáticos", pedido da banca), gabarito vazado, letra da alternativa perdida.
  Isso entra no banco de provas (Fila A).
- Prints em `coordenacao/painel/prints/` (versão padrão a 1280 px e Letras grandes a 390 px). Neles a fonte
  aparece como a do sistema porque o arquivo foi aberto fora do servidor; no servidor a fonte é a Atkinson.
