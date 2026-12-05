"""Gera o relatório da varredura da plataforma (05/11/2026).

Uso:   python docs/pos-evento/gerar_varredura.py
Saída: docs/pos-evento/varredura-plataforma-2026-11-05.pdf (e o .html ao lado, para conferir no navegador)
Precisa do playwright (pip install playwright). No Windows usa o Microsoft Edge já instalado.
O texto do relatório está todo aqui: para mudar o PDF, mude este arquivo e gere de novo.
"""
from __future__ import annotations

import html
import os
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SAIDA_HTML = AQUI / "varredura-plataforma-2026-11-05.html"
SAIDA_PDF = AQUI / "varredura-plataforma-2026-11-05.pdf"
CANAL = "msedge" if os.name == "nt" else None
FONTES = "../../web/assets/fontes"
IMG = "../../web/assets/img"


def e(t: str) -> str:
    return html.escape(t, quote=True)


# ------------------------------------------------------------------ conteúdo

IMPACTO = {"alto": ("▲ impacto alto", "alto"), "medio": ("● impacto médio", "medio"), "baixo": ("○ impacto baixo", "baixo")}
ESFORCO = {"facil": ("■□□", "fácil"), "media": ("■■□", "média"), "dificil": ("■■■", "difícil")}

# (id, título, área, impacto, esforço, quem, o que acontece, como resolver, etiqueta extra)
TECNICO = [
    ("T1", "Os dados na nuvem podem se perder", "Técnico", "alto", "media", "Gabriel",
     "Na Vercel, a pasta inteira de dados (banco, materiais e respostas da IA) vira um arquivo só, guardado no "
     "Postgres. Cada mudança regrava esse arquivo inteiro. Se duas pessoas mudam algo ao mesmo tempo, vale só a "
     "última gravação. A outra some sem aviso. O arquivo também cresce a cada material, e o site fica mais lento. "
     "O próprio código diz que isso foi “feito para a demonstração” (estado_nuvem.py).",
     "Para o piloto, rodar o PRISMA numa máquina só, com disco fixo. O Dockerfile já existe e serve para Railway, "
     "Render ou Fly. Custa por volta de 5 dólares por mês e entra na planilha da fase 1. Enquanto isso, gravar só "
     "se a versão guardada for a mesma que a cópia leu e tirar a cache da IA desse arquivo.", "verificado no código"),
    ("T2", "O link dos parceiros não abre dentro de outra plataforma", "Técnico", "medio", "facil", "Gabriel",
     "A promessa é que o link de leitura (/api/v1/abrir/…) possa ir num iframe, dentro do site do parceiro. "
     "Um dos dois “porteiros” do servidor libera o iframe, mas o segundo bloqueia de novo (X-Frame-Options: "
     "SAMEORIGIN). Testado: o cabeçalho que proíbe o iframe sai nesse link.",
     "Juntar os dois porteiros (as duas funções “middleware” de api.py) num só, que pule esse cabeçalho no "
     "link de leitura. Criar um teste que confira o cabeçalho, para não voltar.", "verificado"),
    ("T3", "Áudio e vídeo quebram conforme a versão de um pacote", "Técnico", "medio", "facil", "Gabriel",
     "Há três listas de pacotes (requirements.txt na raiz, backend/requirements.txt e requirements-nuvem.txt). "
     "O publicar.bat e o README usam a da nuvem, que não trava a versão do pacote av. Neste computador o "
     "faster-whisper já estava instalado com o av 19, e todo áudio e vídeo falhou (“metadata_errors”).",
     "Uma lista só, com versões travadas (por exemplo pymupdf==2.1.*, av<19). Se a transcrição no próprio "
     "computador falhar, passar para o Gemini em vez de derrubar o material.", "verificado"),
    ("T4", "Quatro testes falham no Windows e com outro PyMuPDF", "Técnico", "medio", "facil", "Gabriel",
     "No Windows, duas coisas deixam arquivo aberto. A cópia de segurança não fecha a conexão com o banco: a cópia "
     "é gravada, mas o PRISMA registra erro e pode não apagar as cópias antigas. Um PDF corrompido deixa lixo na "
     "pasta de envios. As outras duas falhas são de ligadura (“Filosofai” no lugar de “Filosofia”), "
     "porque aqui o PyMuPDF é o 2.0 e a lista aceita qualquer versão acima de 1.24.",
     "Fechar as conexões de verdade (contextlib.closing em copia.py) e fechar o PDF quando a leitura falha. "
     "Travar a versão do PyMuPDF. Rodar os testes também no Windows antes de cada entrega, porque o publicar.bat "
     "roda em Windows.", "verificado"),
    ("T5", "A demonstração fica vazia sem IA e diz “IA ocupada”", "Técnico", "medio", "facil", "Gabriel",
     "Sem chave do Gemini, a demonstração promete “já com materiais publicados”, mas o painel fica vazio. "
     "O registro diz “IA ocupada, tento de novo depois”, o que não é verdade: não há IA escolhida. "
     "Quem liga o PRISMA pela primeira vez vê uma plataforma vazia.",
     "Sem IA escolhida, publicar logo os PDFs pelo caminho sem IA (a função semear_rapido já existe) e dizer "
     "“nenhuma IA escolhida” no registro.", "verificado"),
    ("T6", "Os testes escrevem no diário de erros de verdade", "Técnico", "baixo", "facil", "Gabriel",
     "A lista “Últimos problemas” da Administração mostrou erros dos testes, como o arquivo de teste "
     "quebrado.pdf. Na hora de procurar o erro de um professor, isso confunde.",
     "Nos testes, apontar o diário para uma pasta temporária, como já é feito com o banco.", "verificado"),
]

SEGURANCA = [
    ("S1", "A senha da Administração aceita tentativas sem fim", "Segurança", "alto", "facil", "Gabriel",
     "Pelo link público, a Administração abre com a senha PRISMA_ADMIN_SENHA. Não há limite de tentativas. "
     "Quem acerta baixa a planilha do piloto e as cópias com todas as contas, e pode restaurar ou zerar tudo. "
     "O login de professor já tem limite: a Administração ficou de fora.",
     "Usar o mesmo limite do login (8 erros em 15 minutos, por endereço) na função _admin de api.py. São umas "
     "10 linhas e um teste. Junto disso, a senha longa que já está em docs/seguranca.md.", "verificado no código"),
    ("S2", "Na Vercel, todo mundo pode parecer o mesmo endereço", "Segurança", "medio", "facil", "Gabriel",
     "Os limites de tentativa e o raio-x (15 por dia) contam por endereço de internet. O código só lê o endereço "
     "real que vem da Cloudflare. Se na Vercel todos chegarem com o mesmo endereço, 8 senhas erradas de qualquer "
     "pessoa trancam o login de todos, e o raio-x vira 15 por dia para o mundo inteiro.",
     "Conferir no link da Vercel: errar a senha 8 vezes num celular e tentar entrar de outro aparelho. Se trancar, "
     "ler o cabeçalho x-forwarded-for da Vercel em _ip().", "a confirmar"),
    ("S3", "Uma turma inteira pode ficar trancada por 15 minutos", "Segurança", "medio", "facil", "Gabriel",
     "O login do aluno tem um limite por turma: 8 erros de figurinha em 15 minutos, de qualquer lugar. Numa sala "
     "com 30 crianças, alguns erros bastam para ninguém mais entrar. Quem tiver o código da turma também consegue "
     "trancar de propósito.",
     "Subir o limite da turma (por exemplo 40) e manter 8 por aparelho. Mostrar quantos minutos faltam. Dar ao "
     "professor um botão “destravar a turma”.", "verificado no código"),
    ("S4", "A Administração confia em “não ter cabeçalho”", "Segurança", "baixo", "facil", "Gabriel",
     "A Administração abre sem senha quando o pedido vem do próprio computador. Ela decide isso porque não "
     "chegam os cabeçalhos da Cloudflare. Se um dia o PRISMA for publicado atrás de outro intermediário no "
     "mesmo computador (nginx, Caddy), a Administração abre para todos.",
     "Uma variável que desliga o “modo do próprio computador” em qualquer publicação na nuvem, ligada no "
     "Dockerfile e na Vercel.", "risco futuro"),
    ("S5", "Antes de entrar dado real: chave, privacidade e termos", "Segurança", "medio", "facil", "Gabriel e negócios",
     "A chave do Gemini foi colada no chat em 05/11. Ela não está no GitHub, mas precisa ser trocada. O site não "
     "tem página de privacidade nem termos de uso. Os professores do piloto vão enviar material próprio, e o plano "
     "grátis do Gemini pode treinar com ele.",
     "Trocar a chave hoje. Escrever uma página curta de privacidade e termos, em linguagem simples, antes do "
     "piloto. No envio, lembrar: “não envie dado de aluno nem página de livro com direitos”.", "já planejado em parte"),
]

INCONSISTENCIA = [
    ("I1", "A demonstração mostra só a condição", "Inconsistência", "baixo", "facil", "RC",
     "A demonstração da página inicial escolhe o aluno fictício por TEA, Protanopia ou Baixa visão. O nome "
     "conhecido ajuda quem já sabe da própria condição a se achar, e isso fica (decisão do RC, 05/11). O cuidado: "
     "dentro do produto, o professor marca a necessidade (“Cor sempre com símbolo”), nunca a condição. "
     "Uma escola pode achar que o PRISMA guarda diagnóstico, que é dado de saúde na LGPD.",
     "Manter o nome conhecido e mostrar ao lado a necessidade que o professor marca. Por exemplo: "
     "“Protanopia: cor sempre com símbolo”. Uma frase embaixo: “Na plataforma, o professor marca o "
     "que ajuda, não a condição.”", "revisto com o RC"),
    ("I2", "Os apelidos da demonstração carregam o rótulo", "Inconsistência", "medio", "facil", "Gabriel",
     "A aluna vê “Oi, Bia (cores)! Bora estudar?”. A família vê “Família de Bia (cores)”. A escola "
     "lê “Caio (texto direto), Duda (letra grande)”. O princípio é “o aluno escolhe a versão, sem "
     "rótulo”, e a demonstração ensina o contrário a quem testa.",
     "Apelidos só “Bia, Caio, Duda”. A dica “(cores)” pode ficar só no botão da tela Entrar, que é "
     "para quem testa.", "verificado"),
    ("I3", "As versões mudam de nome de uma tela para outra", "Inconsistência", "medio", "facil", "Gabriel e RC",
     "Na página inicial e para o aluno: “Letras grandes”, “Texto mais direto”, “Ouvir”. No painel "
     "do professor: “Ampliada e alto contraste”, “Leitura Fácil II”, “Áudio”. No código há "
     "pelo menos quatro tabelas de nomes (pipeline.py, relatorio.py, transformacoes.py, professor.js).",
     "Uma tabela só, usada por todos. Escolher um nome por versão, com o time de design, e usar o mesmo no "
     "site, no guia do professor, no plano de negócio e no pitch.", "verificado"),
    ("I4", "O guia da família está prometido, mas não existe", "Inconsistência", "medio", "media", "RC e Gabriel",
     "A página inicial promete “um guia prático para o professor e para a família”, com “o que fazer em "
     "casa” e “quando procurar um profissional”. O painel da família só lista os materiais. O item "
     "“quando procurar um profissional” também chega perto do diagnóstico.",
     "Decidir em time. Caminho curto: tirar a promessa da página inicial até existir. Caminho seguinte: um "
     "parágrafo fixo por necessidade (sem IA), escrito pelo time e revisado por uma professora.", "verificado"),
    ("I5", "Mensagens mandam o professor para a Administração", "Inconsistência", "medio", "facil", "Gabriel",
     "Quando falta IA, o painel diz: “No computador do PRISMA, abra a página Administração, escolha a IA”. "
     "O professor do piloto usa o link da nuvem e não tem esse computador nem essa senha.",
     "Mensagem para o professor: “Esta versão ainda não ficou pronta. O time PRISMA já foi avisado.” O "
     "detalhe técnico fica no diagnóstico do time, como já acontece com os erros.", "verificado"),
    ("I6", "Três becos sem saída", "Inconsistência", "medio", "facil", "Gabriel e negócios",
     "“Esqueci a senha” diz “peça à coordenação”, mas a escola não consegue trocar senha, e o "
     "professor do piloto nem tem escola. A escola não consegue ver nem trocar o código dos professores: se "
     "perder, ninguém novo entra. A página de parceiros convida “Quer testar?”, mas não tem contato.",
     "Na Administração, “gerar senha provisória” para um professor. No painel da escola, “gerar novo "
     "código”. Criar o e-mail do projeto e pôr na página de parceiros.", "verificado"),
    ("I7", "“Em breve” em todos os painéis", "Inconsistência", "baixo", "facil", "RC",
     "Agenda, Recados, Minhas conquistas e Convidar professores aparecem como caixas “em breve”. Para "
     "um professor do piloto, parecem partes quebradas.",
     "Esconder essas caixas no piloto. Se o time quiser mostrar o futuro, uma linha só: “O que vem por aí”.", "verificado"),
    ("I8", "Textos que fogem do próprio Manual", "Inconsistência", "baixo", "facil", "Gabriel",
     "O raio-x e o painel escrevem “imagem(ns)”, “ponto(s)”, “botão(ões)”. A versão digital "
     "mantém a linha da ficha impressa “Nome: ____ Data: __/__”, onde não dá para escrever.",
     "Uma função de plural (“1 imagem”, “2 imagens”). O leitor reconhece a linha de Nome e Data e "
     "tira da versão digital.", "verificado"),
]

ACESSIBILIDADE = [
    ("A1", "A fonte pixel nos botões fica", "Acessibilidade", "baixo", "facil", "RC",
     "Os botões usam a fonte pixel (Pixelify Sans), com 18 px e boa altura. O RC decidiu manter (05/11): ela "
     "faz parte da identidade e não atrapalha o entendimento. A troca só onde faz sentido já existe: o botão "
     "“Fonte para dislexia” passa tudo para OpenDyslexic, inclusive os botões.",
     "Nada a fazer agora. Se o piloto mostrar dificuldade, o mesmo truque pode valer para o alto contraste, que "
     "hoje não troca a fonte.", "decisão do time"),
    ("A2", "O painel do professor é uma página só, muito longa", "Facilidade", "medio", "facil", "RC e Gabriel",
     "Turmas com as senhas de figurinha de cada aluno, envio, materiais e avaliações ficam um embaixo do outro. "
     "Com duas turmas de 30 alunos, o professor rola muito para achar o botão de enviar.",
     "Um índice no topo (Turmas, Enviar material, Meus materiais, Avaliações) e as turmas fechadas por padrão.", "verificado"),
    ("A3", "Controles repetidos no “Do meu jeito”", "Facilidade", "baixo", "facil", "RC",
     "A versão mostra dois quadros. “Letra grande” aparece junto com A− e A+, e “Alto contraste” "
     "aparece junto com “Cores da página”. A criança não sabe qual usar.",
     "Um quadro só. Na versão “Do meu jeito”, os controles de cor e letra entram no próprio quadro.", "verificado"),
    ("A4", "A avaliação aparece antes de o aluno abrir a aula", "Facilidade", "baixo", "facil", "Gabriel",
     "Cada cartão já mostra as estrelas e a caixa de sugestão, antes de o aluno abrir o material. Isso enche a "
     "tela e pode gerar nota sem leitura.",
     "Mostrar a avaliação só depois que o aluno abriu uma versão. A tabela de aberturas já sabe disso.", "verificado"),
    ("A5", "Falta teste com pessoas e com leitor de tela", "Acessibilidade", "medio", "media", "todos",
     "As medições automáticas estão ótimas (veja a tabela). Mas nenhuma delas substitui um leitor de tela de "
     "verdade nem uma pessoa com deficiência usando. A auditoria em 320 px feita em 02/11 não ficou guardada no "
     "repositório, então não dá para repetir.",
     "Antes do piloto: uma sessão com o NVDA (grátis) no painel do aluno e numa versão. Guardar o script de "
     "auditoria desta varredura no repositório e rodar antes de cada entrega.", "método"),
]

MANTER = [
    ("Acessibilidade medida", "Letra mínima de 19 px em 28 telas, nada estoura a tela em 320 px, nenhum botão sem nome, "
     "nenhuma imagem sem descrição. O PRISMA passa no próprio raio-x (nota de 90 a 100)."),
    ("Segurança bem pensada", "Senhas com scrypt, sessão em cookie protegido, proteção contra pedido de outro site, "
     "limite de tentativas no login. Nenhuma chave nem senha no histórico do GitHub."),
    ("Cada turma vê só o que é dela", "Rascunho não vaza, material de outra turma não abre, a escola só vê. "
     "Testado sem login e com outro perfil."),
    ("Raio-x seguro e útil", "Recusa endereço interno e confere cada redirecionamento. O relatório diz o que "
     "corrigir, com o critério do Manual e da WCAG."),
    ("Erros com código curto", "O professor vê uma frase calma e um código. O time acha o detalhe na Administração. "
     "Isso já é suporte de empresa."),
    ("Tudo documentado", "CLAUDE.md, docs/seguranca.md, LEIA-ME por pasta e 185 testes. Um colega novo se acha "
     "rápido."),
]

NAO_AGORA = [
    ("Pagamento “em breve”", "só faz sentido depois de uma escola dizer sim no piloto."),
    ("Banco em arquivos", "cada pedido lê todos os materiais. Vai bem até algumas centenas. É assunto da fase 6."),
    ("IA gratuita", "serve enquanto não houver dado de aluno. A IA paga entra com o orçamento da fase 1."),
    ("Política de conteúdo (CSP)", "o site já evita o risco no código (textContent). Fica para a revisão de segurança."),
    ("Aplicativo de celular", "o site já funciona em 320 px. Aplicativo não muda nada para o piloto."),
    ("Rede de professores", "continua por último, como no plano das 8 fases."),
]

PLANO = {
    "Esta semana": ("fácil, quase tudo com o Gabriel e o RC", [
        "S1 Limite de tentativas na Administração",
        "S5 Trocar a chave do Gemini",
        "T2 Link dos parceiros dentro do iframe",
        "T3 e T4 Uma lista de pacotes travada; fechar banco e PDF",
        "I2 Apelidos da demonstração sem rótulo",
        "I3 Uma tabela de nomes das versões",
        "I1 Condição e necessidade lado a lado na demonstração",
    ]),
    "Antes do piloto": ("o que um professor de fora vai sentir", [
        "T1 Servidor com disco fixo (com o orçamento da fase 1)",
        "S2 Conferir o endereço na Vercel",
        "S3 Limite da turma e botão de destravar",
        "I5 e I6 Mensagens para o professor; senha provisória; e-mail",
        "I7 Esconder o “em breve”",
        "S5 Página de privacidade e termos",
        "A5 Uma sessão com leitor de tela",
    ]),
    "Depois do piloto": ("com o que os professores pedirem", [
        "I4 Guia da família (se o piloto pedir)",
        "Painel de valor para a escola",
        "A2 Painel do professor com índice",
        "“Esqueci a senha” por e-mail",
        "Revisão de segurança por alguém de fora",
        "Materiais numa tabela do banco (fase 6)",
    ]),
}

EMPRESA = [
    ("Quem paga precisa ver o valor", "A escola paga, mas o painel dela não mostra nenhum número de uso. Os dados já "
     "existem: versões abertas, materiais por professor, estrelas. Três números no topo do painel da escola "
     "(“42 versões abertas este mês”) viram argumento de renovação."),
    ("Um e-mail e um endereço próprios", "Um e-mail do projeto resolve três coisas de uma vez: contato dos parceiros, "
     "suporte do piloto e, depois, “esqueci a senha”. Um domínio próprio passa confiança para a escola."),
    ("Saber quando o site cai", "Um aviso grátis (UptimeRobot ou parecido) manda e-mail quando o link para. Já está em "
     "docs/seguranca.md. É a fase 3: 24 horas no ar antes de qualquer propaganda."),
    ("Uma conferência antes de cada entrega", "Rodar os testes no Windows e no Linux, rodar a auditoria e abrir uma "
     "versão gerada. O CLAUDE.md já pede isso. Falta virar hábito do time inteiro."),
]

METODO = [
    "O PRISMA foi ligado neste computador (Windows) a partir do main de 05/11, com a demonstração pública ligada, "
    "como no link da nuvem.",
    "A navegação passou por todas as áreas: página inicial, Entrar, raio-x, parceiros, guia, Administração e os "
    "painéis de professor, aluna, família e escola. Também foram abertas as versões Padrão, Letras grandes, "
    "Do meu jeito e Ouvir.",
    "A acessibilidade foi medida por um script próprio em 14 páginas, nas larguras de 1280 e 320 px: tamanho de "
    "letra, contraste, nomes de botões e campos, títulos, alvos de toque e estouro de tela. A ferramenta axe "
    "não pôde ser carregada da internet, então essas checagens são mais simples que as dela.",
    "O código foi lido com foco em login, sessões, permissões, envio de arquivos, raio-x, Administração e "
    "publicação. Os 185 testes automáticos rodaram duas vezes.",
    "Limites: sem chave do Gemini, a Leitura Fácil, a descrição de imagens e a transcrição não foram testadas. "
    "O link da Vercel também não foi testado. Os itens marcados “a confirmar” dependem dele.",
]


# ------------------------------------------------------------------ desenho

def cartao(item) -> str:
    id_, titulo, area, impacto, esforco, quem, problema, solucao, extra = item
    imp_txt, imp_cls = IMPACTO[impacto]
    esf_icone, esf_txt = ESFORCO[esforco]
    selo = f'<span class="selo pontilhado">{e(extra)}</span>' if extra in ("a confirmar", "risco futuro", "decisão do time", "revisto com o RC") else ""
    return f"""
<article class="item">
  <div class="num">{e(id_)}</div>
  <div class="item-corpo">
    <header class="item-topo"><h3>{e(titulo)}</h3>
      <div class="selos"><span class="selo">{e(area)}</span><span class="selo {imp_cls}">{e(imp_txt)}</span>{selo}</div>
    </header>
    <div class="duas">
      <p><b>O que acontece.</b> {e(problema)}</p>
      <p class="fazer"><b>Como resolver.</b> {e(solucao)}</p>
    </div>
    <p class="rodape-item"><span class="esf">{esf_icone} {e(esf_txt)}</span> · quem: {e(quem)} · {e(extra)}</p>
  </div>
</article>"""


def secao(numero: str, rotulo: str, titulo: str, sub: str, corpo: str, quebra: bool = False, primeiro: str = "") -> str:
    """`primeiro` fica na mesma página do título (o título nunca sobra sozinho no pé da página)."""
    return f"""
<section class="secao{' quebra' if quebra else ''}">
  <div class="cabeca">
  <div class="arco"></div>
  <p class="rotulo">{e(numero)} · {e(rotulo)}</p>
  <h2>{e(titulo)}</h2>
  <p class="sub">{e(sub)}</p>
  {primeiro}
  </div>
  {corpo}
</section>"""


def contar(lista, nivel):
    return sum(1 for i in lista if i[3] == nivel)


def tabela_resumo() -> str:
    linhas = ""
    tot = [0, 0, 0]
    for nome, lista in (("Problemas técnicos", TECNICO), ("Segurança", SEGURANCA),
                        ("Inconsistências", INCONSISTENCIA), ("Acessibilidade e facilidade", ACESSIBILIDADE)):
        a, m, b = contar(lista, "alto"), contar(lista, "medio"), contar(lista, "baixo")
        tot = [tot[0] + a, tot[1] + m, tot[2] + b]
        linhas += f"<tr><td><b>{e(nome)}</b></td><td>{len(lista)}</td><td class='n-alto'>{a}</td><td>{m}</td><td>{b}</td></tr>"
    linhas += f"<tr class='total'><td>Total</td><td>{sum(tot)}</td><td class='n-alto'>{tot[0]}</td><td>{tot[1]}</td><td>{tot[2]}</td></tr>"
    return f"""<table class="tabela"><thead><tr><th>Área</th><th>Itens</th><th>Impacto alto</th><th>Médio</th><th>Baixo</th></tr></thead>
<tbody>{linhas}</tbody></table>"""


MEDICOES = [
    ("Letra mínima", "19 px em todas as 28 telas", "Manual: 14 pt, cerca de 18,7 px", True),
    ("Tela de 320 px", "nada estoura na horizontal", "WCAG 1.4.10", True),
    ("Botões e campos sem nome", "nenhum", "WCAG 4.1.2 e 3.3.2", True),
    ("Imagens sem descrição", "nenhuma", "WCAG 1.1.1 · Manual P4.1", True),
    ("Contraste do texto", "nenhum abaixo de 4,5 para 1", "WCAG 1.4.3", True),
    ("Alvos de toque", "nenhum menor que 24 px", "WCAG 2.5.8", True),
    ("Títulos em ordem", "um h1 por página, sem pulos", "WCAG 1.3.1 · Manual P6.4", True),
    ("Foco do teclado e pular conteúdo", "contorno de 3 px e link no topo", "WCAG 2.4.7 e 2.4.1", True),
    ("Fonte dos botões", "pixel; vira OpenDyslexic no modo dislexia", "decisão do time (05/11)", True),
]


def tabela_medicoes() -> str:
    linhas = "".join(
        f"<tr><td><b>{e(a)}</b></td><td>{e(b)}</td><td class='ref'>{e(c)}</td>"
        f"<td>{'<span class=ok>✓</span>' if ok else '<span class=nao>!</span>'}</td></tr>"
        for a, b, c, ok in MEDICOES)
    return f"""<table class="tabela med"><thead><tr><th>O que foi medido</th><th>Resultado</th><th>Regra</th><th></th></tr></thead>
<tbody>{linhas}</tbody></table>
<p class="nota">14 páginas (públicas, os quatro painéis e quatro versões de um material), cada uma em 1280 px e em 320 px.</p>"""


def pagina() -> str:
    urgentes = contar(TECNICO + SEGURANCA + INCONSISTENCIA + ACESSIBILIDADE, "alto")
    capa = f"""
<section class="capa">
  <div class="capa-topo"><p class="rotulo">varredura da plataforma · 5 de novembro de 2026</p>
    <div class="marca"><img src="{IMG}/prisma-logo.svg" alt=""><span>PRISMA</span></div></div>
  <h1>O PRISMA como empresa: o que arrumar primeiro</h1>
  <p class="capa-sub">Uma volta completa pela plataforma, do jeito que ela está hoje. Melhorias, inconsistências,
  problemas técnicos, segurança e acessibilidade. Tudo com o pé no chão.</p>
  <div class="placar">
    <div class="caixa"><span class="r">testes</span><b>181</b><span class="r">de 185 passam</span></div>
    <div class="caixa"><span class="r">letra mínima</span><b>19 px</b><span class="r">nas 28 telas</span></div>
    <div class="caixa amarela"><span class="r">urgentes</span><b>{urgentes}</b><span class="r">impacto alto</span></div>
  </div>
  <ol class="indice">
    <li><span>1</span>O PRISMA em uma página</li>
    <li><span>2</span>O que manter</li>
    <li><span>3</span>Problemas técnicos</li>
    <li><span>4</span>Segurança</li>
    <li><span>5</span>Inconsistências</li>
    <li><span>6</span>Acessibilidade e facilidade</li>
    <li><span>7</span>Pensando como empresa</li>
    <li><span>8</span>O que fazer, em ordem</li>
  </ol>
  <div class="mascotes">
    <figure><img src="{IMG}/professor.png" alt=""><figcaption>professor</figcaption></figure>
    <figure><img src="{IMG}/aluno.png" alt=""><figcaption>aluno</figcaption></figure>
    <figure><img src="{IMG}/familia.png" alt=""><figcaption>família</figcaption></figure>
  </div>
  <div class="capa-pe"><img src="{IMG}/carcara.png" alt="">
    <div><b>Time Carcará 3301</b><br>Varredura feita com o Claude a pedido do Ricardo Coelho (RC), sobre o main de 05/11/2026.
    <p class="mono">Documento interno do time. Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis.</p></div></div>
</section>"""

    resumo = f"""
<div class="tres">
  <div class="bloco verde"><p class="mono">está bom</p><h3>Acessibilidade e cuidado</h3>
    <p>As telas medidas passam nas regras do Manual. Senhas, sessões e permissões foram bem feitas.</p></div>
  <div class="bloco rosa"><p class="mono">preocupa</p><h3>Dados e Administração</h3>
    <p>Na nuvem, uma gravação pode apagar a outra. A senha da Administração aceita tentativas sem fim.</p></div>
  <div class="bloco azul"><p class="mono">muda agora</p><h3>Uma voz só</h3>
    <p>Os apelidos da demonstração levam rótulo. As versões mudam de nome em cada tela.</p></div>
</div>
<h3 class="h3pixel">Quantos itens em cada área</h3>
{tabela_resumo()}
<div class="licao"><p class="mono">a lição principal</p>
<p>O PRISMA está bem construído para uma demonstração. Para virar empresa, falta pouco código e mais
<b>coerência</b>: o que a página promete, o produto precisa entregar, com os mesmos nomes e os mesmos princípios.</p></div>
<div class="nao-agora"><p class="mono">o que não é problema agora</p><ul>
{''.join(f'<li><b>{e(a)}:</b> {e(b)}</li>' for a, b in NAO_AGORA)}
</ul></div>"""

    manter = '<div class="grade-manter">' + "".join(
        f'<div class="ok-cartao"><span class="ok">✓</span><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>' for t, d in MANTER) + "</div>"

    empresa = '<div class="grade-manter">' + "".join(
        f'<div class="ok-cartao emp"><span class="ok">→</span><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>' for t, d in EMPRESA) + "</div>"

    colunas = ""
    for nome, (sub, itens) in PLANO.items():
        colunas += f'<div class="coluna"><h3 class="h3pixel">{e(nome)}</h3><p class="mono">{e(sub)}</p><ul>' + "".join(
            f"<li><span class='quadro'></span>{e(i)}</li>" for i in itens) + "</ul></div>"
    plano = f"""<div class="plano">{colunas}</div>
<div class="regra"><h3>Continua valendo a regra das 8 fases</h3><ol>
<li>Nenhum gasto antes de saber quanto custa (o servidor do T1 entra na planilha da fase 1).</li>
<li>Nenhuma propaganda antes de o PRISMA ficar 24 horas no ar.</li>
<li>Nenhuma rede social antes do piloto.</li></ol></div>
<h3 class="h3pixel">Como esta varredura foi feita</h3>
<ul class="metodo">{''.join(f'<li>{e(m)}</li>' for m in METODO)}</ul>
<div class="fim"><div class="arco"></div><div class="marca grande"><img src="{IMG}/prisma-logo.svg" alt=""><span>PRISMA</span></div>
<p class="lema">Uma aula entra e várias versões saem, para todos.</p>
<p class="mono">Time Carcará 3301 · relatório gerado por docs/pos-evento/gerar_varredura.py</p></div>"""

    corpo = (capa
             + secao("1", "resumo", "O PRISMA em uma página", "O produto funciona e cuida bem de quem usa. O que falta é coerência e uma base firme para dados de verdade.", resumo, True)
             + secao("2", "pontos fortes", "O que manter", "Coisas que já estão no nível de uma empresa. Não mexer sem motivo.", manter)
             + secao("3", "problemas técnicos", "O que pode quebrar", "Do maior para o menor. Cada item diz o que acontece e como resolver.", "".join(cartao(i) for i in TECNICO[1:]), primeiro=cartao(TECNICO[0]))
             + secao("4", "segurança", "Quem pode entrar onde", "A base é boa. Estes são os buracos que ainda ficaram, do maior para o menor.", "".join(cartao(i) for i in SEGURANCA[1:]), primeiro=cartao(SEGURANCA[0]))
             + secao("5", "inconsistências", "O que a página promete e o produto faz", "Lugares onde o PRISMA fala uma coisa e faz outra, ou chama a mesma coisa por nomes diferentes.", "".join(cartao(i) for i in INCONSISTENCIA[1:]), primeiro=cartao(INCONSISTENCIA[0]))
             + secao("6", "acessibilidade e facilidade", "Fácil para todos, de verdade", "As medições automáticas foram muito bem. O que sobra é facilidade de uso e teste com pessoas.", "".join(cartao(i) for i in ACESSIBILIDADE), primeiro=tabela_medicoes())
             + secao("7", "pensando como empresa", "Pequenos passos de empresa", "Nada aqui exige dinheiro grande. São hábitos e detalhes que passam confiança.", empresa)
             + secao("8", "próximos passos", "O que fazer, em ordem", "Primeiro o que é fácil e urgente. Depois o que o professor de fora vai sentir. Por último, o que o piloto pedir.", plano, True))
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>PRISMA · varredura da plataforma</title><style>{CSS}</style></head><body>{corpo}</body></html>"""


CSS = f"""
@font-face {{ font-family: "Pixelify Sans"; src: url("{FONTES}/pixelify-400.woff2") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "Pixelify Sans"; src: url("{FONTES}/pixelify-700.woff2") format("woff2"); font-weight: 700; }}
@font-face {{ font-family: "Atkinson"; src: url("{FONTES}/atkinson-400.woff2") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "Atkinson"; src: url("{FONTES}/atkinson-700.woff2") format("woff2"); font-weight: 700; }}
@font-face {{ font-family: "Departure Mono"; src: url("{FONTES}/departure-mono.woff2") format("woff2"); }}
@page {{ size: A4; margin: 16mm 15mm 18mm; background: #FBF7EE; }}
:root {{ --papel:#FBF7EE; --papel2:#F3EDDF; --tinta:#1E2235; --tinta3:#5B6078; --ceu:#1F6FB2; --laranja:#A3401F;
  --sol:#FFE9A8; --verde:#D7F0D8; --verdeesc:#2E7D32; --rosa:#FFF1EA; --azul:#D6ECFB; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; background: var(--papel); color: var(--tinta); font-family: "Atkinson", sans-serif; font-size: 10.6pt; line-height: 1.42; }}
h1, h2, .h3pixel {{ font-family: "Pixelify Sans", sans-serif; font-weight: 700; }}
.mono, .rotulo, .selo, .rodape-item, .r, .ref, figcaption {{ font-family: "Departure Mono", monospace; }}
.quebra {{ break-before: page; }}
.cabeca {{ break-inside: avoid; }}
.secao {{ margin-top: 9mm; }} .secao.quebra {{ margin-top: 0; }}
.secao h2, .secao .sub, .secao .rotulo, .arco {{ break-after: avoid; }}
.arco {{ height: 6px; background: linear-gradient(90deg,#E5533D 0 16.6%,#FFAD60 16.6% 33.3%,#FFC93C 33.3% 50%,#7BC67E 50% 66.6%,#57B3F9 66.6% 83.3%,#B49AF0 83.3%); margin-bottom: 10px; }}
.rotulo {{ color: var(--ceu); font-size: 9pt; margin: 0 0 2px; }}
h2 {{ font-size: 21pt; margin: 0 0 4px; line-height: 1.1; }}
.sub {{ color: var(--tinta3); margin: 0 0 12px; max-width: 150mm; }}
/* capa */
.capa {{ height: 258mm; overflow: hidden; display: flex; flex-direction: column; background-image: radial-gradient(rgba(30,34,53,.14) 1px, transparent 1.2px); background-size: 14px 14px; padding: 4mm 2mm 0; }}
.capa-topo {{ display: flex; justify-content: space-between; align-items: center; }}
.marca {{ display: flex; align-items: center; gap: 8px; font-family: "Pixelify Sans"; font-weight: 700; font-size: 17pt; }}
.marca img {{ height: 30px; }}
.marca.grande {{ justify-content: center; font-size: 26pt; }} .marca.grande img {{ height: 46px; }}
.capa h1 {{ font-size: 34pt; line-height: 1.08; margin: 22mm 0 6px; max-width: 160mm; }}
.capa-sub {{ font-size: 12.5pt; color: var(--tinta3); max-width: 150mm; margin: 0 0 12mm; }}
.placar {{ display: flex; gap: 12px; margin-bottom: 11mm; }}
.caixa {{ background: #fff; border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 8px 18px; text-align: center; min-width: 40mm; }}
.caixa b {{ display: block; font-size: 25pt; line-height: 1.1; }}
.caixa .r {{ font-size: 8.5pt; color: var(--tinta3); }}
.caixa.amarela {{ background: var(--sol); }}
.indice {{ list-style: none; padding: 0; margin: 0 0 auto; max-width: 112mm; }}
.indice li {{ display: flex; gap: 10px; align-items: center; padding: 5px 0; border-bottom: 1px dashed #b9b3a5; font-size: 11pt; }}
.indice span {{ background: var(--tinta); color: #fff; width: 20px; height: 20px; display: grid; place-items: center; font-size: 9pt; font-weight: 700; }}
.mascotes {{ display: flex; gap: 12px; margin: 8mm 0 4mm; }}
.mascotes figure {{ margin: 0; text-align: center; }} .mascotes img {{ width: 22mm; height: 22mm; border: 1.5px solid var(--tinta); image-rendering: pixelated; display: block; }}
figcaption {{ font-size: 8pt; margin-top: 3px; }}
.capa-pe {{ border-top: 2px solid var(--tinta); padding-top: 8px; display: flex; gap: 12px; align-items: flex-start; font-size: 9.5pt; }}
.capa-pe img {{ width: 17mm; image-rendering: pixelated; }}
.capa-pe .mono {{ font-size: 8pt; color: var(--tinta3); margin: 4px 0 0; }}
/* blocos */
.tres {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 14px; }}
.bloco {{ border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 10px 12px; }}
.bloco h3 {{ margin: 2px 0 4px; font-size: 12pt; }} .bloco p {{ margin: 0; }} .bloco .mono {{ font-size: 8.5pt; }}
.verde {{ background: var(--verde); }} .verde .mono {{ color: var(--verdeesc); }}
.rosa {{ background: var(--rosa); }} .rosa .mono {{ color: var(--laranja); }}
.azul {{ background: var(--azul); }} .azul .mono {{ color: var(--ceu); }}
.h3pixel {{ font-size: 13pt; margin: 14px 0 6px; }}
.tabela {{ break-inside: avoid; width: 100%; border-collapse: collapse; border: 2px solid var(--tinta); background: #fff; font-size: 10pt; }}
.tabela th {{ background: var(--tinta); color: #fff; text-align: left; padding: 6px 10px; font-family: "Departure Mono"; font-weight: 400; font-size: 9pt; }}
.tabela td {{ padding: 6px 10px; border-top: 1px solid #ddd6c6; }}
.tabela .total td {{ background: var(--papel2); font-weight: 700; }}
.n-alto {{ color: var(--laranja); font-weight: 700; }}
.tabela .ref {{ font-size: 8.5pt; color: var(--tinta3); }}
.ok {{ color: #fff; background: var(--verdeesc); display: inline-grid; place-items: center; width: 20px; height: 20px; font-weight: 700; }}
.nao {{ color: #fff; background: var(--laranja); display: inline-grid; place-items: center; width: 20px; height: 20px; font-weight: 700; }}
.nota {{ font-size: 9pt; color: var(--tinta3); margin: 4px 0 12px; }}
.licao {{ background: var(--sol); border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 10px 14px; margin: 16px 0 14px; }}
.licao p {{ margin: 0; font-size: 11pt; }} .licao .mono {{ color: var(--ceu); font-size: 8.5pt; margin-bottom: 3px; }}
.nao-agora {{ border: 2px dashed var(--tinta3); padding: 8px 14px; background: #fff; }}
.nao-agora .mono {{ font-size: 8.5pt; color: var(--tinta3); margin: 0 0 4px; }}
.nao-agora ul {{ margin: 0; padding-left: 18px; }} .nao-agora li {{ margin: 2px 0; }}
/* cartões de item */
.item {{ display: flex; gap: 12px; background: #fff; border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 10px 12px; margin: 0 0 12px; break-inside: avoid; }}
.num {{ background: var(--tinta); color: #fff; min-width: 30px; height: 30px; display: grid; place-items: center; font-weight: 700; font-size: 10.5pt; }}
.item-corpo {{ flex: 1; }}
.item-topo {{ display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }}
.item-topo h3 {{ margin: 2px 0 6px; font-size: 12pt; }}
.selos {{ display: flex; gap: 5px; flex-shrink: 0; }}
.selo {{ border: 1.2px solid var(--tinta); padding: 1px 6px; font-size: 8pt; white-space: nowrap; background: #fff; }}
.selo.alto {{ background: var(--rosa); color: var(--laranja); border-color: var(--laranja); }}
.selo.medio {{ background: var(--sol); }}
.selo.baixo {{ background: var(--papel2); }}
.selo.pontilhado {{ border-style: dashed; }}
.duas {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
.duas p {{ margin: 0; font-size: 9.8pt; }}
.duas .fazer {{ border-left: 3px solid var(--verdeesc); padding-left: 10px; }}
.rodape-item {{ margin: 6px 0 0; font-size: 8pt; color: var(--tinta3); }}
.esf {{ color: var(--tinta); }}
/* manter e empresa */
.grade-manter {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
.ok-cartao {{ display: flex; gap: 10px; background: #fff; border: 2px solid var(--tinta); padding: 10px 12px; break-inside: avoid; }}
.ok-cartao h3 {{ margin: 0 0 3px; font-size: 11.5pt; }} .ok-cartao p {{ margin: 0; font-size: 9.8pt; }}
.ok-cartao .ok {{ flex-shrink: 0; }}
.emp .ok {{ background: var(--ceu); }}
/* plano */
.plano {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }}
.coluna {{ background: #fff; border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 8px 12px; }}
.coluna .h3pixel {{ margin: 2px 0 0; }} .coluna .mono {{ font-size: 8pt; color: var(--tinta3); margin: 0 0 6px; }}
.coluna ul {{ list-style: none; padding: 0; margin: 0; }}
.coluna li {{ display: flex; gap: 7px; margin: 5px 0; font-size: 9.6pt; }}
.quadro {{ width: 12px; height: 12px; border: 1.5px solid var(--tinta); flex-shrink: 0; margin-top: 3px; }}
.regra {{ background: var(--azul); border: 2px solid var(--tinta); box-shadow: 5px 5px 0 var(--tinta); padding: 8px 14px; margin: 14px 0 4px; }}
.regra h3 {{ margin: 0 0 4px; font-size: 11.5pt; }} .regra ol {{ margin: 0; padding-left: 20px; }}
.metodo {{ padding-left: 18px; margin: 0; font-size: 9pt; line-height: 1.35; }} .metodo li {{ margin: 2px 0; }}
.fim {{ text-align: center; margin-top: 8px; break-inside: avoid; }}
.lema {{ font-family: "Pixelify Sans"; font-size: 13pt; margin: 6px 0 2px; }}
.fim .mono {{ font-size: 8pt; color: var(--tinta3); }}
"""

RODAPE = """<div style="width:100%;font-family:monospace;font-size:8px;color:#5B6078;padding:0 15mm;display:flex;justify-content:space-between">
<span>PRISMA · varredura da plataforma · 05/11/2026</span><span>página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>"""


def main() -> None:
    SAIDA_HTML.write_text(pagina(), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        nav = p.chromium.launch(channel=CANAL) if CANAL else p.chromium.launch()
        pg = nav.new_page()
        pg.goto(SAIDA_HTML.as_uri())
        pg.wait_for_timeout(800)
        pg.pdf(path=str(SAIDA_PDF), format="A4", print_background=True, display_header_footer=True,
               header_template="<span></span>", footer_template=RODAPE,
               margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
        nav.close()
    print(f"ok: {SAIDA_PDF.relative_to(RAIZ)}")
    copiar_para_relatorios(SAIDA_PDF)


def copiar_para_relatorios(pdf: Path) -> Path | None:
    """Padrão do time (05/12): todo relatório gerado ganha uma cópia em "Relatórios", na pasta principal da PRISMA
    (a do computador, não a cópia de trabalho do Claude). Essa pasta fica fora do Git: o PDF oficial é o de docs/."""
    import shutil
    import subprocess
    try:
        comum = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=AQUI,
                               capture_output=True, text=True, check=True).stdout.strip()
        principal = Path(comum).parent           # .../prisma/.git -> .../prisma (vale também dentro de um worktree)
    except (OSError, subprocess.CalledProcessError):
        principal = RAIZ
    destino = principal / "Relatórios"
    try:
        destino.mkdir(exist_ok=True)
        shutil.copy2(pdf, destino / pdf.name)
    except OSError as erro:                      # a cópia é uma ajuda: o PDF de docs/ já está pronto
        print(f"aviso: não copiei para {destino} ({erro})")
        return None
    print(f"cópia: {destino / pdf.name}")
    return destino / pdf.name


if __name__ == "__main__":
    main()
