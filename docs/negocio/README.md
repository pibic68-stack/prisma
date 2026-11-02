# Plano de negócio do PRISMA

Esta pasta guarda o plano de negócio, os números e o caminho até ele virar negócio de verdade.

| Arquivo | O que é |
|---|---|
| `plano-de-negocio-prisma.pdf` | **slides** 16:9 (29 slides), para apresentar |
| `plano-de-negocio-prisma-A4.pdf` | **documento** A4 (15 páginas), para ler e enviar |
| `modelo.py` | **todos os números**: dados com fonte (`DADOS`), hipóteses do time (`HIPOTESES`), planos e projeção de 36 meses |
| `gerar_pdf.py`, `gerar_pdf_a4.py` | montam os PDFs a partir do `modelo.py` (nunca edite o PDF à mão) |

Mudou um número? Edite `modelo.py`, confira com `python docs/negocio/modelo.py` e gere os PDFs de novo com
`python docs/negocio/gerar_pdf.py` e `python docs/negocio/gerar_pdf_a4.py` (precisa do `playwright`; no Windows usa
o Edge, no Linux o Chromium do playwright).

## O que mudou depois do hackathon (versão 2, 02/11/2026)

A banca deu 1,04 em Negócio na final e disse: "falta definir quem paga pelo PRISMA (rede, escola ou família) e
quanto". **Isso já estava no plano**, mas na final o slide do plano saiu da apresentação. Lição: o que está só no
PDF não conta; **quem paga e quanto tem de ser dito em voz alta**, em uma frase:

> **Quem paga é a escola: cerca de R$ 60 por aluno por ano, em 3 planos por tamanho. O professor pode começar
> sozinho, de graça ou por R$ 24,90 por mês, e é ele que abre a porta da escola.**

Novidades da versão 2:
1. **Planos de professor** (Grátis e Professor+), já no cadastro do site. No piloto, um **código de piloto** libera tudo.
2. **Dois caminhos até a escola**: de cima para baixo (coordenação, teste de 14 dias) e de baixo para cima (professor
   usa, depois leva a escola).
3. **Custo da IA com uma IA paga e sem treino** (Claude Haiku 5.5, R$ 0,02 por material), porque com aluno real a IA
   gratuita não serve (LGPD). O Gemini pago dá R$ 0,07. Nos dois casos, a IA não decide o preço.
4. Resultado do cenário base: lucro todo mês a partir de abr/2029, investimento necessário de cerca de **R$ 245 mil**
   (antes, R$ 393 mil), 358 escolas e 1.324 professores pagantes no fim de 2029. O pedido de R$ 500 mil ficou com
   folga grande: **o time precisa decidir** se mantém (mais segurança) ou reduz (menos participação cedida).

## Explicação didática: como o dinheiro anda

- **Receita recorrente**: a escola paga todo ano (ou semestre); o professor, todo mês. Ninguém compra uma vez só.
- **Ticket**: quanto entra, em média, por cliente. Escola: R$ 1.456 por mês. Professor+: R$ 23,45 por mês.
- **Custo variável**: o que cresce com cada cliente (IA, servidor, impostos, taxa do Pix ou cartão).
- **Margem de contribuição**: ticket menos custo variável. Escola: R$ 1.216 por mês. Professor+: R$ 19,86.
- **CAC** (custo de aquisição): quanto gastamos para conquistar um cliente. Escola: R$ 6.000 (visita, evento,
  comissão, teste acompanhado). Professor: R$ 35 (conteúdo, indicação).
- **Payback**: em quantos meses a margem paga o CAC. Escola: 4,9 meses. Professor: 1,8 mês.
- **Churn**: quantos cancelam. Escola: 20% por ano (conservador). Professor: 6% por mês (professor sozinho desiste mais).
- **LTV/CAC**: quanto um cliente rende na vida dele, dividido pelo que custou. Acima de 3 é saudável. Escola: 7,3.
  Professor: 9,5.
- **Ponto de equilíbrio**: o mês a partir do qual todo mês dá lucro.
- **Investimento necessário**: o pior saldo acumulado do caixa antes do equilíbrio (é o que um investidor cobre).

## Passos curtos (próximos 3 meses)

| Quando | O quê | Como saber que deu certo |
|---|---|---|
| nov/2026 | Post da final; site novo na Vercel; códigos de piloto | site no ar, 10 professores interessados |
| nov a dez/2026 | **Piloto com 5 a 10 professores** (`docs/pilotos/`) | tempo medido, nota das versões, IA escolhida, 1 história real |
| dez/2026 | Conversa com a LEPV e mentores; revisar preços com o questionário | preço do Professor+ validado (pergunta 24) |
| jan/2027 | Escolher a IA definitiva (paga se houver aluno real); cobrança do Professor+ (Pix por um intermediador de pagamento); termos de uso e política de privacidade | primeiro professor pagando |
| fev/2027 | Lançamento no começo do ano letivo; 3 escolas em teste de 14 dias | 1 escola assinando |

## Passos longos

| Quando | O quê |
|---|---|
| 2027 | 25 escolas particulares e 150 professores pagantes; produto guiado pelos dados dos pilotos; inscrição em programas de apoio a startups e editais de inovação em educação |
| 2028 | Rodada anjo, contratação de vendas e suporte; 100 escolas novas; integração com sistemas de gestão escolar |
| 2029 | Redes públicas (prefeituras), com casos de uso das particulares; lucro todo mês |
| depois | Plano para famílias (lição de casa), sinalário de Libras compartilhado entre escolas, parceria com CAP para braille |

## Ideias para integrar ao plano (ainda não estão no PDF)

- **Escola amiga do piloto**: desconto no primeiro ano para as escolas dos professores do piloto.
- **Plano para o AEE / sala de recursos**: o professor do AEE adapta para vários professores da escola.
- **Relatório para o PEI**: o PRISMA registra cada adaptação feita; vira um anexo do Plano Educacional Individualizado.
- **Preço para rede pública por aluno atendido**, pago com recursos do Fundeb (R$ 60 por aluno é cerca de 1% do mínimo).

## O que ainda precisamos (dados para pedir ou medir)

1. **Questionário do piloto**: quanto o professor pagaria e quem ele acha que deve pagar (perguntas 23 e 24).
2. **Tempo real** de adaptação à mão e no PRISMA (perguntas 4, 6 e 7): é a base do "o preço volta 4 vezes".
3. Preços de ferramentas que professores já pagam (assinaturas de IA, plataformas de atividades) para comparar.
4. Taxas de um intermediador de pagamento (Pix e cartão) para trocar a hipótese de 2%.
5. As anotações da conversa com a LEPV.
