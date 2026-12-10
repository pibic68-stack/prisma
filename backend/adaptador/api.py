"""API HTTP da PRISMA: o mesmo servidor entrega o site (web/), a aba de instruções e a API.

Rodar (de dentro de backend/):   python -m adaptador.api      -> http://127.0.0.1:8000
Documentação interativa:         http://127.0.0.1:8000/docs

Quem pode o quê:
  - escola: cadastra-se com o código que passa aos professores; só VÊ professores, turmas, alunos e materiais;
  - professor: cria turmas e alunos fictícios, envia materiais, revisa, descreve imagens, aprova e lê os feedbacks;
  - aluno: vê os materiais PUBLICADOS da própria turma e avalia (estrelas e sugestão, as duas opcionais);
  - família: vê os mesmos materiais e pode tirar um material do painel do próprio aluno (não da turma).
Ciclo de vida (critério P10.1: nada chega ao aluno sem aprovação):
    POST /api/adaptar -> "rascunho" -> POST .../aprovar -> "publicado"
Imagem sem descrição bloqueia a aprovação (P4.1).

Segurança: sessão em cookie HttpOnly (SameSite=Lax); todo pedido que muda dados precisa do
cabeçalho "X-Prisma: 1" (impede que outro site faça pedidos em nome de quem está logado);
limite de tentativas de login e de envios por hora.
"""
from __future__ import annotations

import io
import json
import tempfile
import os
import re
import shutil
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import criacao, diario_erros, inspecao, progresso
from . import contas, ia, leitores, pipeline, regras
from .leitores import EXT_FOTO, EXT_MIDIA, EXT_PDF, EXT_PPT, EXT_TEXTO

RAIZ = Path(__file__).resolve().parents[1]
_DADOS = Path(os.environ["PRISMA_DADOS"]) if os.environ.get("PRISMA_DADOS") else None   # volume na nuvem
SAIDA = (_DADOS or RAIZ) / "saida"
ENVIOS = (_DADOS or RAIZ) / "envios"
# Nuvem (Railway): PRISMA_DEMO_PUBLICA=1 mostra "Entrar sem senha" com as contas de demonstração
# e publica sozinha os materiais de teste. A banca abre o site e usa, sem cadastro.
DEMO_PUBLICA = os.environ.get("PRISMA_DEMO_PUBLICA", "").strip() in ("1", "sim", "true")
NA_VERCEL = bool(os.environ.get("VERCEL"))          # funções sem servidor: sem disco fixo nem tarefa de fundo
SITE = RAIZ.parent / "web"

LIMITE_BYTES = 300 * 1024 * 1024   # 300 MB (vídeos grandes devem ser comprimidos antes)
EXTENSOES = EXT_TEXTO | EXT_PDF | EXT_PPT | EXT_MIDIA | EXT_FOTO
ID_VALIDO = re.compile(r"^[0-9a-f]{12}$")
COOKIE = "prisma_sessao"
ENVIOS_POR_HORA = 20               # por professor: protege a cota gratuita da IA

# Sem /docs aberto (10/12): ele mostrava a lista de todas as rotas, até as da Administração. No computador do time
# ele continua em http://127.0.0.1:8000/docs (rotas no fim da seção "administração").
app = FastAPI(title="PRISMA – adaptador de material", version="0.2", docs_url=None, redoc_url=None, openapi_url=None)

# Rotas que outros sites podem chamar (parceiros, raio-x, selo e as perguntas públicas das páginas abertas por
# duplo clique). As demais (contas, materiais, Administração) só respondem ao próprio site: o navegador bloqueia
# o pedido de um site de fora (item 1 da varredura de 10/12: um site malicioso usava a Administração do PC).
ROTAS_ABERTAS = ("/api/v1/", "/api/raio-x/", "/api/selo/", "/api/saude", "/api/opcoes", "/api/planos")


class _CorsSoNasRotasAbertas(CORSMiddleware):
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and not scope["path"].startswith(ROTAS_ABERTAS):
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)


# CORS sem credenciais: nas rotas abertas, outra origem até chama a API, mas nunca com o cookie de quem está logado.
app.add_middleware(_CorsSoNasRotasAbertas, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def _cabecalhos_de_seguranca(request: Request, chamar):
    """Cabeçalhos de proteção em toda resposta (05/11; ver docs/seguranca.md):
    - nosniff: o navegador não "adivinha" que um arquivo enviado é página ou programa;
    - quadro (iframe): só o próprio PRISMA põe as páginas dele dentro de outra; o link de leitura dos
      parceiros (/api/v1/abrir/…) pode ir para dentro da plataforma deles;
    - referrer: o endereço completo (com códigos) não vaza para outros sites;
    - permissões: o site não pede câmera, microfone nem localização;
    - HSTS: com https, o navegador não volta para http."""
    resposta = await chamar(request)
    cab = resposta.headers
    cab.setdefault("X-Content-Type-Options", "nosniff")
    cab.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    cab.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if not request.url.path.startswith("/api/v1/abrir/"):
        cab.setdefault("X-Frame-Options", "SAMEORIGIN")
    if _https(request):
        cab.setdefault("Strict-Transport-Security", "max-age=15552000")
    return resposta


@app.middleware("http")
async def protecoes(request: Request, chamar):
    # /api/v1/ é a API dos parceiros: autentica pela chave (Authorization), nunca pelo cookie, então não precisa
    # (e uma plataforma de fora nem saberia mandar) o cabeçalho X-Prisma (05/11)
    if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/v1/") \
            and request.method in ("POST", "PUT", "PATCH", "DELETE") and request.headers.get("x-prisma") != "1":
        return JSONResponse({"detail": "Pedido recusado."}, status_code=403)
    resposta = await chamar(request)
    # o navegador sempre confere se o arquivo mudou (senão, depois de uma atualização, mostra CSS velho)
    resposta.headers.setdefault("Cache-Control", "no-cache")
    resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    resposta.headers.setdefault("Referrer-Policy", "same-origin")
    resposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    return resposta


@app.exception_handler(contas.ErroConta)
async def erro_conta(_: Request, erro: contas.ErroConta):
    return JSONResponse({"detail": {"erro": erro.texto, "campo": erro.campo}}, status_code=erro.status)


# ---------- quem está pedindo ----------

def _ip(request: Request) -> str:
    if NA_VERCEL:
        # na Vercel o endereço real vem nestes cabeçalhos, que a própria Vercel escreve por cima do que o visitante
        # mandar (S2 da varredura de 05/11: sem isto, todos podiam parecer o mesmo endereço)
        real = request.headers.get("x-real-ip") or request.headers.get("x-forwarded-for", "").split(",")[0]
        if real.strip():
            return real.strip()
    # atrás do túnel da Cloudflare todo pedido chega de 127.0.0.1; o IP real vem neste cabeçalho
    host = request.client.host if request.client else ""
    if host in ("127.0.0.1", "::1"):
        return request.headers.get("cf-connecting-ip", host)
    return host


def _https(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").lower() == "https"


def usuario(request: Request) -> dict | None:
    return contas.sessao(request.cookies.get(COOKIE))


def exigir(request: Request, *perfis: str) -> dict:
    u = usuario(request)
    if not u:
        raise HTTPException(401, "Entre na sua conta para continuar.")
    if perfis and u["perfil"] not in perfis:
        raise HTTPException(403, "Esta área não é para o seu perfil.")
    return u


def _abrir_sessao(request: Request, resposta: Response, token: str, duracao: int, lembrar: bool, info: dict) -> dict:
    resposta.set_cookie(COOKIE, token, max_age=duracao if lembrar else None, httponly=True,
                        samesite="lax", secure=_https(request), path="/")
    return {"ok": True, **info, "destino": f"painel/{info['perfil']}.html"}


# ---------- utilidades de material ----------

def _pasta(id_: str) -> Path:
    if not ID_VALIDO.match(id_):
        raise HTTPException(404, "Material não encontrado.")
    pasta = SAIDA / id_
    if not (pasta / "estado.json").exists():
        raise HTTPException(404, "Material não encontrado.")
    return pasta


def _ler(pasta: Path, nome: str) -> dict:
    return json.loads((pasta / nome).read_text(encoding="utf-8"))


def _gravar(pasta: Path, nome: str, dados: dict) -> None:
    """Grava num arquivo temporário e troca de uma vez: quem lê ao mesmo tempo (a produção corre em segundo plano)
    nunca encontra o arquivo pela metade."""
    alvo = pasta / nome
    tmp = alvo.with_name(f".{nome}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, alvo)


def _do_professor(id_: str, prof: dict) -> Path:
    pasta = _pasta(id_)
    if _ler(pasta, "estado.json").get("professor_id") != prof["id"]:
        raise HTTPException(404, "Material não encontrado.")      # não revela que existe
    return pasta


def _resumo(id_: str, pasta: Path) -> dict:
    estado = _ler(pasta, "estado.json")
    if not (pasta / "revisao.json").exists():          # primeira produção ainda em andamento (ou falhou)
        nome = estado.get("nome") or Path(estado.get("envio", "material")).name
        return {"id": id_, "material": nome, "titulo": nome, "estado": estado["estado"], "criado": estado["criado"],
                "turma_id": estado.get("turma_id"), "turma": estado.get("turma_nome"), "pode_publicar": False,
                "versoes": {}, "erro": estado.get("erro")}
    revisao = _ler(pasta, "revisao.json")
    nomes = regras.versoes(regras.carregar_manual())
    return {
        "id": id_,
        "material": revisao["material"],
        "titulo": revisao.get("titulo") or revisao["material"],
        "estado": estado["estado"],
        "criado": estado["criado"],
        "turma_id": estado.get("turma_id"),
        "turma": estado.get("turma_nome"),
        "pode_publicar": revisao["pode_publicar"] and estado["estado"] != "processando",
        "erro": estado.get("erro"),
        "versoes": {
            nome: {**v, "nome": nomes.get(nome, {}).get("nome", nome),
                   "rotulo": nomes.get(nome, {}).get("rotulo_aluno", nome),   # P5.3: jeito de estudar, nunca deficiência
                   **({"url": f"/api/previa/{id_}/{v['arquivo']}"} if "arquivo" in v else {})}
            for nome, v in revisao["versoes"].items()
        },
    }


def _detalhe(id_: str, pasta: Path) -> dict:
    if not (pasta / "revisao.json").exists():
        return {**_resumo(id_, pasta), "transformacoes_aplicadas": [], "pendencias_para_o_professor": [],
                "bloqueios": [], "imagens": [], "imagens_sem_descricao": [],
                "conceitos": {"lista": [], "origem": "", "conferencia": []}, "desafios": [], "sinais": {}}
    revisao = _ler(pasta, "revisao.json")
    return {
        **_resumo(id_, pasta),
        "transformacoes_aplicadas": revisao["transformacoes_aplicadas"],
        "pendencias_para_o_professor": revisao["pendencias_para_o_professor"],
        "bloqueios": revisao["bloqueios"],
        # origem: "pendente" (sem descrição), "ia" (escrita pela IA, conferir), "professor" ou "original"
        "imagens": revisao.get("imagens", []),
        "imagens_sem_descricao": [i["arquivo"] for i in revisao.get("imagens", []) if not i["alt"]],
        "conceitos": revisao.get("conceitos") or {"lista": [], "origem": "", "conferencia": []},
        "desafios": revisao.get("desafios") or [],
        "guia_familia": revisao.get("guia_familia") or {"texto": "", "origem": ""},
        "sinais": (_ler(pasta, "estado.json").get("perfil") or {}).get("sinais") or {},
        "trechos": revisao.get("trechos") or {},
        "pedido_ia": revisao.get("pedido_ia", ""),
        "destaque": revisao.get("destaque", ""),
        # atividade (06/12): gabarito, selo, kit de estudo; o que o professor escolheu fica no perfil
        "gabarito_encontrado": revisao.get("gabarito_encontrado"),
        "gabarito_separado": revisao.get("gabarito_separado", False),
        "gabarito": revisao.get("gabarito") or {},
        "nota_raiox": revisao.get("nota_raiox"),
        "selo": revisao.get("selo", False),
        "escolhas": {k: (_ler(pasta, "estado.json").get("perfil") or {}).get(k)
                     for k in ("separar_gabarito", "gabarito_alunos", "selo", "kit_estudo", "glossario", "responder_falando")},
        "glossario": revisao.get("glossario") or {},
    }


def _processar(id_: str, arquivo: Path, perfil: dict | None, descricoes: dict | None,
               request: Request | None = None, dono: int | None = None, usar_ia: bool = True,
               codigo: str | None = None, ao_terminar=None) -> dict:
    # o site manda um código para acompanhar a produção ao vivo (GET /api/progresso/{codigo})
    if codigo is None and request is not None:
        codigo = request.headers.get("X-Prisma-Acompanhar")
    progresso.comecar(codigo, dono)
    erro_final = None
    try:
        return pipeline.adaptar(arquivo, perfil, SAIDA, ia.obter_provedor() if usar_ia else None,
                                descricoes=descricoes, nome_pasta=id_)
    except ia.ErroIA as erro:                  # IA fora do ar, chave recusada, limite gratuito...
        # para quem usa: frase calma e código; o detalhe ("erro 503") fica no diário do time (05/11)
        from . import diario_erros
        ref = diario_erros.para_pessoa(f"IA na produção do material {id_}", erro)
        erro_final = f"A parte que usa inteligência artificial não respondeu agora ({ref}). Tente de novo em alguns minutos."
        raise HTTPException(502, erro_final)
    except ValueError as erro:                 # formato não suportado
        erro_final = str(erro)
        raise HTTPException(415, str(erro))
    except RuntimeError as erro:               # biblioteca opcional não instalada
        erro_final = str(erro)
        raise HTTPException(501, str(erro))
    except Exception as erro:                  # erro inesperado: o motivo real vai para o diário e para a tela
        from . import diario_erros
        ref = diario_erros.para_pessoa(f"produção do material {id_} ({Path(arquivo).name})", erro)
        if type(erro).__name__ in ("FileDataError", "PDFSyntaxError", "PSEOF", "EmptyFileError") or "password" in str(erro).lower():
            erro_final = "Não consegui ler este arquivo. Ele pode estar corrompido ou protegido por senha."
        else:
            erro_final = (f"Não deu para produzir as versões agora ({ref}). Tente de novo; se repetir, "
                          "mande o código para o time PRISMA.")
        raise HTTPException(422, erro_final)
    finally:
        if ao_terminar is not None:             # o estado do material muda ANTES de o site saber que terminou
            try:
                ao_terminar(erro_final)
            except Exception:
                pass
        progresso.terminar(erro_final)


def _ia_usada() -> str:
    """"groq:llama-3.3-70b-versatile" (texto) + imagem/áudio se forem outras: para comparar IAs no piloto."""
    try:
        t = ia.descricao_config()["tarefas"]
    except Exception:
        return ""
    partes = []
    for tarefa in ("texto", "imagem", "audio"):
        x = t.get(tarefa)
        if x and (tarefa == "texto" or x != t.get("texto")):
            partes.append((f"{tarefa}=" if tarefa != "texto" else "") + f"{x['servico']}:{x['modelo']}")
    return " ".join(partes) or "sem IA"


# Produção em segundo plano: o link público (túnel da Cloudflare) desiste de esperar depois de 100 segundos
# (erro 524), e um PDF com IA ocupada passa disso. Então o servidor responde na hora ("processando") e o site
# acompanha pelo /api/progresso. Na Vercel não há processo de fundo: lá continua tudo no mesmo pedido.
EM_FUNDO = not NA_VERCEL


def _rodar(id_: str, arquivo: Path, perfil: dict | None, descricoes: dict | None, request: Request | None,
           dono: int | None, usar_ia: bool = True, novo: bool = False) -> dict | None:
    """Gera as versões. Com o site acompanhando e fora da Vercel, em segundo plano: devolve None na hora."""
    codigo = request.headers.get("X-Prisma-Acompanhar") if request is not None else None
    pasta = SAIDA / id_
    if not (EM_FUNDO and codigo):
        try:
            r = _processar(id_, arquivo, perfil, descricoes, None, dono, usar_ia, codigo)
            _mudar_estado(pasta, "rascunho", erro=None)
            return r
        except HTTPException:
            if novo:
                shutil.rmtree(ENVIOS / id_, ignore_errors=True)
                shutil.rmtree(pasta, ignore_errors=True)
            raise
    _mudar_estado(pasta, "processando")
    progresso.comecar(codigo, dono)          # já existe antes da linha de execução começar: o site não vê "esperando"
    progresso.soltar()

    def fim(erro_final):
        if erro_final:
            _mudar_estado(pasta, "falhou", erro=erro_final)
        else:
            _mudar_estado(pasta, "rascunho", erro=None)

    def trabalho():
        try:
            _processar(id_, arquivo, perfil, descricoes, None, dono, usar_ia, codigo, ao_terminar=fim)
        except HTTPException:
            pass                             # o motivo já foi gravado por fim()
        except Exception as erro:            # nunca deixa o material preso em "processando"
            from . import diario_erros
            _mudar_estado(pasta, "falhou", erro=f"Não deu para produzir as versões agora ({diario_erros.para_pessoa('produção em segundo plano', erro)}).")
    import threading
    threading.Thread(target=trabalho, name=f"prisma-{id_}", daemon=True).start()
    return None


def _mudar_estado(pasta: Path, estado: str, **extra) -> None:
    arq = pasta / "estado.json"
    if not arq.exists():
        return
    dados = _ler(pasta, "estado.json")
    if dados.get("estado") == "publicado":
        return
    dados["estado"] = estado
    for k, v in extra.items():
        if v is None:
            dados.pop(k, None)
        else:
            dados[k] = v
    _gravar(pasta, "estado.json", dados)


def _servir(pasta: Path, caminho: str) -> FileResponse:
    alvo = (pasta / caminho).resolve()
    if pasta.resolve() not in alvo.parents or not alvo.is_file() or alvo.name in ("estado.json", "revisao.json", "descricoes.json"):
        raise HTTPException(404, "Arquivo não encontrado.")
    if alvo.suffix.lower() == ".txt" and alvo.name.startswith("braille"):
        # o arquivo do Braille Fácil é gravado em cp1252 (o programa exige); dito como UTF-8, o navegador mostrava
        # "Figura da p�gina" (06/11)
        return FileResponse(alvo, media_type="text/plain; charset=windows-1252")
    return FileResponse(alvo)


def _todos_materiais() -> list[tuple[str, Path]]:
    if not SAIDA.exists():
        return []
    return [(p.name, p) for p in SAIDA.glob("*") if ID_VALIDO.match(p.name) and (p / "estado.json").exists()]


def _limitar_envios(professor_id: int) -> None:
    """Tudo o que gasta a IA conta aqui: envio, "Criar com a PRISMA" e o avaliador (item 4 da varredura de 10/12).
    Fica no banco: vale igual em todas as cópias do servidor."""
    try:
        contas.conferir_limite(f"ia:{professor_id}", ENVIOS_POR_HORA, 3600,
                               f"Limite de {ENVIOS_POR_HORA} pedidos à IA por hora atingido. Tente mais tarde.",
                               contar=True)
    except contas.ErroConta as erro:
        raise HTTPException(429, erro.texto)


def _conferir_arquivo(caminho: Path, limite: int | None = None, onde: str = "envio") -> None:
    """Arquivo feito para travar a PRISMA (ou disfarçado) é recusado antes da leitura de verdade (10/12)."""
    problema = inspecao.conferir(caminho, limite, onde)
    if problema:
        raise HTTPException(422, problema)


# ---------- rotas públicas ----------

@app.get("/api/saude")
def saude(request: Request) -> dict:
    # a Vercel recusa pedidos acima de 4,5 MB e o link público da Cloudflare acima de 100 MB, antes de chegarem
    # à PRISMA (erro 413). O site avisa antes de enviar.
    limite = LIMITE_BYTES // (1024 * 1024)
    if NA_VERCEL:
        limite = 4.5
    elif "cf-ray" in request.headers:
        limite = 95
    return {"ok": True, "ia_ligada": ia.configurada(), "cadastro_aberto": bool(contas.codigo_escola()) or contas.ha_escolas(),
            "formatos": sorted(EXTENSOES), "demo_publica": DEMO_PUBLICA, "limite_envio_mb": limite,
            # detalhes da IA (ocupada, tentativas, modelo) na tela: só no modo do time (05/11)
            "detalhes_tecnicos": os.environ.get("PRISMA_DETALHES_TECNICOS", "").strip() in ("1", "sim", "true")}


ARQUIVO_COMPARTILHAR = Path(__file__).resolve().parents[2] / "compartilhar.json"   # escrito pelo tunel.py


NOMES_LOCAIS = ("127.0.0.1", "localhost", "::1")


def _do_proprio_computador(request: Request) -> bool:
    """Pedido feito no computador que roda a PRISMA, pela própria página da PRISMA (não pelo link público, nem por
    outro aparelho do Wi-Fi, nem por outro site aberto no navegador do time).
    O túnel da Cloudflare chega como 127.0.0.1, mas sempre traz os cabeçalhos do visitante."""
    from urllib.parse import urlsplit
    if NA_VERCEL or any(h in request.headers for h in ("cf-connecting-ip", "x-forwarded-for", "cf-ray", "x-real-ip",
                                                       "forwarded")):
        return False
    if not (request.client and request.client.host in NOMES_LOCAIS):
        return False
    # 10/12: um site de fora que faz o próprio nome apontar para 127.0.0.1 ("DNS rebinding") chega com o nome dele
    if urlsplit("//" + request.headers.get("host", "")).hostname not in NOMES_LOCAIS:
        return False
    # 10/12: pedido que um outro site aberto no navegador dispara (o navegador sempre diz de onde veio)
    if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return False
    origem = request.headers.get("origin")
    if origem is not None and urlsplit(origem).hostname not in NOMES_LOCAIS:
        return False
    return True


@app.get("/api/compartilhar")
def compartilhar(request: Request) -> dict:
    """Link público, endereço no Wi-Fi e (só no próprio computador) as contas de demonstração."""
    try:
        info = json.loads(ARQUIVO_COMPARTILHAR.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        info = {}
    local = _do_proprio_computador(request)
    saida = {"link": info.get("link"), "rede": info.get("rede"), "estado": info.get("estado", "sem túnel"),
             "local": local, "demo": None}
    if local:
        from . import demo
        try:
            saida["demo"] = demo.garantir()
        except Exception as erro:              # banco travado etc.: a página segue sem as contas
            saida["demo"] = {"erro": str(erro)}
    return saida


class EntradaDemo(BaseModel):
    perfil: str                 # professor, escola, aluno, familia
    aluno: int = 0              # qual aluno da turma de demonstração (0, 1, 2)


@app.post("/api/demo/entrar")
def entrar_demo(corpo: EntradaDemo, request: Request, resposta: Response) -> dict:
    """Só no site público (PRISMA_DEMO_PUBLICA=1): entra com uma conta fictícia, sem senha."""
    if not DEMO_PUBLICA:
        raise HTTPException(404, "Não encontrado.")
    if corpo.perfil not in ("professor", "escola", "aluno", "familia"):
        raise HTTPException(422, "Perfil desconhecido.")
    from . import demo
    try:
        demo.limpar_visitantes()       # o que outro visitante enviou há mais de 1 hora some (10/12)
    except Exception as erro:          # limpar nunca impede a demonstração de abrir
        diario_erros.registrar("limpeza da demonstração", erro)
    if NA_VERCEL:
        demo.semear_rapido()           # sem processo de fundo na Vercel: publica os PDFs de teste agora (segundos)
    token, duracao, info = demo.abrir_sessao(corpo.perfil, corpo.aluno)
    return _abrir_sessao(request, resposta, token, duracao, False, info)


@app.on_event("startup")
def _soltar_presos() -> None:
    """Material que ficou "processando" porque a PRISMA foi fechada no meio: vira "deu errado" (dá para gerar de novo)."""
    for id_, pasta in _todos_materiais():
        try:
            if _ler(pasta, "estado.json").get("estado") == "processando":
                _mudar_estado(pasta, "falhou", erro="A PRISMA foi fechada no meio da produção. Use \"Gerar as versões de novo\".")
        except Exception:
            continue


@app.on_event("startup")
def _copia_automatica() -> None:
    """Cópia de segurança ao ligar e a cada 24 h (fora da Vercel; desliga com PRISMA_COPIA_AUTOMATICA=0)."""
    if not os.environ.get("PRISMA_SEM_COPIA_AO_LIGAR"):
        from . import copia
        copia.automatica()


@app.on_event("startup")
def _semear_demo() -> None:
    if DEMO_PUBLICA and not NA_VERCEL:
        from . import demo
        demo.semear_em_segundo_plano()


@app.get("/api/opcoes")
def opcoes() -> dict:
    """Necessidades (lista fechada, P10.2) e figurinhas, para montar os formulários."""
    return {"necessidades": contas.NECESSIDADES, "preferencias": contas.PREFERENCIAS, "figuras": contas.FIGURAS}


# ---------- contas e sessão ----------

class NovoProfessor(BaseModel):
    nome: str
    email: str
    senha: str
    codigo_escola: str = ""
    lembrar: bool = False
    plano: str = ""            # "" (escola ou piloto, pelo código), "gratis" ou "mais"
    periodo: str = ""          # Professor+: "mensal" ou "anual"


class NovaEscola(BaseModel):
    nome: str
    email: str
    senha: str
    codigo: str
    lembrar: bool = False
    plano: str = ""
    periodo: str = ""
    pagamento: str = ""


class Entrada(BaseModel):
    perfil: str
    email: str = ""
    senha: str = ""
    codigo: str = ""
    turma: str = ""
    figuras: list[str] = []
    lembrar: bool = False


@app.post("/api/contas/professor", status_code=201)
def cadastrar_professor(corpo: NovoProfessor, request: Request, resposta: Response) -> dict:
    token, duracao, info = contas.criar_professor(corpo.nome, corpo.email, corpo.senha, corpo.codigo_escola,
                                                  _ip(request), corpo.lembrar, corpo.plano, corpo.periodo)
    return _abrir_sessao(request, resposta, token, duracao, corpo.lembrar, info)


@app.post("/api/contas/escola", status_code=201)
def cadastrar_escola(corpo: NovaEscola, request: Request, resposta: Response) -> dict:
    token, duracao, info = contas.criar_escola(corpo.nome, corpo.email, corpo.senha, corpo.codigo, _ip(request),
                                               corpo.lembrar, corpo.plano, corpo.periodo, corpo.pagamento)
    plano = contas.assinatura(corpo.plano, corpo.periodo, corpo.pagamento)   # pagamento de verdade: em breve
    return {**_abrir_sessao(request, resposta, token, duracao, corpo.lembrar, info), "assinatura": plano}


@app.get("/api/planos")
def planos() -> dict:
    return {"planos": contas.PLANOS, "periodos": contas.PERIODOS, "pagamentos": contas.PAGAMENTOS,
            "professor": contas.PLANOS_PROFESSOR}


def _limitar_plano(professor_id: int) -> None:
    """Plano Grátis: poucos materiais por mês (a IA gratuita tem cota)."""
    limite = contas.plano_do_professor(professor_id).get("materiais_por_mes")
    if not limite:
        return
    mes = datetime.now(timezone.utc).strftime("%Y-%m")
    feitos = sum(1 for _, p in _todos_materiais()
                 if (e := _ler(p, "estado.json")).get("professor_id") == professor_id and e.get("criado", "").startswith(mes))
    if feitos >= limite:
        raise HTTPException(402, f"O seu plano permite {limite} materiais por mês, e você já usou todos. "
                                 "No mês que vem libera de novo. Para mais, conheça o Professor+.")


@app.post("/api/entrar")
def entrar(corpo: Entrada, request: Request, resposta: Response) -> dict:
    ip = _ip(request)
    if corpo.perfil == "professor":
        token, duracao, info = contas.entrar_professor(corpo.email, corpo.senha, ip, corpo.lembrar)
    elif corpo.perfil == "escola":
        token, duracao, info = contas.entrar_escola(corpo.email, corpo.senha, ip, corpo.lembrar)
    elif corpo.perfil == "aluno":
        token, duracao, info = contas.entrar_aluno(corpo.turma, corpo.figuras, ip, corpo.lembrar)
    elif corpo.perfil == "familia":
        token, duracao, info = contas.entrar_familia(corpo.codigo, ip, corpo.lembrar)
    else:
        raise HTTPException(400, "Perfil desconhecido.")
    return _abrir_sessao(request, resposta, token, duracao, corpo.lembrar, info)


@app.post("/api/sair")
def sair(request: Request, resposta: Response) -> dict:
    contas.sair(request.cookies.get(COOKIE))
    resposta.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.get("/api/eu")
def eu(request: Request) -> dict | None:
    """Quem está logado, ou null. Sem 401 aqui: as páginas públicas perguntam isso o tempo todo
    e um erro no console a cada visita assusta quem abre o F12."""
    u = usuario(request)
    if u and u.get("perfil") == "professor":
        u = {**u, "plano": contas.plano_do_professor(u["id"])}
    return u


# ---------- turmas e alunos (professor) ----------

class NovaTurma(BaseModel):
    nome: str


class DadosAluno(BaseModel):
    apelido: str = ""
    necessidades: list[str] = []
    preferencias: list[str] = []


@app.get("/api/turmas")
def listar_turmas(request: Request) -> list[dict]:
    return contas.turmas_do_professor(exigir(request, "professor")["id"])


@app.post("/api/turmas", status_code=201)
def nova_turma(corpo: NovaTurma, request: Request) -> dict:
    return contas.criar_turma(exigir(request, "professor")["id"], corpo.nome)


@app.post("/api/turmas/{turma_id}/alunos", status_code=201)
def novo_aluno(turma_id: int, corpo: DadosAluno, request: Request) -> dict:
    prof = exigir(request, "professor")
    return contas.criar_aluno(prof["id"], turma_id, corpo.apelido, corpo.necessidades, corpo.preferencias)


@app.patch("/api/alunos/{aluno_id}")
def mudar_aluno(aluno_id: int, corpo: DadosAluno, request: Request) -> dict:
    prof = exigir(request, "professor")
    return contas.atualizar_aluno(prof["id"], aluno_id, corpo.necessidades, corpo.preferencias)


@app.delete("/api/alunos/{aluno_id}")
def apagar_aluno(aluno_id: int, request: Request) -> dict:
    contas.remover_aluno(exigir(request, "professor")["id"], aluno_id)
    return {"ok": True}


@app.post("/api/turmas/{turma_id}/destravar")
def destravar_turma(turma_id: int, request: Request) -> dict:
    """Muitas figurinhas erradas trancam a turma por 15 minutos; o professor destrava na hora (10/12)."""
    contas.destravar_turma(exigir(request, "professor")["id"], turma_id)
    return {"ok": True}


# ---------- materiais (professor) ----------

@app.post("/api/adaptar", status_code=201)
def adaptar(request: Request, arquivo: UploadFile, turma_id: int = Form(...), perfil: str | None = Form(None),
            conceitos: str | None = Form(None)) -> dict:
    """Recebe o material e a turma. As versões saem conforme as necessidades dos alunos da turma
    (mais as marcadas em `perfil`, se houver). Cria um rascunho."""
    prof = exigir(request, "professor")
    perfil_turma = contas.perfil_da_turma(prof["id"], turma_id)
    nome = Path(arquivo.filename or "material").name
    ext = Path(nome).suffix.lower()
    if ext not in EXTENSOES:
        raise HTTPException(415, f"Formato {ext or 'desconhecido'} não suportado. Use: {', '.join(sorted(EXTENSOES))}.")
    try:
        extra = json.loads(perfil) if perfil else {}
        if not isinstance(extra, dict):
            raise ValueError
    except ValueError:
        raise HTTPException(422, "O perfil precisa ser um JSON de objeto.")
    perfil_final = {
        "necessidades": sorted(set(perfil_turma["necessidades"]) | set(extra.get("necessidades") or [])),
        "preferencias": sorted(set(perfil_turma["preferencias"]) | set(extra.get("preferencias") or [])),
    }
    lista = _lista_conceitos(conceitos)
    if lista:
        perfil_final["conceitos"] = lista
    _limitar_plano(prof["id"])
    _limitar_envios(prof["id"])
    return criar_material(prof["id"], turma_id, perfil_turma, perfil_final, nome, arquivo.file, request)


def criar_material(prof_id: int, turma_id: int, perfil_turma: dict, perfil_final: dict, nome: str, origem,
                   request: Request | None = None, usar_ia: bool = True) -> dict:
    """Guarda o arquivo, gera as versões e cria o rascunho. `origem` é um arquivo aberto (bytes)."""
    ext = Path(nome).suffix.lower()
    id_ = uuid.uuid4().hex[:12]
    pasta_envio = ENVIOS / id_
    pasta_envio.mkdir(parents=True)
    seguro = re.sub(r"[^\w.-]+", "-", Path(nome).stem, flags=re.UNICODE).strip("-") or "material"
    caminho = pasta_envio / f"{seguro}{ext}"

    total = 0
    with caminho.open("wb") as saida:
        while bloco := origem.read(1024 * 1024):
            total += len(bloco)
            if total > LIMITE_BYTES:
                saida.close()
                shutil.rmtree(pasta_envio, ignore_errors=True)
                raise HTTPException(413, f"Arquivo maior que {LIMITE_BYTES // (1024 * 1024)} MB.")
            saida.write(bloco)
    try:
        _conferir_arquivo(caminho, LIMITE_BYTES, "material do professor")
    except HTTPException:
        shutil.rmtree(pasta_envio, ignore_errors=True)
        raise

    pasta = SAIDA / id_
    pasta.mkdir(parents=True, exist_ok=True)
    _gravar(pasta, "estado.json", {
        "estado": "processando", "criado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "envio": f"{id_}/{caminho.name}", "perfil": perfil_final, "nome": nome,
        "professor_id": prof_id, "turma_id": turma_id, "turma_nome": perfil_turma["turma"],
        "ia": _ia_usada() if usar_ia else "sem IA",
    })
    if _rodar(id_, caminho, perfil_final, None, request, prof_id, usar_ia, novo=True) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    _mudar_estado(pasta, "rascunho")
    return _detalhe(id_, pasta)


def _lista_conceitos(texto) -> list[str]:
    """"condensação, lençóis freáticos; evaporação" -> lista (vírgula, ponto e vírgula ou quebra de linha)."""
    if isinstance(texto, list):
        itens = texto
    else:
        itens = re.split(r"[,;\n]+", texto or "")
    return [re.sub(r"\s+", " ", str(i)).strip()[:60] for i in itens if str(i).strip()][:20]


class Conceitos(BaseModel):
    conceitos: list[str]


@app.post("/api/materiais/{id_}/conceitos")
def mudar_conceitos(id_: str, corpo: Conceitos, request: Request) -> dict:
    """O professor ajusta os conceitos-chave que não podem sumir; as versões são geradas de novo."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado["estado"] == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    perfil = dict(estado.get("perfil") or {})
    perfil["conceitos"] = _lista_conceitos(corpo.conceitos)
    estado["perfil"] = perfil
    _gravar(pasta, "estado.json", estado)
    descricoes = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else None
    if _rodar(id_, ENVIOS / estado["envio"], perfil, descricoes, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


class Ajustes(BaseModel):
    pedido_ia: str | None = None                       # "use exemplos de cozinha", "não troque a palavra soluto"
    trechos: dict[str, dict[str, str]] | None = None   # {"lf2": {"texto original": "texto do professor"}}
    guia_familia: str | None = None                    # texto do professor para a família ("" = volta a ser da IA)
    separar_gabarito: bool | None = None               # tira o gabarito do arquivo das versões dos alunos (06/12)
    gabarito: dict[str, str] | None = None             # {"1": "b"} respostas conferidas pelo professor
    gabarito_alunos: dict[str, bool] | None = None     # {"conferir": True, "pdf": False}
    selo: bool | None = None                           # selo "Revisado com a PRISMA" (só com nota 90+)
    kit_estudo: bool | None = None                     # versão Estudar: cartões, mapa, resumo, 3 jeitos
    glossario: bool | None = None                      # "Palavras da aula" no fim das versões (07/12)
    glossario_professor: str | None = None             # "palavra: explicação" por linha ("" = volta a ser da IA)
    responder_falando: bool | None = None              # microfone na caixa de resposta (voz pelo navegador)


@app.post("/api/materiais/{id_}/ajustes")
def mudar_ajustes(id_: str, corpo: Ajustes, request: Request) -> dict:
    """O professor muda o que a IA fez (05/11): um pedido para a IA refazer o texto mais direto e/ou trechos
    reescritos à mão. Os dois ficam guardados e valem em toda nova geração deste material."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado["estado"] == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    perfil = dict(estado.get("perfil") or {})
    if corpo.pedido_ia is not None:
        perfil["pedido_ia"] = re.sub(r"\s+", " ", corpo.pedido_ia).strip()[:400]
    if corpo.trechos is not None:
        guardados = dict(perfil.get("trechos_professor") or {})
        for versao, mapa in corpo.trechos.items():
            if versao not in ("lf1", "lf2"):
                continue
            atual = dict(guardados.get(versao) or {})
            for original, novo in list(mapa.items())[:300]:
                original = re.sub(r"\s+", " ", original).strip()[:4000]
                if novo.strip():
                    atual[original] = novo.strip()[:4000]
                else:
                    atual.pop(original, None)           # apagar o texto do professor = volta a ser da IA
            guardados[versao] = atual
        perfil["trechos_professor"] = guardados
    if corpo.guia_familia is not None:
        perfil["guia_familia_professor"] = re.sub(r"\s+", " ", corpo.guia_familia).strip()[:900]
    if corpo.glossario_professor is not None:
        perfil["glossario_professor"] = corpo.glossario_professor.strip()[:3000]
    for campo in ("separar_gabarito", "selo", "kit_estudo", "glossario", "responder_falando"):
        if getattr(corpo, campo) is not None:
            perfil[campo] = bool(getattr(corpo, campo))
    if corpo.gabarito is not None:
        perfil["gabarito"] = {str(int(k)): re.sub(r"\s+", " ", str(v)).strip()[:300]
                              for k, v in list(corpo.gabarito.items())[:80] if str(k).isdigit() and str(v).strip()}
    if corpo.gabarito_alunos is not None:
        perfil["gabarito_alunos"] = {"conferir": bool(corpo.gabarito_alunos.get("conferir")),
                                     "pdf": bool(corpo.gabarito_alunos.get("pdf"))}
    estado["perfil"] = perfil
    _gravar(pasta, "estado.json", estado)
    descricoes = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else None
    if _rodar(id_, ENVIOS / estado["envio"], perfil, descricoes, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


class Sinais(BaseModel):
    sinais: dict[str, str]     # {"evaporação": "https://..."} vídeo do sinal (sinalário, dicionário do INES...)


@app.post("/api/materiais/{id_}/sinais")
def mudar_sinais(id_: str, corpo: Sinais, request: Request) -> dict:
    """Links de vídeos de sinais em Libras para os conceitos (os sinais variam por região: o professor escolhe)."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado["estado"] == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    limpos = {}
    for termo, url in list(corpo.sinais.items())[:30]:
        url = (url or "").strip()
        if url and not re.match(r"^https?://[^\s<>\"]+$", url):
            raise HTTPException(422, f"O link de \"{termo}\" precisa começar com https://")
        if url:
            limpos[str(termo).strip()[:60]] = url[:300]
    perfil = dict(estado.get("perfil") or {})
    perfil["sinais"] = limpos
    estado["perfil"] = perfil
    _gravar(pasta, "estado.json", estado)
    descricoes = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else None
    if _rodar(id_, ENVIOS / estado["envio"], perfil, descricoes, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


@app.get("/api/materiais")
def listar_materiais(request: Request) -> list[dict]:
    """Visão do professor: os próprios materiais, mais recentes primeiro."""
    prof = exigir(request, "professor")
    itens = [_resumo(i, p) for i, p in _todos_materiais() if _ler(p, "estado.json").get("professor_id") == prof["id"]]
    return sorted(itens, key=lambda i: i["criado"], reverse=True)


@app.get("/api/materiais/{id_}")
def ver_material(id_: str, request: Request) -> dict:
    return _detalhe(id_, _do_professor(id_, exigir(request, "professor")))


@app.delete("/api/materiais/{id_}")
def apagar_material(id_: str, request: Request) -> dict:
    pasta = _do_professor(id_, exigir(request, "professor"))
    shutil.rmtree(pasta, ignore_errors=True)
    shutil.rmtree(ENVIOS / id_, ignore_errors=True)
    contas.apagar_avaliacoes(id_)
    return {"ok": True}


class Descricoes(BaseModel):
    imagens: dict[str, str]   # {"imagens/img-001.png": "Texto alternativo"}


@app.post("/api/materiais/{id_}/descricoes")
def escrever_descricoes(id_: str, corpo: Descricoes, request: Request) -> dict:
    """O professor escreve (ou corrige) as descrições das imagens; as versões são geradas de novo."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado["estado"] == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    anteriores = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else {}
    todas = {**anteriores, **{k: v.strip()[:1000] for k, v in corpo.imagens.items() if v.strip()}}
    _gravar(pasta, "descricoes.json", todas)
    if _rodar(id_, ENVIOS / estado["envio"], estado.get("perfil"), todas, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


def prof_id(request: Request) -> int | None:
    u = usuario(request)
    return u["id"] if u else None


@app.get("/api/progresso/{codigo}")
def ver_progresso(codigo: str, request: Request) -> dict:
    """Como está a produção que o professor pediu (etapa, passos, diário, números da IA)."""
    prof = exigir(request, "professor")
    a = progresso.obter(codigo)
    if not a or (a.dono is not None and a.dono != prof["id"]):
        return {"codigo": codigo, "etapa": "Esperando o servidor começar", "passo": 0, "passos": 0,
                "segundos": 0, "terminou": False, "erro": None, "diario": [], "ia": {}}
    return a.para_dict()


@app.get("/api/ia/teste")
def testar_ia(request: Request) -> dict:
    """Pergunta curtinha à IA, sem cache: mostra se ela está respondendo agora, em quanto tempo e com qual modelo."""
    exigir(request, "professor")
    try:
        provedor = ia.obter_provedor()
    except RuntimeError as erro:
        return {"ligada": False, "ok": False, "erro": str(erro)}
    if not provedor:
        return {"ligada": False, "ok": False,
                "erro": "Nenhuma IA foi escolhida neste computador. Abra a página Administração e escolha uma."}
    texto = provedor.para("texto") if hasattr(provedor, "para") else provedor
    inicio = time.time()
    try:
        resposta = provedor.gerar("Responda só com a palavra: ok", "Teste de conexão da PRISMA.")
    except ia.ErroIA as erro:
        return {"ligada": True, "ok": False, "erro": str(erro), "segundos": round(time.time() - inicio, 1)}
    return {"ligada": True, "ok": True, "modelo": getattr(texto, "modelo", ""), "servico": getattr(texto, "nome", ""),
            "segundos": round(time.time() - inicio, 1), "resposta": resposta[:40]}


@app.post("/api/materiais/{id_}/refazer")
def refazer(id_: str, request: Request) -> dict:
    """Gera as versões de novo com o mesmo arquivo (ex.: a IA foi ligada depois, ou a Leitura Fácil falhou)."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado["estado"] == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    descricoes = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else None
    if _rodar(id_, ENVIOS / estado["envio"], estado.get("perfil"), descricoes, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


@app.post("/api/materiais/{id_}/aprovar")
def aprovar(id_: str, request: Request) -> dict:
    """Aprovação do professor: publica o material para a turma."""
    pasta = _do_professor(id_, exigir(request, "professor"))
    if _ler(pasta, "estado.json")["estado"] in ("processando", "falhou") or not (pasta / "revisao.json").exists():
        raise HTTPException(409, "Este material ainda não está pronto. Espere a produção terminar (ou gere de novo).")
    revisao = _ler(pasta, "revisao.json")
    if not revisao["pode_publicar"]:
        raise HTTPException(409, {"erro": "Há pendências que bloqueiam a publicação.", "bloqueios": revisao["bloqueios"]})
    estado = _ler(pasta, "estado.json")
    estado.update(estado="publicado", publicado=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    _gravar(pasta, "estado.json", estado)
    return _detalhe(id_, pasta)


@app.get("/api/previa/{id_}/{caminho:path}")
def previa(id_: str, caminho: str, request: Request) -> FileResponse:
    """Para o professor dono revisar qualquer versão, publicada ou não."""
    return _servir(_do_professor(id_, exigir(request, "professor")), caminho)


# ---------- feedbacks dos alunos (professor) ----------

@app.get("/api/feedbacks")
def feedbacks(request: Request) -> list[dict]:
    """Para cada material do professor: média, quantos avaliaram e a lista (apelido, estrelas, sugestão)."""
    prof = exigir(request, "professor")
    saida = []
    for id_, pasta in _todos_materiais():
        estado = _ler(pasta, "estado.json")
        if estado.get("professor_id") != prof["id"]:
            continue
        lista = contas.avaliacoes_do_material(id_)
        notas = [a["estrelas"] for a in lista if a["estrelas"]]
        saida.append({"id": id_, "titulo": _resumo(id_, pasta)["titulo"], "turma": estado.get("turma_nome"),
                      "estado": estado["estado"], "publicado": estado.get("publicado"),
                      "media": round(sum(notas) / len(notas), 1) if notas else None,
                      "total": len(lista), "avaliacoes": lista, "aberturas": contas.aberturas_do_material(id_),
                      # P9.4 (06/12): média abaixo de 3 estrelas avisa o professor
                      "alerta": bool(notas) and sum(notas) / len(notas) < 3})
    return sorted(saida, key=lambda m: m.get("publicado") or "", reverse=True)


# ---------- painel da escola (só leitura) ----------

def _resumo_acessibilidade(materiais: list[dict]) -> dict:
    """V8 (06/12): como andam os materiais da escola no raio-x da PRISMA. Só materiais e turmas, nunca alunos."""
    from collections import Counter, defaultdict
    com_nota = [m for m in materiais if isinstance(m.get("nota"), (int, float))]
    por_mes, por_turma = defaultdict(list), defaultdict(list)
    for m in com_nota:
        por_mes[(m.get("criado") or "")[:7]].append(m["nota"])
        por_turma[m.get("turma") or "sem turma"].append(m["nota"])
    media = lambda xs: round(sum(xs) / len(xs)) if xs else None  # noqa: E731
    problemas = Counter(p for m in com_nota for p in m["problemas"])
    return {"materiais": len(materiais), "com_nota": len(com_nota), "media": media([m["nota"] for m in com_nota]),
            "acima_de_90": sum(1 for m in com_nota if m["nota"] >= 90),
            "por_mes": [{"mes": k, "media": media(v), "materiais": len(v)} for k, v in sorted(por_mes.items()) if k],
            "por_turma": [{"turma": k, "media": media(v), "materiais": len(v)} for k, v in sorted(por_turma.items())],
            "problemas": [{"titulo": k, "materiais": n} for k, n in problemas.most_common(5)],
            "explicacao": "A nota é a do raio-x da PRISMA na versão Padrão de cada material (0 a 100). Não mede o "
                          "conteúdo nem o professor: mede barreiras de acesso, como letra, contraste e imagem sem descrição."}


@app.get("/api/escola")
def painel_escola(request: Request) -> dict:
    escola = exigir(request, "escola")
    dados = contas.resumo_da_escola(escola["id"])
    nomes = {p["id"]: p["nome"] for p in dados["professores"]}
    materiais = []
    for id_, pasta in _todos_materiais():
        estado = _ler(pasta, "estado.json")
        if estado.get("professor_id") not in nomes:
            continue
        rev = _ler(pasta, "revisao.json") if (pasta / "revisao.json").exists() else {}
        materiais.append({"titulo": _resumo(id_, pasta)["titulo"], "professor": nomes[estado["professor_id"]],
                          "turma": estado.get("turma_nome"), "estado": estado["estado"],
                          "criado": estado.get("criado"), "publicado": estado.get("publicado"),
                          "nota": rev.get("nota_raiox"), "problemas": rev.get("problemas_raiox") or []})
    dados["materiais"] = sorted(materiais, key=lambda m: m.get("criado") or "", reverse=True)
    dados["acessibilidade"] = _resumo_acessibilidade(dados["materiais"])
    dados["escola"] = escola["nome"]
    return dados


# ---------- biblioteca (aluno e família) ----------

def _hash_ajustes(u: dict) -> str:
    """"Do meu jeito" já abre com os ajustes que o perfil do aluno sugere (ele muda quando quiser)."""
    a = pipeline.ajustes_do_perfil({"necessidades": u.get("necessidades", []), "preferencias": u.get("preferencias", [])})
    return "#ajustes=" + ",".join(a) if a else ""


def _recomendadas(u: dict) -> set[str]:
    return set(pipeline.versoes_do_perfil({"necessidades": u.get("necessidades", []),
                                           "preferencias": u.get("preferencias", [])})) - {"universal"}


@app.post("/api/materiais/{id_}/gabarito-arquivo")
async def gabarito_em_arquivo(id_: str, request: Request, arquivo: UploadFile):
    """Gabarito em ARQUIVO À PARTE (07/12): o professor envia o PDF (ou foto, texto) do gabarito e a PRISMA preenche
    as respostas, que ele confere na caixa "Respostas, gabarito e estudo" antes de aprovar."""
    from . import atividade
    pasta = _do_professor(id_, exigir(request, "professor"))
    estado = _ler(pasta, "estado.json")
    if estado.get("estado") == "publicado":
        raise HTTPException(409, "Material já publicado. Envie de novo para alterar.")
    conteudo = await arquivo.read(15 * 1024 * 1024 + 1)     # não lê o arquivo inteiro se ele passar do limite
    if len(conteudo) > 15 * 1024 * 1024:
        raise HTTPException(413, "O arquivo do gabarito passou de 15 MB.")
    sufixo = Path(arquivo.filename or "gabarito.pdf").suffix.lower() or ".pdf"
    if sufixo not in EXTENSOES - EXT_MIDIA:
        raise HTTPException(415, "O gabarito pode ser PDF, PowerPoint, foto ou texto.")
    with tempfile.TemporaryDirectory() as tmp:
        caminho = Path(tmp) / f"gabarito{sufixo}"
        caminho.write_bytes(conteudo)
        _conferir_arquivo(caminho, onde="gabarito")
        try:
            doc = leitores.ler(caminho, Path(tmp) / "trabalho", ia=ia.obter_provedor())
        except ValueError as erro:
            raise HTTPException(422, str(erro))
    respostas = atividade.ler_gabarito_arquivo(doc)
    if not respostas:
        raise HTTPException(422, "Não achei respostas numeradas (01, 02, 03…) nesse arquivo. Escreva o gabarito na caixa.")
    perfil = dict(estado.get("perfil") or {})
    perfil["gabarito_arquivo"] = {str(k): v for k, v in respostas.items()}
    estado["perfil"] = perfil
    _gravar(pasta, "estado.json", estado)
    descricoes = _ler(pasta, "descricoes.json") if (pasta / "descricoes.json").exists() else None
    if _rodar(id_, ENVIOS / estado["envio"], perfil, descricoes, request, prof_id(request)) is None:
        return {"id": id_, "processando": True, **_resumo(id_, pasta)}
    return _detalhe(id_, pasta)


def _gabarito_liberado(pasta) -> bool:
    """O gabarito (página e PDF) só chega a alunos e famílias se o professor liberou (06/12)."""
    try:
        return bool(((_ler(pasta, "revisao.json").get("gabarito") or {}).get("alunos_veem_pdf")))
    except Exception:
        return False


def _guia_familia(pasta) -> str:
    try:
        return ((_ler(pasta, "revisao.json").get("guia_familia") or {}).get("texto") or "").strip()
    except Exception:          # material antigo, sem guia
        return ""


@app.get("/api/biblioteca")
def biblioteca(request: Request) -> list[dict]:
    """Só o que foi publicado para a turma de quem está logado.
    O aluno não vê o que a família tirou do painel dele; a família vê esses itens marcados como "oculto"
    (para poder devolver). Para o aluno, cada item traz a avaliação que ele já deu."""
    u = exigir(request, "aluno", "familia")
    recomendadas = _recomendadas(u)
    ocultos = contas.ocultos_do_aluno(u["aluno_id"])
    avaliacoes = contas.avaliacoes_do_aluno(u["aluno_id"]) if u["perfil"] == "aluno" else {}
    saida = []
    for id_, pasta in _todos_materiais():
        estado = _ler(pasta, "estado.json")
        if estado["estado"] != "publicado" or estado.get("turma_id") != u["turma_id"]:
            continue
        if id_ in ocultos and u["perfil"] == "aluno":
            continue
        item = _resumo(id_, pasta)
        saida.append({
            "id": id_, "material": item["material"], "titulo": item["titulo"], "publicado": estado.get("publicado"),
            "oculto": id_ in ocultos,
            "destaque": _ler(pasta, "revisao.json").get("destaque", "") if (pasta / "revisao.json").exists() else "",
            **({"avaliacao": avaliacoes.get(id_)} if u["perfil"] == "aluno" else {}),
            **({"guia_familia": _guia_familia(pasta)} if u["perfil"] == "familia" else {}),
            "versoes": {n: {"url": f"/api/biblioteca/{id_}/{v['arquivo']}" + (_hash_ajustes(u) if n == "combinada" else ""),
                            "rotulo": v["rotulo"], "recomendada": n in recomendadas or (n == "combinada" and bool(_hash_ajustes(u)))}
                        for n, v in item["versoes"].items() if v["status"] == "gerada" and n != "braille"
                        and (n != "gabarito" or _gabarito_liberado(pasta))},
        })
    return sorted(saida, key=lambda i: i.get("publicado") or "", reverse=True)


def _publicado_da_turma(id_: str, u: dict) -> Path:
    pasta = _pasta(id_)
    estado = _ler(pasta, "estado.json")
    if estado["estado"] != "publicado" or estado.get("turma_id") != u.get("turma_id"):
        raise HTTPException(404, "Material não encontrado.")
    return pasta


class Avaliacao(BaseModel):
    estrelas: int | None = None
    sugestao: str = ""
    pular: bool = False


@app.post("/api/biblioteca/{id_}/avaliacao")
def avaliar(id_: str, corpo: Avaliacao, request: Request) -> dict:
    """Só o aluno avalia. Estrelas (1 a 5) e sugestão (até 150 palavras) são opcionais; dá para pular."""
    u = exigir(request, "aluno")
    _publicado_da_turma(id_, u)
    return contas.avaliar(u["aluno_id"], id_, corpo.estrelas, corpo.sugestao, corpo.pular)


class Ocultar(BaseModel):
    ocultar: bool = True


@app.post("/api/biblioteca/{id_}/ocultar")
def ocultar(id_: str, corpo: Ocultar, request: Request) -> dict:
    """A família tira (ou devolve) um material do painel do próprio aluno. A turma continua vendo."""
    u = exigir(request, "familia")
    _publicado_da_turma(id_, u)
    contas.ocultar(u["aluno_id"], id_, corpo.ocultar)
    return {"ok": True, "oculto": corpo.ocultar}


@app.get("/api/biblioteca/{id_}/{caminho:path}")
def arquivo_publicado(id_: str, caminho: str, request: Request) -> FileResponse:
    u = exigir(request)
    pasta = _pasta(id_)
    estado = _ler(pasta, "estado.json")
    dono = u["perfil"] == "professor" and estado.get("professor_id") == u["id"]
    da_turma = u["perfil"] in ("aluno", "familia") and estado.get("turma_id") == u.get("turma_id")
    if estado["estado"] != "publicado" or not (dono or da_turma):
        raise HTTPException(404, "Material não encontrado.")   # rascunho e outra turma não vazam
    if da_turma and caminho.split("?")[0].startswith("gabarito.") and not _gabarito_liberado(pasta):
        raise HTTPException(404, "Material não encontrado.")   # gabarito só com a liberação do professor
    if u["perfil"] == "aluno" and caminho.endswith(".html") and "/" not in caminho:
        try:
            contas.registrar_abertura(u["aluno_id"], id_, caminho[:-5])
        except Exception:                      # contar não pode impedir o aluno de abrir
            pass
    return _servir(pasta, caminho)


# ---------- administração (só no próprio computador, ou com PRISMA_ADMIN_SENHA) ----------

ADMIN_ERROS_POR_IP = 8           # senha de administração errada, por endereço, em 15 minutos
ADMIN_ERROS_NO_TOTAL = 40        # somando todos os endereços (quem troca de endereço a cada tentativa também para)


def _admin(request: Request) -> None:
    """Administração: livre no computador que roda a PRISMA; de fora, só com PRISMA_ADMIN_SENHA, com limite de
    tentativas (S1 da varredura de 05/11, aberto até 10/12: aceitava chutes sem fim)."""
    from . import admin
    if _do_proprio_computador(request):
        return
    senha = request.headers.get("x-prisma-admin")
    if senha and admin.senha_curta():
        raise HTTPException(403, f"A senha de administração deste site é curta demais. Troque PRISMA_ADMIN_SENHA por "
                                 f"uma de pelo menos {admin.SENHA_MINIMA} caracteres.")
    if senha:
        espera = "Muitas tentativas erradas na senha de administração. Espere 15 minutos."
        contas.conferir_limite(f"admin:{_ip(request)}", ADMIN_ERROS_POR_IP, 900, espera)
        contas.conferir_limite("admin:todos", ADMIN_ERROS_NO_TOTAL, 900, espera)
    if not admin.autorizado(False, senha):
        if senha:
            contas.anotar(f"admin:{_ip(request)}")
            contas.anotar("admin:todos")
        raise HTTPException(403, "A administração só abre no computador que roda a PRISMA (ou com a senha de administração).")


@app.get("/docs", include_in_schema=False)
def documentacao(request: Request):
    """A lista interativa das rotas, só no computador do time (10/12)."""
    if not _do_proprio_computador(request):
        raise HTTPException(404, "Não encontrado.")
    from fastapi.openapi.docs import get_swagger_ui_html
    return get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)


@app.get("/openapi.json", include_in_schema=False)
def esquema_da_api(request: Request) -> dict:
    if not _do_proprio_computador(request):
        raise HTTPException(404, "Não encontrado.")
    from fastapi.openapi.utils import get_openapi
    return get_openapi(title=app.title, version=app.version, routes=app.routes)


class EscolhaIA(BaseModel):
    tarefas: dict[str, dict] = {}      # {"texto": {"servico": "groq", "modelo": "..."}, "imagem": {...}, "audio": {...}}
    chaves: dict[str, str] = {}        # {"groq": "gsk_..."}: só as que mudaram
    reserva: str | None = None         # IA reserva quando a principal falha ("" desliga)
    modelos_reserva: str | None = None # Gemini: modelos tentados quando o principal está ocupado ("a,b,c")


class PedidoModelos(BaseModel):
    servico: str
    chave: str = ""


class Zerar(BaseModel):
    confirmar: str
    motivo: str = ""
    limpar_cache: bool = False


class NovosPilotos(BaseModel):
    quantidade: int = 1
    descricao: str = ""
    dias: int = 60
    contas_por_codigo: int = 1


@app.get("/api/admin/estado")
def admin_estado(request: Request) -> dict:
    _admin(request)
    from . import admin
    atual = admin.resumo_atual(SAIDA)
    return {"ia": admin.estado_ia(), "dados": atual, "arquivos": admin.arquivos(), "pilotos": contas.listar_pilotos(),
            "na_vercel": NA_VERCEL}


@app.get("/api/admin/copias")
def admin_copias(request: Request) -> dict:
    _admin(request)
    from . import copia
    return {"copias": copia.listar(), "pasta": str(copia.pasta_copias()),
            "fora_do_computador": bool(os.environ.get("PRISMA_COPIA_PASTA"))}


@app.post("/api/admin/copias")
def admin_fazer_copia(request: Request) -> dict:
    _admin(request)
    from . import copia
    if NA_VERCEL:
        raise HTTPException(409, "Na Vercel, os dados já ficam guardados no Postgres. Faça a cópia no computador do time.")
    arq = copia.fazer("manual")
    return {"feita": arq.name, "copias": copia.listar()}


@app.get("/api/admin/copias/{nome}")
def admin_baixar_copia(nome: str, request: Request):
    _admin(request)
    from . import copia
    arq = copia.caminho(nome)
    if not arq:
        raise HTTPException(404, "Cópia não encontrada.")
    return FileResponse(arq, filename=arq.name, media_type="application/zip")


@app.post("/api/admin/copias/restaurar")
def admin_restaurar(arquivo: UploadFile, request: Request) -> dict:
    """Volta os dados de uma cópia. O que existia antes vira outra cópia (dá para desfazer)."""
    _admin(request)
    from . import copia
    import tempfile as _tmp
    with _tmp.TemporaryDirectory() as d:
        destino = Path(d) / "copia.zip"
        with destino.open("wb") as f:
            shutil.copyfileobj(arquivo.file, f)
        try:
            antes = copia.restaurar(destino)
        except (ValueError, OSError) as erro:
            raise HTTPException(422, str(erro))
        except Exception:
            raise HTTPException(422, "Este arquivo não é uma cópia da PRISMA que eu consiga ler.")
    return {"restaurada": True, "copia_de_antes": antes.name, "copias": copia.listar()}


@app.get("/api/admin/erros")
def admin_erros(request: Request) -> dict:
    """Últimos problemas (o professor vê só o código; aqui está o detalhe)."""
    _admin(request)
    from . import diario_erros
    return {"erros": diario_erros.ultimos(40)}


@app.post("/api/admin/ia")
def admin_ia(corpo: EscolhaIA, request: Request) -> dict:
    _admin(request)
    from . import admin
    try:
        return admin.gravar_ia(corpo.tarefas, corpo.chaves, corpo.reserva, corpo.modelos_reserva)
    except PermissionError as erro:
        raise HTTPException(409, str(erro))
    except ValueError as erro:
        raise HTTPException(422, str(erro))


@app.post("/api/admin/ia/modelos")
def admin_modelos(corpo: PedidoModelos, request: Request) -> dict:
    _admin(request)
    if corpo.servico not in ia.CATALOGO:
        raise HTTPException(422, "Serviço desconhecido.")
    try:
        return {"modelos": ia.listar_modelos(corpo.servico, corpo.chave.strip())}
    except ia.ErroIA as erro:
        raise HTTPException(502, str(erro))


@app.post("/api/admin/ia/testar")
def admin_testar(request: Request) -> dict:
    _admin(request)
    from . import admin
    return admin.testar_ia()


@app.post("/api/admin/zerar")
def admin_zerar(corpo: Zerar, request: Request) -> dict:
    _admin(request)
    if corpo.confirmar.strip().upper() != "ZERAR":
        raise HTTPException(422, "Para zerar, escreva ZERAR no campo de confirmação.")
    from . import admin
    return admin.zerar(SAIDA, ENVIOS, corpo.motivo, corpo.limpar_cache)


@app.get("/api/admin/arquivo/{nome}")
def admin_arquivo(nome: str, request: Request) -> dict:
    _admin(request)
    from . import admin
    try:
        return admin.ver_arquivo(nome)
    except FileNotFoundError:
        raise HTTPException(404, "Arquivo não encontrado.")


def _zip_relatorio(professor_id: int):
    from fastapi.responses import Response as Resposta
    from . import relatorio
    with contas.conexao() as con:
        r = con.execute("SELECT id, nome, email FROM professores WHERE id = ?", (professor_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Professor não encontrado.")
    materiais = [(i, p) for i, p in _todos_materiais() if _ler(p, "estado.json").get("professor_id") == professor_id]
    d = relatorio.dados({"nome": r["nome"], "email": r["email"]}, materiais,
                        contas.avaliacoes_do_material, contas.aberturas_do_material)
    nome = re.sub(r"[^a-z0-9]+", "-", r["nome"].lower()).strip("-") or "professor"
    return Resposta(relatorio.zip_do_professor(d), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="prisma-relatorio-{nome}.zip"'})


@app.get("/api/relatorio.zip")
def meu_relatorio(request: Request):
    """O professor baixa tudo o que fez: página de resumo, planilha e as versões (05/11)."""
    return _zip_relatorio(exigir(request, "professor")["id"])


@app.get("/api/admin/professores")
def admin_professores(request: Request) -> dict:
    _admin(request)
    with contas.conexao() as con:
        profs = [dict(r) for r in con.execute("SELECT id, nome, email, plano FROM professores ORDER BY nome")]
    contagem: dict[int, int] = {}
    for _, p in _todos_materiais():
        pid = _ler(p, "estado.json").get("professor_id")
        contagem[pid] = contagem.get(pid, 0) + 1
    return {"professores": [{**p, "materiais": contagem.get(p["id"], 0)} for p in profs]}


@app.get("/api/admin/relatorio/{professor_id}.zip")
def admin_relatorio(professor_id: int, request: Request):
    """O time baixa o relatório de um professor para mandar a ele no fim do piloto."""
    _admin(request)
    return _zip_relatorio(professor_id)


@app.get("/api/admin/dados-piloto.csv")
def admin_dados_piloto(request: Request):
    """Uma linha por material: IA usada, versões abertas pelos alunos, estrelas e sugestões. Sem nome de aluno."""
    _admin(request)
    import csv
    import io
    with contas.conexao() as con:
        profs = {r["id"]: (r["email"], r["plano"] or "escola") for r in con.execute("SELECT id, email, plano FROM professores")}
    saida = io.StringIO()
    w = csv.writer(saida, delimiter=";")
    w.writerow(["material", "titulo", "professor", "plano", "turma", "ia", "estado", "criado", "versoes_geradas",
                "aberturas_por_versao", "avaliacoes", "media_estrelas", "sugestoes"])
    for id_, pasta in _todos_materiais():
        estado, revisao = _ler(pasta, "estado.json"), _ler(pasta, "revisao.json")
        lista = contas.avaliacoes_do_material(id_)
        notas = [a["estrelas"] for a in lista if a["estrelas"]]
        abre = contas.aberturas_do_material(id_)
        email, plano = profs.get(estado.get("professor_id"), ("", ""))
        w.writerow([id_, revisao.get("titulo") or revisao["material"], email, plano, estado.get("turma_nome", ""),
                    estado.get("ia", ""), estado["estado"], estado.get("criado", ""),
                    ", ".join(k for k, v in revisao["versoes"].items() if v["status"] == "gerada"),
                    ", ".join(f"{k}: {v['vezes']} ({v['alunos']} alunos)" for k, v in abre.items()),
                    len(lista), str(round(sum(notas) / len(notas), 1)).replace(".", ",") if notas else "",
                    " | ".join(a["sugestao"].replace("\n", " ") for a in lista if a.get("sugestao"))])
    from fastapi.responses import Response as Resposta
    return Resposta("\ufeff" + saida.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=prisma-dados-piloto.csv"})


@app.post("/api/admin/pilotos")
def admin_pilotos(corpo: NovosPilotos, request: Request) -> dict:
    _admin(request)
    codigos = contas.criar_codigos_piloto(corpo.quantidade, corpo.descricao, corpo.dias, corpo.contas_por_codigo)
    return {"codigos": codigos, "pilotos": contas.listar_pilotos()}


# Raio-x, selo e API de parceiros (04/11): as rotas "para fora" ficam em api_fora.py
from . import api_fora  # noqa: E402
# ---------- esqueci a senha (06/12) ----------
class PedidoRecuperacao(BaseModel):
    email: str


class Recuperar(BaseModel):
    email: str
    codigo: str
    senha: str


@app.post("/api/escola/recuperacao")
def recuperacao_pela_escola(corpo: PedidoRecuperacao, request: Request) -> dict:
    """A escola gera o código para um professor DELA (válido por 24 h, uso único)."""
    escola = exigir(request, "escola")
    return {"codigo": contas.criar_recuperacao(corpo.email, escola["id"], "escola"), "validade_horas": 24}


@app.post("/api/admin/recuperacao")
def recuperacao_pelo_time(corpo: PedidoRecuperacao, request: Request) -> dict:
    """O time gera o código para qualquer professor (quem não tem escola: planos Grátis, Professor+ e Piloto)."""
    _admin(request)
    return {"codigo": contas.criar_recuperacao(corpo.email, None, "admin"), "validade_horas": 24}


@app.post("/api/recuperar")
def recuperar(corpo: Recuperar, request: Request) -> dict:
    contas.redefinir_senha(corpo.email, corpo.codigo, corpo.senha, _ip(request))
    return {"ok": True}


# ---------- criar com a PRISMA e avaliador do professor (06/12) ----------
class PedidoCriacao(BaseModel):
    tipo: str                 # "material" ou "video"
    texto: str
    base_id: str | None = None   # "Criar a partir deste" (06/12): um material do próprio professor


def _texto_do_material(id_: str, prof: dict) -> str:
    """Texto visível da versão Padrão de um material do professor (para criar a partir dele)."""
    pasta = _do_professor(id_, prof)
    u = pasta / "universal.html"
    if not u.exists():
        raise HTTPException(409, "Este material ainda não tem a versão Padrão pronta.")
    h = u.read_text(encoding="utf-8")
    h = re.sub(r"<(script|style|nav|footer|aside)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()


class CriarComPedido(BaseModel):
    tipo: str
    pedido: dict
    turma_id: int


def _ia_ou_aviso():
    provedor = ia.obter_provedor()
    if not provedor:
        raise HTTPException(503, "Para criar com a PRISMA, escolha a IA na página Administração.")
    return provedor


@app.post("/api/criar/pedido")
def criar_pedido(corpo: PedidoCriacao, request: Request) -> dict:
    """Passo 1: o pedido do professor volta completo, com o que a PRISMA supôs e o que ela não faz."""
    prof = exigir(request, "professor")
    if corpo.tipo not in criacao.LIMITES or len(corpo.texto.strip()) < 10:
        raise HTTPException(422, "Escreva o pedido com pelo menos uma frase.")
    base = _texto_do_material(corpo.base_id, prof) if corpo.base_id else ""
    _limitar_envios(prof["id"])
    try:
        return criacao.melhorar_pedido(_ia_ou_aviso(), corpo.tipo, corpo.texto, base)
    except ia.ErroIA as erro:
        raise HTTPException(503, diario_erros.para_pessoa("criar_pedido", erro))


@app.post("/api/criar/gerar", status_code=201)
def criar_gerar(corpo: CriarComPedido, request: Request) -> dict:
    """Passo 2 (depois do professor confirmar o pedido): gera, confere com o raio-x e cria o rascunho."""
    prof = exigir(request, "professor")
    if corpo.tipo not in criacao.LIMITES:
        raise HTTPException(422, "Tipo desconhecido.")
    perfil_turma = contas.perfil_da_turma(prof["id"], corpo.turma_id)
    _limitar_plano(prof["id"])
    _limitar_envios(prof["id"])
    provedor = _ia_ou_aviso()
    try:
        if corpo.tipo == "video":
            roteiro = criacao.roteiro(provedor, corpo.pedido)
            spec = criacao.roteiro_como_material(roteiro)
            pdf, descricoes = criacao.material_pdf(spec)
            conferencia = criacao.conferir_pdf(pdf, descricoes)
            conferencia["libras_avisos"] = roteiro.get("libras_avisos") or []
            conferencia["cena_avisos"] = roteiro.get("cena_avisos") or []
            extra = {"video": roteiro}
        else:
            feito = criacao.criar_material(provedor, corpo.pedido)
            pdf, descricoes, conferencia, spec = feito["pdf"], feito["descricoes"], feito["conferencia"], feito["spec"]
            conferencia["tentativas"] = feito["historico"]
            extra = {"gabarito_criacao": criacao.gabarito_da_spec(spec)}   # a IA propõe; o professor confere no painel
    except (ia.ErroIA, ValueError) as erro:
        raise HTTPException(503, diario_erros.para_pessoa("criar_gerar", erro))
    perfil_final = {"necessidades": perfil_turma["necessidades"], "preferencias": perfil_turma["preferencias"],
                    "conceitos": [str(c) for c in (corpo.pedido.get("conceitos") or [])][:8],
                    "criado_pela_prisma": {"tipo": corpo.tipo, "pedido": corpo.pedido, "conferencia": conferencia}, **extra}
    nome = re.sub(r"[^\w -]+", "", str(spec.get("titulo") or "material"))[:60].strip() or "material"
    material = criar_material(prof["id"], corpo.turma_id, perfil_turma, perfil_final, f"{nome}.pdf", io.BytesIO(pdf), request)
    return {"material": material, "conferencia": conferencia}


@app.post("/api/professor/avaliar")
def professor_avaliar(request: Request, arquivo: UploadFile, pedagogica: bool = Form(True)) -> dict:
    """O raio-x de material para o professor (sem limite por dia), com nível de leitura, conferência pedagógica,
    a nota da versão que a PRISMA gera ("consertar com um clique") e o histórico do mesmo material."""
    prof = exigir(request, "professor")
    nome = Path(arquivo.filename or "material").name
    ext = Path(nome).suffix.lower()
    if ext not in (EXT_PDF | EXT_PPT | EXT_TEXTO):
        raise HTTPException(415, "O avaliador aceita PDF, PowerPoint e texto.")
    conteudo = arquivo.file.read(LIMITE_BYTES + 1)
    if len(conteudo) > LIMITE_BYTES:
        raise HTTPException(413, f"Arquivo maior que {LIMITE_BYTES // (1024 * 1024)} MB.")
    if pedagogica:
        _limitar_envios(prof["id"])           # a conferência pedagógica usa a IA (item 4, 10/12)
    with tempfile.TemporaryDirectory() as tmp:
        caminho = Path(tmp) / re.sub(r"[^\w.-]+", "-", nome)
        caminho.write_bytes(conteudo)
        _conferir_arquivo(caminho, LIMITE_BYTES, "avaliador do professor")
        try:
            provedor = ia.obter_provedor() if pedagogica else None
            r = criacao.avaliar(caminho, provedor)
            if pedagogica and provedor is None:
                r["pedagogica_erro"] = "nenhuma IA escolhida na Administração"
        except Exception as erro:
            raise HTTPException(422, diario_erros.para_pessoa("avaliar", erro))
    falhas = [i["titulo"] for i in r["raiox"]["itens"] if not i["ok"] and not i.get("nao_se_aplica")]
    r["historico"] = criacao.registrar_historico(Path(contas.BANCO).parent, prof["id"], nome, conteudo, r["raiox"]["nota"],
                                                 (r.get("depois") or {}).get("nota"), falhas)
    r["comparacao"] = criacao.comparar_com_anterior(r["historico"])
    return r


app.include_router(api_fora.rotas)

# O mesmo servidor entrega o site: um endereço só, sem problema de CORS nem de cookie.
if SITE.exists():
    app.mount("/", StaticFiles(directory=SITE, html=True), name="site")


if __name__ == "__main__":
    import uvicorn
    # 0.0.0.0: outro aparelho no mesmo Wi-Fi também abre (http://IP-do-computador:8000). O Windows pode
    # perguntar sobre o firewall na primeira vez: "Permitir". PRISMA_HOST=127.0.0.1 deixa só neste computador.
    uvicorn.run(app, host=os.environ.get("PRISMA_HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8000")),
                # na nuvem, o proxy do serviço (Railway) traz o IP de quem acessa: PRISMA_PROXY_CONFIAVEL=*
                proxy_headers=True, forwarded_allow_ips=os.environ.get("PRISMA_PROXY_CONFIAVEL", "127.0.0.1"))

