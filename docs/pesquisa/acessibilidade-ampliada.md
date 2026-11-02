# Braille, Libras e outras necessidades (02/11/2026)

O que o PRISMA passou a fazer, por quê, e onde para. Base: os documentos que o Adler juntou na pasta `hack`
(lista no fim).

## Braille

**O que existe no Brasil.** A transcrição de material didático é feita pelos Centros de Apoio Pedagógico (CAP) e
pelo AEE, no **Braille Fácil** (Instituto Benjamin Constant e NCE-UFRJ). O programa recebe **texto comum** e faz
sozinho a conversão para braille, a formatação da página e a impressão, seguindo a Grafia Braille para a Língua
Portuguesa (MEC, 2018).

**O que o PRISMA faz** (`backend/adaptador/braille.py`):
- gera um `.txt` nas convenções do Braille Fácil (manual 4.0): parágrafo separado por linha em branco; linha que
  começa com espaço não é juntada (listas, alternativas); 10 espaços centralizam o título; `<*** ... ***>` é
  anotação para o transcritor e não é impressa;
- marca o que precisa de decisão humana: **fórmulas** (conferir pelo Código Matemático Unificado) e **imagens de
  exercício** (Normas Técnicas, item 5.5: a descrição pode entregar a resposta; o transcritor decide se faz o
  desenho em relevo);
- tira os símbolos de cor (▲ ●...) e mantém o nome da cor;
- mostra uma **prévia em braille grau 1** (Unicode) para conferência, pela tabela da Grafia: alfabeto, letras com
  diacríticos (á 12356, ç 12346, ã 345...), maiúscula (46), palavra toda em maiúscula (46 46), número (3456),
  vírgula decimal (2), letra a-j depois de número (5), ordinais (5ª série + a/o). Testado com os exemplos do MEC.

**Onde para.** Matemática em braille (CMU) é complexa e muda o sentido se errar: fica em texto linear com
anotação. Imagens táteis exigem pessoa e equipamento. O PRISMA **não substitui o transcritor**: poupa a digitação.

**Próximo passo.** Pedir a um CAP ou ao IBC que abra dois ou três arquivos no Braille Fácil e diga o que ajustar.

## Libras

**O que os estudos dizem.** Para o surdo, o português escrito é segunda língua (Lei 14.191/2021, educação bilíngue).
Sinais de termos científicos **não são padronizados**: os sinalários são feitos por instituições locais e variam
por região (Malacarne e Oliveira, 2018). Não existe tradução automática confiável para Libras.

**O que o PRISMA faz:**
- **VLibras** (governo federal, gratuito) na versão Do meu jeito, carregado só quando o aluno liga "Libras". É um
  avatar que traduz o texto: serve de **apoio**, não substitui intérprete;
- **sinais por conceito**: na revisão, o professor (ou o intérprete) cola o link do vídeo do sinal que a escola usa
  para cada conceito-chave; os links aparecem no fim da versão Do meu jeito;
- Leitura Fácil, transcrição de áudio e vídeo e conceitos-chave, que ajudam quem lê português como segunda língua.

**Onde para.** Vídeo em Libras de verdade é com intérprete. Fica para depois: guardar um sinalário da escola
(termo → vídeo) para reaproveitar em todos os materiais.

## Outras necessidades (sempre o que ajuda, nunca o diagnóstico)

| Necessidade no cadastro | O que liga | Base |
|---|---|---|
| Um pedaço por vez | Do meu jeito mostra uma parte de cada vez, com barra de progresso (TDAH, TEA) | P6 do Manual; suporte visual para TEA (mapeamento sistemático na pasta hack) |
| Mais espaço entre linhas e letras | espaçamento de linha 2,1, mais espaço entre palavras e letras (dislexia) | Guia de estilo para a dislexia, British Dyslexia Association: linha 1,5 ou mais, sem itálico, sem caixa alta, fundo creme, 60 a 70 caracteres por linha |
| Desafios para ir além | a IA propõe até 3 desafios (pergunta de investigação, projeto, conexão com outra disciplina); o professor confere | "Diferencie, porém não acrescente": nada de mais exercícios iguais (30 atividades para alunos com altas habilidades; Enriquecimento para um aluno com altas habilidades) |
| Apoio em Libras | liga o VLibras na Do meu jeito | acima |
| Material em braille | gera o arquivo para o Braille Fácil | acima |

O guia da dislexia já batia com o Manual (P2: fundo creme, sem caixa alta, linhas curtas). Fonte especial para
dislexia não entrou nas versões: a barra de acessibilidade do site já tem, e a Atkinson Hyperlegible é feita para
ler com facilidade.

## Documentos usados (pasta `hack`)

- MEC/SECADI. *Grafia Braille para a Língua Portuguesa*. 3ª ed., 2018.
- MEC. *Código Matemático Unificado para a Língua Portuguesa* (CMU).
- MEC/SEESP. *Normas Técnicas para a Produção de Textos em Braille*.
- IBC/SECADI. *Apostila de transcrição no Braille Fácil*, 2021.
- NCE-UFRJ/IBC. *Manual do Braille Fácil 4.0*.
- MALACARNE, V.; OLIVEIRA, V. R. A contribuição dos sinalários para a divulgação científica em Libras. *Ensino em
  Re-Vista*, v. 25, n. 2, 2018.
- INES. *Dicionário Digital da Língua Brasileira de Sinais*, v. 1.0 (material técnico-pedagógico, 2002).
- GAMA, F. J. *Iconographia dos Signaes dos Surdos-Mudos* (INES, série histórica, 2011).
- British Dyslexia Association. *Guia de estilo para a dislexia* (tradução autorizada).
- Grupo Rhema Educação. *30 atividades para alunos com altas habilidades*.
- *Enriquecimento para um aluno com altas habilidades* (artigo na pasta hack).
