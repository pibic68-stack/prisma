# Pedimos a você: materiais de teste e dados

Os erros mais importantes da PRISMA foram achados com material de verdade (provas do ITA, seminário exportado como
imagem, lista de desenho técnico). Esta lista diz o que ainda falta. Como mandar: anexe no chat da Coordenação ou do
Revisor com a frase "material de teste". Arquivo de terceiros fica em `materiais-teste/do-time/` (fora do Git);
material do time ou público pode entrar em `materiais-teste/`.

## Materiais de teste que queremos (prioridade)

Novo (07/12): **lista com gabarito em arquivo separado** de outras disciplinas (Química, Matemática), **exercício de
completar lacunas** em PDF do Word e do LaTeX, e **vídeo ou animação** que o time ache bom, para virar exemplo-modelo.

| Prio | O quê | Por quê (o que pode quebrar) | Já temos |
|---|---|---|---|
| A | Provas do ITA de outros anos e fases (Física, Química, Matemática, Português) | LaTeX sem T1, vetores, matrizes, figuras com rótulos, colunas | 3 (2019, 2021, 2024) |
| A | Provas do IME e do ENEM (com imagem, gráfico e tabela) | gráfico como imagem, tabela, texto em duas colunas | nenhuma |
| A | Listas feitas no Word com fórmula do MathType ou fonte Symbol | símbolos na área particular (⇌, α), equações quebradas | 1 (química ITA 2019) |
| A | Lista com alternativas ou enunciado DENTRO de imagem | precisa virar texto (decisão 06/12) | 1 (desenho técnico) |
| A | Foto de celular de uma folha (torta, com sombra) | foto vira material pela IA (07/12) | 1 (caderno de tonicidade) |
| B | Desenho técnico, mapas, gráficos de física com muitas figuras | quadro de figuras, ordem, repetição | 1 |
| B | Material de alfabetização e de matemática do 1º ao 5º ano | Leitura Fácil e P7 (concreto) | ciclo da água |
| B | Slides (.pptx) com foto e vídeo | slide como imagem, ordem das fotos | 1 seminário |
| B | Áudio e vídeo curtos de aula (até 5 min) | transcrição e "o que aparece na tela" | os do time |
| C | Material em inglês ou espanhol | idioma, Leitura Fácil em outra língua | nenhum |
| B | Tabela grande que passa de uma página (horário, tabela periódica) | tabela cortada pela página | nenhum |
| B | Texto em duas colunas de jornal ou revista, com notas de rodapé | ordem de leitura, nota no meio do texto | nenhum |
| B | Tirinha ou quadrinho (fala dentro do balão) | texto dentro da imagem, ordem dos quadros | 1 (07/12); queremos 2 ou 3 com mais quadros |
| B | Gráfico de função e mapa com legenda | descrição de imagem, legenda de cores | nenhum |
| B | PDF de formulário (com campos) ou protegido contra cópia | leitor não consegue o texto | nenhum |
| C | Apostila escaneada colorida, com marca d'água | escaneado com ruído, marca d'água no texto | nenhum |
| C | Partitura ou material de música; material de Libras com fotos de sinais | símbolos fora do alfabeto, fotos em sequência | 1 partitura (07/12); Libras nenhum |

Registro do que já testamos (sem os arquivos): `coordenacao/base/materiais-testados.md`.

## Dados e pessoas

| Prio | O quê | Para quê |
|---|---|---|
| A | 2 ou 3 pessoas daltônicas testando "Cores com sinais" e o simulador (10 min) | decidir se fica |
| A | 1 professora de AEE (atendimento educacional especializado) olhando 3 versões | validar Leitura Fácil, Letras grandes, Ouvir |
| B | Alunos com baixa visão ou dislexia, com termo (piloto) | P3.8: texto testado com o público |
| B | Evidência brasileira de que a Leitura Fácil melhora a compreensão | pitch e manual |
| C | Norma ABNT NBR 17225 (acessibilidade web) [CONFIRMAR ano e acesso] | raio-x e manual |

## Novos (06/12, 5ª rodada): para testar gabarito e responder na tela
| # | O quê | Por quê | Para onde |
|---|---|---|---|
| R1 | 3 listas reais **com gabarito no fim** (de disciplinas diferentes) | a busca do gabarito só foi testada com material do time | `base/` (fora do Git) |
| R2 | 2 listas com **"Resposta:" ou "Resolução:" logo depois de cada questão** | é o caso mais arriscado: não pode engolir a questão seguinte | `base/` |
| R3 | 1 apostila com **exemplo resolvido** no meio da explicação | a resolução do exemplo tem que ficar | `base/` |
| R4 | 1 prova em **2 colunas** feita em editor de apostila (Word ou Canva) | testar a ordem de leitura com arquivo de verdade | `base/` |
| R5 | 1 lista em que o gabarito venha em **tabela** ("Questão | Resposta") | formato que ainda não foi testado | `base/` |
