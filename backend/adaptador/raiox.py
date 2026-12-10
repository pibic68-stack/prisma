"""Raio-x de acessibilidade (04/11): cola o link de uma página (ou envia um material) e recebe uma nota pelo Manual.

Para que serve: é a vitrine da PRISMA para quem está fora da escola (plataformas de curso, editoras, sites de
escola). É grátis, sem conta, com limite por dia. No fim do relatório, o convite: "a PRISMA corrige isso sozinha".

O que ele confere SEM IA (rápido e barato), cada item ligado a um critério do Manual e, quando existe, à WCAG:
- página: idioma, título, h1 e títulos sem pular nível, imagens sem texto alternativo, links "clique aqui",
  campos sem rótulo, botão sem nome, zoom travado, vídeo sem legenda, iframe sem título, letra muito pequena,
  texto justificado, tudo em maiúsculas, frases longas e abreviações;
- material (PDF, slides, texto): cor como única informação, imagens sem descrição, frases longas, PDF escaneado,
  estrutura (títulos, "Hoje vamos"), tabelas.
O que ele NÃO confere (e diz no relatório): contraste real das cores da página (precisa do navegador), se a
descrição das imagens é boa, se a ordem de leitura faz sentido. Isso é revisão humana.

Segurança: o servidor só busca endereços públicos (http/https). Endereço interno (localhost, 10.x, 192.168.x,
169.254.x, metadados de nuvem) é recusado, inclusive depois de redirecionamento. Página até 2 MB, 10 segundos.
"""
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

LIMITE_BYTES = 2 * 1024 * 1024
TEMPO = 10
AGENTE = "PRISMA-raio-x/1.0 (verificador de acessibilidade educacional)"
NOTA_DO_SELO = 80                 # nota mínima para o selo "passou no raio-x automático"


class ErroRaioX(Exception):
    """Mensagem já pronta para mostrar à pessoa."""


# ---------------------------------------------------------------- buscar a página com segurança

def _ips_publicos(host: str, porta: int | None = None) -> list[str]:
    """Os endereços do site, se TODOS forem públicos da internet; senão, lista vazia."""
    try:
        infos = socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ErroRaioX("Não achei esse endereço. Confira se o link está certo.") from None
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if getattr(ip, "ipv4_mapped", None):           # ::ffff:127.0.0.1 é o 127.0.0.1 disfarçado
            ip = ip.ipv4_mapped
        # is_global recusa também faixas que is_private não pega (ex.: 100.64.0.0/10, rede interna de provedor)
        if not ip.is_global or ip.is_multicast:
            return []
        ips.append(str(ip))
    return ips


def _endereco_publico(host: str) -> bool:
    return bool(_ips_publicos(host))


def _conectar_no_ip_conferido(host: str, porta: int, tempo) -> socket.socket:
    """Conecta no endereço que acabou de ser conferido. Sem isto, um site que troca de endereço entre a conferência
    e a conexão ("DNS rebinding") levava o raio-x para dentro da rede (item 11 da varredura de 10/12)."""
    ips = _ips_publicos(host, porta)
    if not ips:
        raise ErroRaioX("Esse endereço é de uma rede interna. O raio-x só abre páginas públicas da internet.")
    return socket.create_connection((ips[0], porta), timeout=tempo)


class _ConexaoConferida(http.client.HTTPConnection):
    def connect(self):
        self.sock = _conectar_no_ip_conferido(self.host, self.port, self.timeout)


class _ConexaoConferidaTLS(http.client.HTTPSConnection):
    def connect(self):
        sock = _conectar_no_ip_conferido(self.host, self.port, self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)   # certificado do NOME, como antes


class _AbrirConferido(urllib.request.HTTPHandler, urllib.request.HTTPSHandler):
    def http_open(self, req):
        return self.do_open(_ConexaoConferida, req)

    def https_open(self, req):
        return self.do_open(_ConexaoConferidaTLS, req, context=ssl.create_default_context())


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None                      # cada redirecionamento é conferido à mão (pode apontar para dentro)


def buscar(url: str) -> tuple[str, str]:
    """Devolve (url final, html). Recusa endereço interno, arquivo grande e o que não é página."""
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    # sem proxy do sistema (a conexão vai direto ao endereço conferido)
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}), _AbrirConferido, _SemRedirecionar)
    for _ in range(4):
        partes = urllib.parse.urlsplit(url)
        if partes.scheme.lower() not in ("http", "https") or not partes.hostname:
            raise ErroRaioX("Use um link que começa com http:// ou https://.")
        if partes.username or partes.password:
            raise ErroRaioX("Link com senha não é aceito.")
        if not _endereco_publico(partes.hostname):
            raise ErroRaioX("Esse endereço é de uma rede interna. O raio-x só abre páginas públicas da internet.")
        pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "text/html,*/*;q=0.5"})
        try:
            resposta = abridor.open(pedido, timeout=TEMPO)
        except urllib.error.HTTPError as erro:
            if erro.code in (301, 302, 303, 307, 308) and erro.headers.get("Location"):
                url = urllib.parse.urljoin(url, erro.headers["Location"])
                continue
            if erro.code in (401, 403):
                raise ErroRaioX("Essa página pede login, e o raio-x só lê páginas abertas. Para conferir uma versão "
                                "da PRISMA, baixe-a pelo painel do professor ou use o link de leitura de parceiros.") from None
            raise ErroRaioX(f"A página respondeu com erro {erro.code}.") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ErroRaioX("Não consegui abrir a página. Ela está no ar? Tente de novo.") from None
        with resposta:
            tipo = resposta.headers.get("Content-Type", "")
            if "html" not in tipo.lower():
                raise ErroRaioX("Esse link não é uma página (é um arquivo). Para PDF ou slides, use o envio de material.")
            corpo = resposta.read(LIMITE_BYTES + 1)
            if len(corpo) > LIMITE_BYTES:
                raise ErroRaioX("A página é grande demais para o raio-x (mais de 2 MB).")
            codificacao = resposta.headers.get_content_charset() or "utf-8"
        return url, corpo.decode(codificacao, errors="replace")
    raise ErroRaioX("A página redireciona vezes demais.")


# ---------------------------------------------------------------- ler o HTML

class _Leitor(HTMLParser):
    BLOCOS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "dd", "dt", "blockquote", "figcaption", "div", "section"}
    INVISIVEL = {"script", "style", "noscript", "template", "svg", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.titulo = ""
        self._no_titulo = False
        self.titulos: list[int] = []
        self.imagens: list[dict] = []
        self.links: list[dict] = []
        self._link: dict | None = None
        self.campos: list[dict] = []
        self.rotulos_para: set[str] = set()
        self._dentro_label = 0
        self.botoes: list[dict] = []
        self._botao: dict | None = None
        self.viewport = ""
        self.videos: list[dict] = []
        self._video: dict | None = None
        self.iframes: list[dict] = []
        self.estilos: list[str] = []
        self._estilo = False
        self._invisivel = 0
        self.textos: list[str] = []
        self._atual: list[str] = []
        self.pular = False

    def _fechar_texto(self):
        t = re.sub(r"\s+", " ", "".join(self._atual)).strip()
        if t:
            self.textos.append(t)
        self._atual = []

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if "style" in a:
            self.estilos.append(a["style"])
        if tag in self.INVISIVEL:
            self._invisivel += 1
            if tag == "style":
                self._estilo = True
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "title":
            self._no_titulo = True
        elif re.fullmatch(r"h[1-6]", tag):
            self.titulos.append(int(tag[1]))
        elif tag == "img":
            self.imagens.append({"alt": a.get("alt"), "src": a.get("src", "")[:120],
                                 "decorativa": a.get("role") == "presentation" or a.get("aria-hidden") == "true"})
            if self._link is not None and a.get("alt"):
                self._link["texto"] += " " + a["alt"]
            if self._botao is not None and a.get("alt"):
                self._botao["texto"] += a["alt"]
        elif tag == "a" and "href" in a:
            self._link = {"texto": "", "aria": a.get("aria-label", "") or a.get("title", ""), "href": a["href"][:120]}
            if a["href"].startswith("#") and len(self.links) < 3:
                self.pular = True
        elif tag == "label":
            self._dentro_label += 1
            if a.get("for"):
                self.rotulos_para.add(a["for"])
        elif tag in ("input", "select", "textarea"):
            tipo = a.get("type", "text").lower()
            if tipo not in ("hidden", "submit", "button", "reset", "image"):
                self.campos.append({"id": a.get("id", ""), "aria": a.get("aria-label", "") or a.get("aria-labelledby", "")
                                    or a.get("title", ""), "dentro_label": self._dentro_label > 0, "tipo": tipo,
                                    "onde": _etiqueta(tag, a)})
            elif tipo in ("submit", "button", "reset") and not (a.get("value") or a.get("aria-label")):
                self.botoes.append({"texto": "", "aria": "", "onde": _etiqueta(tag, a)})
        elif tag == "button":
            n = sum(1 for _ in self.botoes) + 1
            self._botao = {"texto": "", "aria": a.get("aria-label", "") or a.get("title", "") or a.get("aria-labelledby", ""),
                           "onde": _etiqueta(tag, a) if len(a) else f"<button> (o {n}º botão da página)"}
        elif tag == "meta" and a.get("name", "").lower() == "viewport":
            self.viewport = a.get("content", "")
        elif tag in ("video", "audio"):
            self._video = {"tipo": tag, "legenda": False, "autoplay": "autoplay" in a, "onde": _etiqueta(tag, a)}
            self.videos.append(self._video)
        elif tag == "track" and self._video is not None and a.get("kind", "subtitles") in ("captions", "subtitles"):
            self._video["legenda"] = True
        elif tag == "iframe":
            self.iframes.append({"title": a.get("title", ""), "src": a.get("src", "")[:120], "onde": _etiqueta(tag, a)})
        if tag in self.BLOCOS or tag == "br":
            self._fechar_texto()

    def handle_endtag(self, tag):
        if tag in self.INVISIVEL:
            self._invisivel = max(0, self._invisivel - 1)
            self._estilo = False
        if tag == "title":
            self._no_titulo = False
        elif tag == "a" and self._link is not None:
            self.links.append(self._link)
            self._link = None
        elif tag == "label":
            self._dentro_label = max(0, self._dentro_label - 1)
        elif tag == "button" and self._botao is not None:
            self.botoes.append(self._botao)
            self._botao = None
        elif tag in ("video", "audio"):
            self._video = None
        if tag in self.BLOCOS:
            self._fechar_texto()

    def handle_data(self, data):
        if self._estilo:
            self.estilos.append(data)
            return
        if self._no_titulo:
            self.titulo += data
        if self._invisivel:
            return
        if self._link is not None:
            self._link["texto"] += data
        if self._botao is not None:
            self._botao["texto"] += data
        self._atual.append(data)


# ---------------------------------------------------------------- conferências

LINK_VAGO = re.compile(r"^(clique aqui|clique|aqui|saiba mais|leia mais|veja mais|mais|link|acesse|click here|here|read more)\.?$", re.I)
ALT_GENERICO = re.compile(r"^(imagem|image|img|foto|photo|figura|picture|pic|banner|logo|icone|ícone|gráfico|grafico)\s*\d*$"
                          r"|^[\w\-]+\.(png|jpe?g|gif|svg|webp)$|^(img|dsc|photo|screenshot)[_\-]?\d+", re.I)


def _passos_titulos(niveis: list[int]) -> list[str]:
    """Passo a passo para quem vai mexer nos títulos: a troca de cada nível, numa rodada só (06/12)."""
    usados = sorted(set(niveis))
    novo = {n: k + (1 if 1 in usados else 2) for k, n in enumerate(usados)}
    passos = [] if 1 in usados else ["acrescente um <h1> com o assunto da página, antes de tudo"]
    passos += [f"troque <h{n}> por <h{novo[n]}>" for n in usados if novo[n] != n]
    return passos


def _etiqueta(tag: str, a: dict) -> str:
    """Como a pessoa acha o elemento no código: a tag com id, name, class ou placeholder."""
    # na ordem em que está escrito no código, para a pessoa achar com Ctrl+F (06/12)
    attrs = " ".join(f'{k}="{v}"' for k, v in a.items() if k in ("id", "name", "class", "placeholder", "type", "src") and v)[:110]
    return f"<{tag} {attrs}>" if attrs else f"<{tag}>"


def _virgula(n: float) -> str:
    return f"{n:g}".replace(".", ",")


def _regras(css: str):
    for seletor, corpo in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        yield re.sub(r"\s+", " ", seletor).strip(), corpo


def _declaracoes(css: str, padrao: str, seletor_ok: str = "") -> list[str]:
    """Declarações de estilo como estão escritas, com o seletor ("body { touch-action: pan-y }"), para a dica."""
    achadas = []
    for seletor, corpo in _regras(css):
        if seletor_ok and not re.search(seletor_ok, seletor, re.I):
            continue
        for m in re.finditer(padrao + r"[^;}]*", corpo, re.I):
            achadas.append(f"{seletor} {{ {m.group(0).strip()} }}")
    return achadas


def _tamanhos(css: str):
    """(seletor, valor escrito, px) de cada font-size em px, rem ou em."""
    for seletor, corpo in _regras(css):
        for m in re.finditer(r"font-size\s*:\s*((\d*\.?\d+)(px|r?em)\b)", corpo, re.I):
            n = float(m.group(2))
            yield seletor, m.group(1), round(n if m.group(3).lower() == "px" else n * 16, 1)


def _luminancia(hexa: str) -> float:
    hexa = hexa.lstrip("#")
    if len(hexa) == 3:
        hexa = "".join(c * 2 for c in hexa)
    canais = [int(hexa[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    canais = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]


def _razao(a: str, b: str) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _cor_que_passa(fundo: str) -> tuple[str, float]:
    """A cor da PRISMA que dá mais contraste naquele fundo: a tinta (#1E2235), o preto ou o branco."""
    return max(((c, _razao(c, fundo)) for c in ("#1E2235", "#000000", "#FFFFFF")), key=lambda x: x[1])


def _contrastes_baixos(css: str) -> list[str] | None:
    """Pares cor/fundo com contraste abaixo de 4,5:1. None = não achou nenhum par para conferir."""
    fundo_body, pares = None, []
    regras = re.findall(r"([^{}]+)\{([^}]*)\}", css)
    for seletor, corpo in regras:
        fundo = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-f]{3}(?:[0-9a-f]{3})?)\b", corpo, re.I)
        if fundo and re.search(r"(^|[\s,])(body|html)\b", seletor):
            fundo_body = fundo.group(1)
    for seletor, corpo in regras:
        cor = re.search(r"(?<![-\w])color\s*:\s*(#[0-9a-f]{3}(?:[0-9a-f]{3})?)\b", corpo, re.I)
        fundo = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-f]{3}(?:[0-9a-f]{3})?)\b", corpo, re.I)
        # só a cor com o fundo da MESMA regra (o fundo herdado de outro bloco não dá para saber sem o navegador);
        # o texto do body usa o fundo do body
        if cor and fundo:
            pares.append((seletor.strip()[:30], cor.group(1), fundo.group(1)))
        elif cor and fundo_body and re.search(r"(^|[\s,])(body|html|main|p|article)\s*$", seletor.strip()):
            pares.append((seletor.strip()[:30], cor.group(1), fundo_body))
    if not pares:
        return None
    baixos = []
    for seletor, a, b in pares:
        la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
        razao = (la + 0.05) / (lb + 0.05)
        if razao < 4.5:
            sug, r2 = _cor_que_passa(b)
            baixos.append(f"{seletor} {{ color: {a} }} no fundo {b} ({_virgula(round(razao, 1))}:1): troque a cor para {sug} "
                          f"({_virgula(round(r2, 1))}:1)" if r2 >= 4.5 else
                          f"{seletor} {{ color: {a} }} no fundo {b} ({_virgula(round(razao, 1))}:1): nenhuma cor passa nesse fundo; "
                          f"escureça ou clareie o fundo")
    return baixos


ABREVIACOES = re.compile(r"\b(ex\.|etc\.|obs\.|p\. ?ex\.|pág\.|cf\.|vs\.)", re.I)


def _frases(textos: list[str]) -> list[str]:
    frases = []
    for t in textos:
        if len(t.split()) < 4:
            continue                       # menu, botão, rótulo
        frases += [f for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ú0-9\"“])", t) if len(f.split()) >= 3]
    return frases


def _n(qtd: int, singular: str, plural: str) -> str:
    """R3 (06/12): plural certo, sem parênteses ("1 imagem", "3 imagens"), como pede o Manual (P3)."""
    return f"{qtd} {singular if qtd == 1 else plural}"


def _item(codigo: str, wcag: str, titulo: str, ok: bool, peso: int, detalhe: str, como: str,
          exemplos: list[str] | None = None, nao_se_aplica: bool = False) -> dict:
    return {"criterio": codigo, "wcag": wcag, "titulo": titulo, "ok": ok, "peso": peso, "detalhe": detalhe,
            "como_corrigir": como, "exemplos": (exemplos or [])[:5], "nao_se_aplica": nao_se_aplica}


def analisar_html(html: str, url: str = "") -> dict:
    L = _Leitor()
    try:
        L.feed(html)
        L.close()
    except Exception:                       # HTML quebrado: segue com o que leu
        pass
    L._fechar_texto()
    itens: list[dict] = []

    itens.append(_item("P5.4", "3.1.1", "Idioma da página declarado", bool(L.lang), 2,
                       f'lang="{L.lang}"' if L.lang else "A página não diz em que língua está.",
                       'Ponha lang="pt-BR" na tag <html>. O leitor de tela usa isso para pronunciar certo.'))
    itens.append(_item("P5.4", "2.4.2", "Título da página", bool(L.titulo.strip()), 1,
                       L.titulo.strip()[:80] or "Sem <title>.", "Dê um título que diga do que a página trata."))
    h1 = L.titulos.count(1)
    pulos = [f"h{a} → h{b}" for a, b in zip(L.titulos, L.titulos[1:]) if b > a + 1]
    itens.append(_item("P6.4", "1.3.1", "Títulos em ordem (h1 e sem pular nível)", h1 >= 1 and not pulos, 2,
                       f"{_n(h1, 'título h1', 'títulos h1')}; {_n(len(pulos), 'pulo de nível', 'pulos de nível')}."
                       if L.titulos else "Nenhum título na página.",
                       # R2 (06/12): mais de um h1 não reprova mais; o que conta é ter h1 e não pular nível
                       "Abra a página com um h1 com o assunto e siga com h2, h3 em ordem, sem pular nível. "
                       "Quem usa leitor de tela navega pelos títulos.",
                       _passos_titulos(L.titulos) if (h1 < 1 or pulos) else []))
    sem_alt = [i["src"] for i in L.imagens if i["alt"] is None and not i["decorativa"]]
    # A1 (06/12): alt que não descreve ("imagem", "foto", nome de arquivo) vale como sem alt
    genericos = [i["src"] for i in L.imagens if i["alt"] is not None and not i["decorativa"] and ALT_GENERICO.match(i["alt"].strip())]
    sem_alt += genericos
    itens.append(_item("P4.1", "1.1.1", "Imagens com texto alternativo", not sem_alt, 5,
                       (f"{len(sem_alt)} de {_n(len(L.imagens), 'imagem', 'imagens')} sem descrição"
                        + (f" ({len(genericos)} com alt que não descreve, como \"imagem\")" if genericos else "") + ".")
                       if L.imagens else "Nenhuma imagem.",
                       'Toda imagem que informa ganha alt com o que ela mostra. Enfeite ganha alt="".', sem_alt,
                       nao_se_aplica=not L.imagens))
    vagos = [l["texto"].strip() or f'<a href="{l.get("href", "")}"> (link sem texto)' for l in L.links
             if (not l["aria"] or LINK_VAGO.match(l["aria"].strip())) and (LINK_VAGO.match(l["texto"].strip()) or not l["texto"].strip())]
    itens.append(_item("P5.4", "2.4.4", "Links que dizem para onde vão", not vagos, 2,
                       _n(len(vagos), "link vago", "links vagos") + ' ("clique aqui", "saiba mais" ou vazio).'
                       if vagos else "Os links têm texto claro.",
                       'Troque o texto do link mostrado pelo destino: "Baixar a lista de exercícios (PDF)". Link sem texto (só ícone) ganha aria-label.', vagos,
                       nao_se_aplica=not L.links))
    sem_rotulo = [c.get("onde") or c["tipo"] for c in L.campos if not (c["aria"] or c["dentro_label"] or (c["id"] and c["id"] in L.rotulos_para))]
    itens.append(_item("P5.4", "3.3.2", "Campos de formulário com rótulo", not sem_rotulo, 2,
                       _n(len(sem_rotulo), "campo", "campos") + " sem rótulo." if sem_rotulo else "Os campos têm rótulo.",
                       'Para cada campo mostrado, ponha antes dele <label for="nome">Nome completo</label> e dê ao campo o '
                       'id="nome" (o mesmo do for). O placeholder some quando a pessoa digita e não serve de rótulo.',
                       sem_rotulo, nao_se_aplica=not L.campos))
    sem_nome = [b for b in L.botoes if not (b["texto"].strip() or b["aria"])]
    itens.append(_item("P5.4", "4.1.2", "Botões com nome", not sem_nome, 2,
                       _n(len(sem_nome), "botão", "botões") + " sem nome (só ícone)." if sem_nome else "Os botões têm nome.",
                       'No botão mostrado, acrescente aria-label com o que ele faz: <button aria-label="Buscar">.',
                       [b.get("onde", "") for b in sem_nome],
                       nao_se_aplica=not L.botoes))
    # dicas que um humano consegue seguir (06/12): cada item diz ONDE está o problema, como escrito no código
    trava_meta = re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", L.viewport, re.I)
    # A6 (06/12): o zoom também trava pelo CSS (touch-action sem pinch-zoom)
    trava_css = [d for d in _declaracoes("\n".join(L.estilos), r"touch-action\s*:\s*(?![^;}]*pinch-zoom)(?:none|pan-[xy][^;}]*)")]
    trava = trava_meta or trava_css
    onde_zoom = ([f'<meta name="viewport" content="{L.viewport}">'] if trava_meta else []) + trava_css
    itens.append(_item("P2.2", "1.4.4", "Zoom liberado", not trava, 3,
                       "A página proíbe aumentar com os dedos." if trava else "Dá para aumentar a página.",
                       ("Na meta viewport, apague user-scalable=no e maximum-scale=1. " if trava_meta else "")
                       + ("No estilo, apague a declaração touch-action mostrada (ou use touch-action: manipulation). " if trava_css else "")
                       + "Quem tem baixa visão precisa do zoom.", onde_zoom)),
    sem_legenda = [v.get("onde") or v["tipo"] for v in L.videos if v["tipo"] == "video" and not v["legenda"]]
    itens.append(_item("P5.1", "1.2.2", "Vídeos com legenda", not sem_legenda, 4,
                       _n(len(sem_legenda), "vídeo", "vídeos") + " sem faixa de legenda." if sem_legenda else "Os vídeos têm legenda.",
                       'Dentro do <video> mostrado, acrescente <track kind="captions" src="legenda.vtt" srclang="pt">. '
                       'A PRISMA transcreve o áudio do vídeo para você.', sem_legenda, nao_se_aplica=not L.videos))
    auto = [f'<{v["tipo"]} autoplay>' for v in L.videos if v["autoplay"]]
    play_js = [m.group(0).strip() for m in re.finditer(r"[^\n;{}]*\.play\(\s*\)[^\n;]*", html)] if L.videos else []
    auto += play_js                                             # A8 (06/12): play pelo JavaScript
    if auto:
        itens.append(_item("P2.7", "1.4.2", "Som e vídeo sem tocar sozinhos", False, 1,
                           _n(len(auto), "mídia toca sozinha.", "mídias tocam sozinhas."),
                           ("Tire o atributo autoplay da tag. " if any("autoplay" in a for a in auto) else "")
                           + ("Apague, no script, a linha que chama .play() quando a página abre. " if play_js else "")
                           + "Deixe a pessoa apertar o play.", auto))
    iframes = [i.get("onde") or i["src"] for i in L.iframes if not i["title"]]
    if L.iframes:
        itens.append(_item("P5.4", "4.1.2", "Quadros embutidos (iframe) com título", not iframes, 1,
                           _n(len(iframes), "iframe", "iframes") + " sem title.",
                           'No <iframe> mostrado, acrescente title="Vídeo da aula" (diga o que tem dentro).', iframes))

    css = "\n".join(L.estilos)
    # A2 (06/12): rem e em também (1rem = 16 px no padrão do navegador); o exemplo traz a regra como está escrita
    letras = []
    for seletor, valor, px in _tamanhos(css):
        if px < 12:
            letras.append((px, f"{seletor} {{ font-size: {valor} }} ({_virgula(px)} px)"))
    pequenas = sorted({px for px, _ in letras})
    itens.append(_item("P2.2", "1.4.4", "Letra de tamanho legível", not pequenas, 1,
                       f"Há letra de {', '.join(_virgula(p) for p in pequenas[:4])} px no estilo." if pequenas
                       else "Nenhuma letra abaixo de 12 px no estilo lido.",
                       "Troque o font-size mostrado por 1rem (16 px) ou mais. O raio-x reprova abaixo de 12 px; o Manual "
                       "recomenda 14 pt (cerca de 19 px) no texto de leitura.", [e for _, e in letras])),
    justificado = bool(re.search(r"text-align\s*:\s*justify", css, re.I))
    itens.append(_item("P2.5", "1.4.8", "Texto alinhado à esquerda, sem justificar", not justificado, 2,
                       "Há texto justificado." if justificado else "Sem texto justificado no estilo lido.",
                       "Texto justificado abre buracos entre as palavras e atrapalha quem tem dislexia."))
    maiusculas = [t for t in L.textos if len(t) > 25 and sum(c.isupper() for c in t if c.isalpha()) > 0.85 * max(1, sum(c.isalpha() for c in t))]
    caps_css = [d for d in _declaracoes(css, r"text-transform\s*:\s*uppercase", r"^(?:body|html|main|p|article|li)\b")]
    caps_css += _declaracoes(css, r"font-variant(?:-caps)?\s*:\s*(?:all-)?small-caps")
    partes_caps = ([_n(len(maiusculas), "trecho longo", "trechos longos") + " escrito em maiúsculas"] if maiusculas else []) + \
                  ([_n(len(caps_css), "regra de estilo", "regras de estilo") + " que põe o texto em maiúsculas"] if caps_css else [])
    itens.append(_item("P2.3", "", "Sem frases inteiras em maiúsculas", not maiusculas and not caps_css, 1,
                       (" e ".join(partes_caps) + ".") if partes_caps else "Nenhum texto longo em maiúsculas.",
                       ("Reescreva o trecho com letra normal (só a primeira maiúscula). " if maiusculas else "")
                       + ("Apague do estilo a declaração mostrada (text-transform ou font-variant). " if caps_css else "")
                       + "Frase toda em maiúsculas perde o formato das palavras e fica mais difícil de ler.",
                       caps_css + [m[:80] for m in maiusculas]))

    frases = _frases(L.textos)
    longas = [f for f in frases if len(f.split()) > 20]
    media = round(sum(len(f.split()) for f in frases) / len(frases), 1) if frases else 0
    parte = len(longas) / len(frases) if frases else 0
    itens.append(_item("P3.1", "3.1.5", "Frases curtas (até 20 palavras)", parte <= 0.15, 3,
                       f"{len(longas)} de {_n(len(frases), 'frase', 'frases')} passam de 20 palavras (média de {_virgula(media)})."
                       if frases else "Pouco texto corrido.",
                       "Divida as frases longas. A PRISMA faz uma versão em Leitura Fácil e confere cada frase.",
                       [f[:140] + "…" for f in longas], nao_se_aplica=not frases))
    abrev = sorted({m.group(1).lower() for t in L.textos for m in ABREVIACOES.finditer(t)})
    itens.append(_item("P3.5", "3.1.4", "Sem abreviações", not abrev, 1,
                       f"Abreviações: {', '.join(abrev)}." if abrev else "Nenhuma abreviação comum.",
                       'Escreva por extenso: "por exemplo" em vez de "ex.".'))
    itens.append(_item("P5.4", "2.4.1", 'Atalho "pular para o conteúdo"', L.pular, 1,
                       "Tem atalho no começo da página." if L.pular else "Sem atalho para pular o menu.",
                       'Um link no começo, "Pular para o conteúdo", ajuda quem navega pelo teclado.'))
    palavras = sum(len(t.split()) for t in L.textos)
    # A3 (06/12): a lista de exercícios em foto. Muita imagem e quase nenhum texto = o conteúdo está na imagem
    informativas = [i for i in L.imagens if not i["decorativa"]]
    so_imagem = len(informativas) >= 2 and palavras < 40 * len(informativas) and palavras < 200
    itens.append(_item("P4.1", "1.4.5", "Conteúdo em texto, não só em imagem", not so_imagem, 5,
                       f"{_n(len(informativas), 'imagem', 'imagens')} e só {palavras} palavras de texto: o conteúdo parece estar nas imagens."
                       if so_imagem else "O conteúdo principal está em texto.",
                       "Escreva na página o texto que está dentro das imagens mostradas (ou publique o PDF com texto). "
                       "A PRISMA lê e gera versões; a foto não serve a quem usa leitor de tela.",
                       [i["src"] for i in informativas] if so_imagem else [], nao_se_aplica=not informativas))
    # A5 (06/12): contraste simples, só das regras de CSS que trazem cor e fundo juntos (ou do body)
    baixos = _contrastes_baixos(css)
    if baixos is not None:
        itens.append(_item("P2.1", "1.4.3", "Contraste entre texto e fundo", not baixos, 4,
                           (_n(len(baixos), "combinação", "combinações") + " abaixo de 4,5:1 (" + ", ".join(baixos[:3]) + ").") if baixos
                           else "As cores lidas no estilo têm contraste suficiente.",
                           "Use a cor sugerida em cada combinação mostrada (ela passa naquele fundo). O mínimo é 4,5:1.", baixos))
    # A10 (06/12): página montada por JavaScript: o raio-x não vê o conteúdo e não pode dar selo
    # só quando a página não explica o pouco texto por imagens (a lista em foto já tem item próprio)
    montada_por_js = palavras < 30 and not informativas and bool(re.search(r"<script\b", html, re.I))
    if montada_por_js:
        itens.append(_item("P5.4", "", "Conteúdo no HTML (sem depender de JavaScript)", False, 4,
                           "A página chega quase vazia e é montada pelo JavaScript. O raio-x não conseguiu ler o conteúdo.",
                           "Mande o HTML já com o texto (renderização no servidor) ou envie o material pelo raio-x de material."))
    resultado = _fechar(itens, {"url": url, "titulo": L.titulo.strip()[:120], "tipo": "pagina",
                           "palavras": palavras},
                   # R1 (06/12): desde A5 o contraste é conferido em parte
                   ["Contraste (P2.1): o raio-x confere só quando a cor do texto e a do fundo estão na mesma regra de "
                    "estilo. Fundo herdado, imagem de fundo e degradê ficam de fora: confira no navegador, por exemplo "
                    "com o Lighthouse.",
                    "Se as descrições das imagens são boas (P4.2) e se a ordem de leitura faz sentido: revisão humana.",
                    "Páginas montadas por JavaScript depois de abrir podem ter mais conteúdo do que o raio-x leu."])
    if montada_por_js:          # sem conteúdo lido não há nota boa nem selo (06/12)
        resultado.update(nota=min(resultado["nota"], 40), faixa="baixa", selo=False)
    return resultado


def analisar_documento(doc) -> dict:
    """Raio-x de um material lido pela PRISMA (PDF, slides, texto): as barreiras que a PRISMA corrige."""
    from . import leitor_pdf
    itens: list[dict] = []
    blocos = doc.blocos
    texto_corrido = [b.texto for b in blocos if b.tipo == "paragrafo"] + [x for b in blocos if b.tipo in ("lista", "etapas") for x in b.itens]
    escaneado = any("escaneado" in p.lower() for p in doc.pendencias) or (not texto_corrido and any(b.tipo == "imagem" for b in blocos))
    itens.append(_item("P5.4", "1.4.5", "Texto de verdade (não foto da página)", not escaneado, 3,
                       "O arquivo parece escaneado: o texto é uma imagem." if escaneado else "O texto pode ser lido por leitor de tela.",
                       "A PRISMA lê a página escaneada com IA e o professor confere."))
    imagens = [b for b in blocos if b.tipo == "imagem"]
    sem = [b.arquivo for b in imagens if not b.alt]
    itens.append(_item("P4.1", "1.1.1", "Imagens com descrição", not sem, 3,
                       f"{len(sem)} de {_n(len(imagens), 'imagem', 'imagens')} sem descrição." if imagens else "Nenhuma imagem.",
                       "A PRISMA sugere a descrição com IA e o professor aprova.", nao_se_aplica=not imagens))
    cor = list(doc.cores) + list(doc.figuras_coloridas)
    itens.append(_item("P1.1", "1.4.1", "Cor nunca sozinha", not cor, 3,
                       f"Informação em cor: {', '.join(cor[:4])}." if cor else "Nenhuma informação só por cor.",
                       "A PRISMA põe um símbolo em cada cor e uma legenda.", cor))
    frases = _frases([leitor_pdf.para_texto_simples(t) for t in texto_corrido])
    longas = [f for f in frases if len(f.split()) > 20]
    parte = len(longas) / len(frases) if frases else 0
    itens.append(_item("P3.1", "3.1.5", "Frases curtas (até 20 palavras)", parte <= 0.15, 3,
                       f"{len(longas)} de {_n(len(frases), 'frase', 'frases')} passam de 20 palavras." if frases else "Pouco texto corrido.",
                       "A versão Texto mais direto divide e simplifica, sem perder os conceitos.",
                       [f[:140] + "…" for f in longas], nao_se_aplica=not frases))
    from . import tipografia
    titulos = [b for b in blocos if b.tipo == "titulo"]
    questoes = [b for b in blocos if b.tipo == "paragrafo" and tipografia.numero_de_questao(b.texto)]
    estrutura = len(titulos) >= 1 or len(questoes) >= 2          # lista de questões numeradas também é estrutura
    itens.append(_item("P6.4", "1.3.1", "Estrutura com títulos", estrutura, 2,
                       (_n(len(titulos), "título de seção", "títulos de seção")
                        + (f" e {_n(len(questoes), 'questão numerada', 'questões numeradas')}." if questoes else "."))
                       if estrutura else "Sem títulos: tudo é um bloco só.",
                       "A PRISMA marca os títulos e abre com o quadro Hoje vamos."))
    abrev = sorted({m.group(1).lower() for t in texto_corrido for m in ABREVIACOES.finditer(t)})
    itens.append(_item("P3.5", "3.1.4", "Sem abreviações", not abrev, 1,
                       f"Abreviações: {', '.join(abrev)}." if abrev else "Nenhuma abreviação comum.",
                       "A versão Texto mais direto escreve por extenso."))
    tabelas = sum(1 for b in blocos if b.tipo == "tabela")
    return _fechar(itens, {"titulo": doc.titulo, "tipo": "material", "tabelas": tabelas,
                           "imagens": len(imagens), "origem": doc.origem},
                   ["Tamanho e contraste da letra do arquivo original: a PRISMA refaz a página com letra e contraste do Manual.",
                    "Se o conteúdo está certo e se as descrições são boas: o professor confere antes de publicar."])


def _fechar(itens: list[dict], info: dict, limites: list[str]) -> dict:
    validos = [i for i in itens if not i["nao_se_aplica"]]
    total = sum(i["peso"] for i in validos) or 1
    nota = round(100 * sum(i["peso"] for i in validos if i["ok"]) / total)
    return {**info, "nota": nota, "faixa": "boa" if nota >= NOTA_DO_SELO else "media" if nota >= 55 else "baixa",
            "itens": itens, "nao_conferido": limites, "data": date.today().isoformat(), "selo": nota >= NOTA_DO_SELO}


# ---------------------------------------------------------------- guardar (para o selo)

def chave_do_site(url: str) -> str:
    partes = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
    base = (partes.hostname or "").lower().removeprefix("www.") + (partes.path.rstrip("/") or "")
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def guardar(pasta: Path, resultado: dict) -> str:
    pasta.mkdir(parents=True, exist_ok=True)
    chave = chave_do_site(resultado["url"])
    resumo = {k: resultado[k] for k in ("url", "titulo", "nota", "faixa", "data", "selo")}
    (pasta / f"{chave}.json").write_text(json.dumps(resumo, ensure_ascii=False), encoding="utf-8")
    return chave


def ler_guardado(pasta: Path, chave: str) -> dict | None:
    if not re.fullmatch(r"[0-9a-f]{16}", chave or ""):
        return None
    arq = pasta / f"{chave}.json"
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def selo_svg(resumo: dict | None) -> str:
    """O selo que um site pode exibir. Diz o que é: um raio-x AUTOMÁTICO, com data. Não é certificado."""
    if not resumo:
        texto, nota, cor = "sem raio-x", "–", "#5B6078"
    else:
        texto = "raio-x PRISMA"
        nota = f"{resumo['nota']}/100"
        cor = "#2E7D32" if resumo["nota"] >= NOTA_DO_SELO else "#A3401F" if resumo["nota"] < 55 else "#8A5A2B"
    data = (resumo or {}).get("data", "")
    data_br = "/".join(reversed(data.split("-"))) if data else ""
    titulo = f"Raio-x automático de acessibilidade PRISMA: {nota}" + (f" em {data_br}" if data_br else "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="196" height="40" viewBox="0 0 196 40" role="img" aria-label="{titulo}">
<title>{titulo}</title>
<rect x="1.5" y="1.5" width="193" height="37" fill="#FBF7EE" stroke="#1E2235" stroke-width="3"/>
<rect x="3" y="3" width="34" height="34" fill="#CDEBFE"/>
<polygon points="20,8 31,31 9,31" fill="#FFFFFF" stroke="#1E2235" stroke-width="2.5"/>
<rect x="31" y="15" width="5" height="3" fill="#E5533D"/><rect x="31" y="19" width="5" height="3" fill="#FFC93C"/><rect x="31" y="23" width="5" height="3" fill="#57B3F9"/>
<text x="44" y="17" font-family="Verdana, Arial, sans-serif" font-size="10" fill="#1E2235">{texto}</text>
<text x="44" y="31" font-family="Verdana, Arial, sans-serif" font-size="12" font-weight="700" fill="{cor}">{nota}</text>
<text x="190" y="31" text-anchor="end" font-family="Verdana, Arial, sans-serif" font-size="9" fill="#3A3F5C">{data_br}</text>
</svg>"""
