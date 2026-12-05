"""Gera o relatório "A PRISMA um mês depois" (05/12/2026): resumo de tudo, situação da varredura de 05/11
e o teste da IA com respostas de verdade (Leitura Fácil), com propostas grátis e uma opção barata paga.

Uso:   python docs/pos-evento/gerar_um_mes_depois.py
Saída: docs/pos-evento/a-prisma-um-mes-depois-2026-12-05.pdf (e o .html ao lado, que fica fora do Git)
Usa o visual e as funções de gerar_varredura.py. Para mudar o PDF, mude este arquivo e gere de novo.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import gerar_varredura as V  # noqa: E402  (mesmo visual: CSS, cartões, seções)

e, secao, cartao = V.e, V.secao, V.cartao
SAIDA_HTML = AQUI / "a-prisma-um-mes-depois-2026-12-05.html"
SAIDA_PDF = AQUI / "a-prisma-um-mes-depois-2026-12-05.pdf"
IMG = V.IMG
TESTES = {"total": 206, "passam": 204}      # rodados em 05/12 no main de 06/11 (Windows; 3 pulados)

# ------------------------------------------------------------------ 2. o que fizemos

LINHA_DO_TEMPO = [
    ("out/2026", "Hackathon da LEPV",
     "Finalista entre 16 equipes, nota máxima em Educação (2,50 de 2,5). Primeira versão: site, quatro contas "
     "(escola, professor, aluno, família), versões Padrão, Letras grandes, Ouvir e Leitura Fácil, Manual com 10 padrões."),
    ("02/11", "Repositório novo e o plano das 8 fases",
     "IA trocável, conceitos que não podem sumir (pedido da banca), planos de professor, Do meu jeito, braille, Libras, "
     "desafios, PDF escaneado, dados do piloto, materiais do piloto, plano de negócio v2, produção em segundo plano, "
     "leitor de PDF testado com 34 listas, guia do professor com telas reais."),
    ("04/11", "Versões com cara de livro e a PRISMA para fora",
     "Fórmulas como em livro, questões em cartões, caixas de Exemplo e Atenção, Libras no site inteiro, prisma animado, "
     "raio-x grátis, selo, API de parceiros e Manual v1.2 (58 critérios)."),
    ("05/11", "Confiança e cuidado",
     "Slides com fotos, o professor ajusta o que a IA fez, mensagens calmas com código curto, relatório do professor, "
     "cópias de segurança, Cursinho Exemplo, varredura de 24 itens, sites de fachada do raio-x e a proposta de design "
     "(cena animada, um menu só, “a PRISMA”)."),
    ("06/11", "Provas difíceis",
     "Leitor de PDF para provas do ITA (letras gregas, matrizes, frações dentro de frações), títulos e itens, "
     "descrição de imagem didática, mensagens que passam confiança e versões mais largas no computador."),
]

NUMEROS = [
    ("51", "envios (commits) ao GitHub, em 5 dias de trabalho"),
    ("11.393", "linhas de Python em 30 arquivos do servidor"),
    (f"{TESTES['total']}", "testes automáticos"),
    ("11", "páginas no site, com os quatro painéis"),
    ("58", "critérios no Manual, em 10 padrões"),
    ("34", "listas e fichas de teste, de 5 disciplinas"),
]

# ------------------------------------------------------------------ 3. varredura de 05/11

DECIDIDOS = [
    ("I1", "Demonstração com nomes conhecidos (TEA, Protanopia)", "decisão do RC: fica, com a necessidade ao lado"),
    ("A1", "Fonte pixel nos botões", "decisão do RC: fica (o modo dislexia troca a fonte)"),
    ("I8", "Plurais com parênteses", "em parte: o painel já escreve certo; o raio-x ainda não"),
]
ABERTOS = [
    ("T1", "Dados na nuvem podem se perder", "alto"), ("S1", "Senha da Administração sem limite", "alto"),
    ("T2", "Link dos parceiros bloqueado no iframe", "medio"), ("T3", "Áudio e vídeo e a versão do pacote av", "medio"),
    ("T4", "Testes que falham no Windows", "medio"), ("T5", "Demonstração vazia sem IA", "medio"),
    ("S2", "Mesmo endereço para todos na Vercel", "medio"), ("S3", "Turma trancada por 15 minutos", "medio"),
    ("S5", "Privacidade e termos de uso", "medio"), ("I2", "Apelidos com rótulo na demonstração", "medio"),
    ("I3", "Versões com nomes diferentes", "medio"), ("I4", "Guia da família prometido", "medio"),
    ("I5", "Mensagem manda o professor à Administração", "medio"), ("I6", "Três becos sem saída", "medio"),
    ("A2", "Painel do professor longo", "medio"), ("A5", "Teste com leitor de tela", "medio"),
    ("T6", "Testes no diário de erros real", "baixo"), ("S4", "Administração e cabeçalhos", "baixo"),
    ("I7", "“Em breve” nos painéis", "baixo"), ("A3", "Controles repetidos no Do meu jeito", "baixo"),
    ("A4", "Avaliação antes de abrir a aula", "baixo"),
]

# ------------------------------------------------------------------ 4. a IA hoje

COMO_FUNCIONA = [
    "O leitor divide o material em trechos: parágrafos, questões, alternativas e itens.",
    "A IA lista os conceitos que não podem sumir, junto com os que o professor marcou.",
    "Os trechos vão em lotes de até 6. A IA devolve cada um em Leitura Fácil.",
    "A PRISMA confere cada resposta: conceitos, fórmulas, frases longas e se ficou parecido demais.",
    "O que voltou com problema vai de novo, um por vez, com o aviso do problema.",
    "Se falhar de novo, entra o plano B: o texto original, só dividido em frases curtas.",
]

EXEMPLOS = [
    ("Responde a questão", "Geografia, 6º ano",
     "02 O Sol “nasce” aproximadamente em qual ponto cardeal?",
     "O Sol nasce quase no lado leste. Este lado faz parte dos Pontos cardeais."),
    ("Entrega o gabarito", "História, 7º ano",
     "02) A corveia e a talha eram obrigações dos servos. Elas correspondiam, respectivamente, a:",
     "02) Os servos tinham obrigações. Elas chamavam corveia e talha. A alternativa correta é a letra b. (…)"),
    ("Corrige o falso e perde o “( )”", "Física, 1º ano do ensino médio",
     "( ) Ação e reação se anulam, pois atuam no mesmo corpo.",
     "1-) Ação e reação não se anulam. Elas agem em corpos diferentes."),
    ("Troca o trecho", "Geografia, 6º ano",
     "04 Um mapa tem escala 1 : 100 000. Isso significa que 1 cm no mapa corresponde a:",
     "O ponto entre o Norte e o Oeste é o Noroeste."),
    ("Faz bem no texto corrido", "Ciências, 5º ano",
     "Lá no alto, onde a temperatura é mais baixa, o vapor de água esfria e se transforma em gotinhas muito "
     "pequenas de água líquida, que se juntam e formam as nuvens (…) chama-se condensação.",
     "O vapor de água sobe muito. Lá em cima o ar é frio. O vapor vira gotas pequenas. Essas gotas formam nuvens. "
     "Isso se chama condensação."),
]

CAUSAS = [
    ("A IA não sabe que é exercício", "Alternativas e linhas de verdadeiro ou falso vão sozinhas, misturadas em lotes, "
     "sem o enunciado. Nada no pedido diz “não responda”."),
    ("O “[M1]” inventado", "O pedido de nova tentativa sempre diz “copie os marcadores [M1], [M2]”, "
     "mesmo sem fórmula. A IA inventa o marcador, a conferência recusa e o trecho cai no plano B."),
    ("A conferência olha pouco", "Ela não confere a marca do começo (“( )”, “(a)”), os números, "
     "se o texto é de outro trecho nem se a resposta vazou."),
    ("Falta contexto", "A IA não recebe a disciplina, a série nem o tipo de material."),
]

# ------------------------------------------------------------------ 5. melhorar de graça

COMPARACAO = [
    # rótulo, hoje, A, B
    ("Trechos bons e fiéis (de 96)", "49 (51%)", "93 (97%)", "95 (99%)"),
    ("Erros graves: responde, troca, perde a marca", "31", "0", "0"),
    ("Plano B, sem simplificar", "16 (17%)", "0", "1"),
    ("Tirou os acentos", "0", "3", "0"),
    ("Pedidos à IA", "63", "9", "16"),
    ("Palavras por frase (original 11,1)", "7,6", "7,6", "7,8"),
    ("Facilidade de leitura dos reescritos*", "75 → 81", "73 → 86", "73 → 83"),
]

MELHORIAS = [
    ("G1", "Dizer à IA que é exercício", "Inteligência artificial", "alto", "facil", "Gabriel",
     "O pedido de hoje é feito para texto corrido. Em listas, a IA responde, dá dica, corrige a frase falsa do "
     "verdadeiro ou falso e tira a letra da alternativa.",
     "Acrescentar regras ao pedido (_sistema_lf em ia.py): nunca responder nem dar dica; em verdadeiro ou falso, a "
     "frase mantém o sentido; manter todas as partes do pedido; a marca do começo fica igual; cada trecho é "
     "independente; manter números e datas. Testado: zero questões respondidas.", "testado"),
    ("G2", "Item curto não vai para a IA", "Inteligência artificial", "alto", "facil", "Gabriel",
     "Alternativas e linhas de verdadeiro ou falso já são curtas. Mandá-las para a IA é onde ela mais erra, e gasta "
     "pedidos à toa.",
     "Em transformacoes.leitura_facil, um trecho com marca de questão, até 18 palavras e frases curtas fica como está. "
     "Testado: os pedidos caíram de 63 para 9, e 68 dos 96 trechos ficaram iguais ao original.", "testado"),
    ("G3", "Consertar o “[M1]” inventado", "Inteligência artificial", "alto", "facil", "Gabriel",
     "É a causa de todo o plano B de hoje (17% dos trechos).",
     "Citar os marcadores no pedido só quando o trecho tem fórmula (REFORCO_UM e regra 7). Antes de conferir, apagar "
     "o marcador que não existe no original. Testado: plano B foi de 16 para 0.", "testado"),
    ("G4", "Conferências novas, sem IA", "Inteligência artificial", "alto", "facil", "Gabriel",
     "A conferência de hoje deixou passar 31 erros graves.",
     "Somar a problema_lf: marca do começo igual, números e datas, trecho trocado (palavras em comum com o próprio "
     "original e com o vizinho), resposta vazada (“alternativa correta”, “letra b”) e acentos "
     "sumidos. Testado nas respostas de hoje: pegou 28 de 33 erros, com 1 alarme falso.", "testado"),
    ("G5", "Mandar o contexto do material", "Inteligência artificial", "medio", "facil", "Gabriel",
     "A IA não sabe se escreve para o 5º ano ou para o ensino médio.",
     "Uma linha no pedido com disciplina, série e tipo (texto, lista, prova). O leitor já guarda isso no rótulo do "
     "documento.", "testado junto"),
    ("G6", "Resposta com formato fixo", "Inteligência artificial", "medio", "facil", "Gabriel",
     "Hoje a resposta é um texto que a PRISMA tenta ler como JSON. Às vezes não vem certo e o trecho volta.",
     "Pedir ao Gemini a resposta com esquema fixo (responseSchema). O JSON vem sempre válido.", "testado junto"),
    ("G7", "Modelo maior só na segunda tentativa", "Inteligência artificial", "medio", "facil", "Gabriel",
     "O Gemini 3.5 Flash foi o mais fiel, mas o plano grátis dele recusou 6 de 16 pedidos (limite de uso).",
     "Primeira passada no Flash-Lite, que tem mais cota. Só o que voltar com problema vai para o Flash. "
     "A PRISMA já tem modelos reserva: é usar a mesma ideia.", "proposta"),
    ("G8", "Banco de provas da IA", "Inteligência artificial", "medio", "media", "Gabriel e RC",
     "Hoje não há como saber se uma mudança no pedido melhorou ou piorou a IA.",
     "Guardar os 96 pares deste teste (material do time) com a classificação, e rodar a cada mudança: trechos bons, "
     "respostas vazadas, plano B e pedidos. Os scripts deste teste servem de começo.", "proposta"),
]

# ------------------------------------------------------------------ 6. opção barata paga

PRECOS = [
    # modelo, entrada, saída, custo por material, com US$ 5, observação
    ("Gemini 3.1 Flash-Lite (o de hoje, pago)", "0,25", "1,50", "0,006", "~870", "mesmo código; só ligar o faturamento"),
    ("Gemini 3.5 Flash-Lite", "0,30", "2,50", "0,009", "~550", "mais novo; não testado aqui"),
    ("Gemini 3.6 Flash", "1,50**", "7,50**", "0,030", "~165", "o mais fiel no teste (3.5 Flash)"),
    ("Claude Haiku 5.5", "0,10", "0,50", "0,002", "~2.500", "o mais barato; não lê áudio nem vídeo"),
]

PASSOS_PAGOS = [
    ("Agora: ligar o faturamento do Gemini, com limite",
     "No projeto da chave, ligar o faturamento no Google AI Studio, com limite de US$ 5 a 10 por mês. O código não "
     "muda, os pedidos não treinam a IA do Google e o limite de uso fica bem maior."),
    ("Em seguida: testar o Claude Haiku 5.5 no banco de provas",
     "O mais barato da tabela, e a API não usa o conteúdo para treinar. Precisa de uma classe nova em ia.py (biblioteca "
     "oficial da Anthropic). Áudio e vídeo seguem no Gemini: o Roteador aceita uma IA por tarefa."),
    ("Depois: decidir pelos números",
     "O banco de provas diz qual IA erra menos nas listas. O custo por material entra na planilha da fase 1."),
]

ORDEM = {
    "Esta semana": ("grátis, quase tudo com o Gabriel", [
        "G1 Dizer à IA que é exercício",
        "G2 Item curto fica fora da IA",
        "G3 Consertar o “[M1]” inventado",
        "G4 Conferências novas",
        "S1 Limite de tentativas na Administração",
        "T2 Link dos parceiros no iframe",
        "Trocar a chave do Gemini de 05/11",
    ]),
    "Antes do piloto": ("o que um professor de fora vai sentir", [
        "G5 a G7 Contexto, formato fixo e Flash na segunda tentativa",
        "G8 Banco de provas da IA",
        "Faturamento do Gemini com limite",
        "T1 Servidor com disco fixo",
        "S5 Página de privacidade e termos",
        "I5 e I6 Mensagens e becos sem saída",
    ]),
    "Depois do piloto": ("com o que os professores pedirem", [
        "Testar o Claude Haiku 5.5 no banco de provas",
        "Enunciado e alternativas no mesmo pedido",
        "Medir transcrição, PDF escaneado e desafios",
        "Painel de valor para a escola",
        "O resto da varredura de 05/11",
    ]),
}

METODO = [
    "Esta cópia foi atualizada com o main (a última mudança é de 06/11). A varredura conferiu os 24 itens de 05/11 no "
    "código atual.",
    "Teste da IA com o Gemini de verdade, com a chave do Ricardo, no plano grátis: 4 materiais do time (Ciências 5º ano, "
    "História 7º ano, Física 1º ano do ensino médio e Geografia 6º ano), 96 trechos, cerca de 90 pedidos ao todo.",
    "Cada par (original e versão da IA) foi lido e classificado à mão pelo Claude: bom, responde, trocado, perdeu a "
    "marca, mudou o sentido. Um avaliador só: vale confirmar com uma professora.",
    "A versão melhorada (A e B) rodou numa cópia fora da plataforma. Nada na PRISMA foi mudado.",
    "*Facilidade de leitura: índice de Flesch adaptado ao português (Martins e outros, 1996). Mede o tamanho das frases e "
    "das palavras, não o sentido. Quanto mais alto, mais fácil.",
    "Não foram medidos: transcrição de áudio e vídeo, PDF escaneado e desafios. A descrição de imagens foi olhada em 4 "
    "figuras: as 4 estavam certas e nenhuma entregou a resposta.",
    "**Preços por milhão de tokens, em dólares, das páginas oficiais em 05/12/2026. O Gemini 3.6 Flash está com preço "
    "promocional até 31/12 (0,75 e 3,75); a tabela usa o de 2027. Custo por material estimado em 5 mil tokens de "
    "entrada e 3 mil de saída (o teste mediu cerca de 1,2 mil e 0,7 mil só na Leitura Fácil; o resto cobre conceitos, "
    "imagens e novas tentativas).",
]


# ------------------------------------------------------------------ desenho

def tabela(cabecalho, linhas, classe=""):
    th = "".join(f"<th>{e(c)}</th>" for c in cabecalho)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return f'<table class="tabela {classe}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def pagina() -> str:
    capa = f"""
<section class="capa">
  <div class="capa-topo"><p class="rotulo">um mês depois · 5 de dezembro de 2026</p>
    <div class="marca"><img src="{IMG}/prisma-logo.svg" alt=""><span>PRISMA</span></div></div>
  <h1>A PRISMA um mês depois: a casa e a IA</h1>
  <p class="capa-sub">Tudo o que o time construiu, o que mudou desde a varredura de 05/11 e um teste da IA com
  respostas de verdade. Com melhorias grátis e uma opção barata para testar.</p>
  <div class="placar">
    <div class="caixa amarela"><span class="r">trechos bons</span><b>51→97%</b><span class="r">hoje → versão grátis</span></div>
    <div class="caixa"><span class="r">pedidos à IA</span><b>63→9</b><span class="r">nos mesmos 4 materiais</span></div>
    <div class="caixa"><span class="r">varredura de 05/11</span><b>21</b><span class="r">de 24 itens abertos</span></div>
  </div>
  <ol class="indice">
    <li><span>1</span>A PRISMA em uma página</li>
    <li><span>2</span>Tudo o que fizemos até aqui</li>
    <li><span>3</span>Desde a varredura de 05/11</li>
    <li><span>4</span>A IA hoje, com respostas de verdade</li>
    <li><span>5</span>Melhorar a IA de graça</li>
    <li><span>6</span>Uma opção barata para testar</li>
    <li><span>7</span>O que fazer, em ordem</li>
  </ol>
  <div class="mascotes">
    <figure><img src="{IMG}/professor.png" alt=""><figcaption>professor</figcaption></figure>
    <figure><img src="{IMG}/aluno.png" alt=""><figcaption>aluno</figcaption></figure>
    <figure><img src="{IMG}/familia.png" alt=""><figcaption>família</figcaption></figure>
  </div>
  <div class="capa-pe"><img src="{IMG}/carcara.png" alt="">
    <div><b>Time Carcará 3301</b><br>Relatório feito com o Claude a pedido do Ricardo Coelho (RC), sobre o main de 06/11/2026.
    <p class="mono">Documento interno do time. Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis.</p></div></div>
</section>"""

    resumo = """
<div class="tres">
  <div class="bloco verde"><p class="mono">está bom</p><h3>Leitor, versões e imagens</h3>
    <p>O leitor de PDF e o desenho das versões cresceram muito. A descrição de imagens acertou as 4 figuras testadas.</p></div>
  <div class="bloco rosa"><p class="mono">preocupa</p><h3>Leitura Fácil em listas</h3>
    <p>Em listas de exercícios, a IA responde questões, troca trechos e tira a letra das alternativas.</p></div>
  <div class="bloco azul"><p class="mono">muda agora</p><h3>Pedido e conferência</h3>
    <p>Mudanças grátis no código, já testadas: de 51% para 97% de trechos bons, com 7 vezes menos pedidos.</p></div>
</div>
<div class="licao"><p class="mono">a lição principal</p>
<p>A IA não precisa ser trocada para melhorar. O maior ganho veio de <b>dizer a ela o que é uma lista de
exercícios</b> e de conferir melhor o que ela devolve. Trocar de modelo ajuda, mas vem depois.</p></div>
<div class="nao-agora"><p class="mono">e a casa</p><ul>
<li><b>Desde 06/11 nada mudou.</b> Dos 24 itens da varredura, 21 seguem abertos. Os dois mais graves continuam:
dados da nuvem que podem se perder (T1) e a senha da Administração sem limite de tentativas (S1).</li>
<li><b>Testes:</b> """ + f"{TESTES['passam']} de {TESTES['total']}" + """ passam neste computador. As 2 que falham são as de Windows de 05/11 (arquivo que fica aberto na cópia de
segurança e no PDF corrompido). As falhas de ligadura foram resolvidas em 06/11.</li>
</ul></div>"""

    linha = '<div class="tempo">' + "".join(
        f'<div class="marco"><span class="quando">{e(q)}</span><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>'
        for q, t, d in LINHA_DO_TEMPO) + "</div>"
    numeros = '<div class="grade-num">' + "".join(
        f'<div class="num-caixa"><b>{e(n)}</b><span>{e(t)}</span></div>' for n, t in NUMEROS) + "</div>"
    quem = """<div class="tres quem">
<div class="bloco"><p class="mono">backend</p><h3>Gabriel Szpigel</h3><p>Servidor, IA, leitor de PDF, segurança.</p></div>
<div class="bloco"><p class="mono">design e divulgação</p><h3>Ricardo Coelho</h3><p>Identidade, cena animada, varreduras, fachadas.</p></div>
<div class="bloco"><p class="mono">negócios</p><h3>Marianna e Raphael</h3><p>Plano de negócio, custos, piloto.</p></div></div>"""

    varredura = (tabela(["", "Item", "Situação"], [[f"<b>{e(i)}</b>", e(t), e(s)] for i, t, s in DECIDIDOS])
                 + '<h3 class="h3pixel">Ainda abertos (21)</h3><div class="abertos">' + "".join(
                     f'<span class="aberto {n}"><b>{e(i)}</b> {e(t)}</span>' for i, t, n in ABERTOS) + "</div>"
                 + '<p class="nota">Vermelho: impacto alto. Amarelo: médio. Bege: baixo. Detalhes e como resolver em '
                   'varredura-plataforma-2026-11-05.pdf.</p>')

    como = '<ol class="passos">' + "".join(f"<li>{e(p)}</li>" for p in COMO_FUNCIONA) + "</ol>"
    resultado = tabela(["Como ficaram os 96 trechos (Gemini 3.1 Flash-Lite, hoje)", "Trechos"], [
        ["<b>Bons e fiéis</b>", "49 (51%)"],
        ["<b>Erro grave</b> (um trecho pode ter mais de um tipo)", "31 (32%)"],
        ["&nbsp;&nbsp;• responde a questão ou dá a resposta", "11"],
        ["&nbsp;&nbsp;• tira a letra da alternativa ou o “( )”", "12"],
        ["&nbsp;&nbsp;• texto de outro trecho", "8"],
        ["&nbsp;&nbsp;• muda o sentido ou corta parte do pedido", "5"],
        ["<b>Plano B</b> (original só dividido em frases)", "16 (17%)"],
    ])
    exemplos = "".join(
        f'<div class="exemplo {"bom" if "bem" in t else ""}"><p class="mono">{e(t)} · {e(m)}</p>'
        f'<p><span class="eti">original</span> {e(o)}</p><p><span class="eti ia">IA</span> {e(n)}</p></div>'
        for t, m, o, n in EXEMPLOS)
    causas = '<div class="grade-manter">' + "".join(
        f'<div class="ok-cartao"><span class="nao">!</span><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>'
        for t, d in CAUSAS) + "</div>"
    ia_hoje = (f'<h3 class="h3pixel">Como a IA trabalha hoje</h3>{como}'
               f'<h3 class="h3pixel">O teste</h3><p class="corpo">4 materiais do time, 96 trechos, 63 pedidos ao Gemini, '
               f'nenhum falhou. Cada trecho foi lido e comparado com o original.</p>'
               f'{resultado}<h3 class="h3pixel">Exemplos de verdade</h3>{exemplos}'
               f'<h3 class="h3pixel">Por que isso acontece</h3>{causas}')

    comp = tabela(["Nos mesmos 96 trechos", "Hoje", "A: grátis, mesmo modelo", "B: grátis, Gemini 3.5 Flash"],
                  [[f"<b>{e(a)}</b>", e(b), e(c), e(d)] for a, b, c, d in COMPARACAO], "comp")
    gratis = (comp + '<p class="nota">A e B usam o pedido e as conferências novas (G1 a G6). No B, o plano grátis do '
              '3.5 Flash recusou 6 pedidos por limite de uso; o único plano B veio daí. Nos dois, 68 itens curtos ficaram '
              'iguais ao original de propósito (G2).</p>')

    precos = tabela(["Modelo", "Entrada (US$)", "Saída (US$)", "Por material", "Com US$ 5", "Observação"],
                    [[f"<b>{e(m)}</b>", e(a), e(b), "US$ " + e(c), e(d) + " materiais", e(o)] for m, a, b, c, d, o in PRECOS],
                    "precos")
    por_que = """<div class="tres">
<div class="bloco"><p class="mono">por que pagar</p><h3>Não treinar com o conteúdo</h3><p>O plano grátis do Gemini pode usar o que enviamos para treinar. No pago, não.</p></div>
<div class="bloco"><p class="mono">por que pagar</p><h3>Limite de uso</h3><p>No teste, o 3.5 Flash grátis recusou 6 de 16 pedidos. Um professor do piloto veria isso.</p></div>
<div class="bloco"><p class="mono">quanto custa</p><h3>Centavos por material</h3><p>Sem custo fixo: paga-se só o que usar. US$ 5 cobrem centenas de materiais.</p></div></div>"""
    passos = "".join(f'<div class="passo-pago"><span class="quadro"></span><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>'
                     for t, d in PASSOS_PAGOS)
    pago = por_que + precos + '<p class="nota">Preços por milhão de tokens, em dólares (veja ** no método).</p>' + passos

    colunas = "".join(
        f'<div class="coluna"><h3 class="h3pixel">{e(nome)}</h3><p class="mono">{e(sub)}</p><ul>'
        + "".join(f"<li><span class='quadro'></span>{e(i)}</li>" for i in itens) + "</ul></div>"
        for nome, (sub, itens) in ORDEM.items())
    plano = f"""<div class="plano">{colunas}</div>
<div class="regra"><h3>Continua valendo a regra das 8 fases</h3><ol>
<li>Nenhum gasto antes de saber quanto custa: o faturamento com limite de US$ 5 a 10 entra na planilha da fase 1.</li>
<li>Nenhuma propaganda antes de a PRISMA ficar 24 horas no ar.</li>
<li>Nenhuma rede social antes do piloto.</li></ol></div>
<h3 class="h3pixel">Como este relatório foi feito</h3>
<ul class="metodo">{''.join(f'<li>{e(m)}</li>' for m in METODO)}</ul>
<div class="fim"><div class="arco"></div><div class="marca grande"><img src="{IMG}/prisma-logo.svg" alt=""><span>PRISMA</span></div>
<p class="lema">Uma aula entra e várias versões saem, para todos.</p>
<p class="mono">Time Carcará 3301 · relatório gerado por docs/pos-evento/gerar_um_mes_depois.py</p></div>"""

    corpo = (capa
             + secao("1", "resumo", "A PRISMA em uma página",
                     "A plataforma cresceu muito em cinco dias de trabalho. A IA é o ponto que mais pede atenção agora.", resumo, True)
             + secao("2", "o caminho até aqui", "Tudo o que fizemos até aqui",
                     "Do hackathon de outubro ao último envio, em 06/11.", linha + numeros + quem, True)
             + secao("3", "varredura", "Desde a varredura de 05/11",
                     "Entraram o leitor de provas, a cena animada e mensagens melhores. Quase toda a lista de 05/11 continua aberta.",
                     varredura)
             + secao("4", "a IA hoje", "A IA hoje, com respostas de verdade",
                     "No texto corrido ela vai bem. Nas listas de exercícios, metade dos trechos sai com erro ou sem simplificar.",
                     ia_hoje, True)
             + secao("5", "melhorar de graça", "Melhorar a IA de graça",
                     "Oito mudanças no código, sem pagar nada. As quatro primeiras já foram testadas com respostas de verdade.",
                     "".join(cartao(i) for i in MELHORIAS), True, primeiro=gratis)
             + secao("6", "opção barata", "Uma opção barata para testar",
                     "Para o piloto com professores reais, vale pagar centavos por material.", pago)
             + secao("7", "próximos passos", "O que fazer, em ordem",
                     "Primeiro o que é grátis e já foi testado. Depois o que o professor de fora vai sentir.", plano, True))
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>A PRISMA um mês depois</title><style>{V.CSS}{CSS_EXTRA}</style></head><body>{corpo}</body></html>"""


CSS_EXTRA = """
.tempo { border-left: 3px solid var(--tinta); margin: 4px 0 14px 8px; padding-left: 0; }
.marco { display: flex; gap: 12px; margin: 0 0 10px -9px; break-inside: avoid; }
.marco .quando { background: var(--sol); border: 2px solid var(--tinta); font-family: "Departure Mono"; font-size: 8.5pt;
  padding: 2px 6px; height: fit-content; white-space: nowrap; min-width: 76px; text-align: center; }
.marco h3 { margin: 0 0 2px; font-size: 11.5pt; } .marco p { margin: 0; font-size: 9.8pt; }
.grade-num { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 6px 0 14px; }
.num-caixa { background: #fff; border: 2px solid var(--tinta); box-shadow: 4px 4px 0 var(--tinta); padding: 8px 12px; }
.num-caixa b { display: block; font-size: 20pt; line-height: 1.1; }
.num-caixa span { font-size: 9pt; color: var(--tinta3); }
.quem .bloco { background: #fff; }
.abertos { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0; }
.aberto { border: 1.5px solid var(--tinta); padding: 3px 8px; font-size: 9pt; background: var(--papel2); }
.aberto.alto { background: var(--rosa); border-color: var(--laranja); }
.aberto.medio { background: var(--sol); }
.passos { margin: 0 0 8px; padding-left: 22px; font-size: 10pt; } .passos li { margin: 2px 0; }
.corpo { margin: 0 0 8px; }
.exemplo { background: #fff; border: 2px solid var(--tinta); padding: 8px 12px; margin: 0 0 8px; break-inside: avoid; }
.exemplo .mono { margin: 0 0 4px; font-size: 8.5pt; color: var(--laranja); }
.exemplo.bom .mono { color: var(--verdeesc); }
.exemplo p { margin: 2px 0; font-size: 9.8pt; }
.eti { font-family: "Departure Mono"; font-size: 8pt; border: 1px solid var(--tinta); padding: 0 5px; margin-right: 4px; background: var(--papel2); }
.eti.ia { background: var(--azul); }
.comp td:nth-child(3), .comp td:nth-child(4) { background: #EEF8EE; }
.precos td { font-size: 9.2pt; }
.passo-pago { display: flex; gap: 10px; background: #fff; border: 2px solid var(--tinta); padding: 6px 12px; margin: 6px 0; break-inside: avoid; }
.passo-pago h3 { margin: 0 0 2px; font-size: 11pt; } .passo-pago p { margin: 0; font-size: 9.8pt; }
.passo-pago .quadro { margin-top: 4px; }
"""

RODAPE = """<div style="width:100%;font-family:monospace;font-size:8px;color:#5B6078;padding:0 15mm;display:flex;justify-content:space-between">
<span>PRISMA · um mês depois · 05/12/2026</span><span>página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>"""


def main() -> None:
    SAIDA_HTML.write_text(pagina(), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        nav = p.chromium.launch(channel=V.CANAL) if V.CANAL else p.chromium.launch()
        pg = nav.new_page()
        pg.goto(SAIDA_HTML.as_uri())
        pg.wait_for_timeout(800)
        pg.pdf(path=str(SAIDA_PDF), format="A4", print_background=True, display_header_footer=True,
               header_template="<span></span>", footer_template=RODAPE,
               margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
        nav.close()
    print(f"ok: {SAIDA_PDF.name}")
    V.copiar_para_relatorios(SAIDA_PDF)


if __name__ == "__main__":
    main()
