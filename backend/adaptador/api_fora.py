"""Rotas "para fora" (04/11): a PRISMA ajudando outras plataformas, e não só a escola.

  Raio-x (grátis, sem conta, com limite por dia; é a vitrine):
    POST /api/raio-x/pagina     {"url": "..."}            → nota pelo Manual e o que corrigir
    POST /api/raio-x/material   arquivo (PDF, slides…)     → barreiras do material (sem IA)
    GET  /api/raio-x/{chave}                               → o último raio-x de um site (para conferir o selo)
    GET  /api/selo/{chave}.svg                             → o selo que o site pode exibir
  API de parceiros (chave criada na Administração; cabeçalho Authorization: Bearer prisma_…):
    POST /api/v1/materiais       arquivo + versoes          → começa a produção e devolve o id
    GET  /api/v1/materiais/{id}                             → situação, versões e pendências para revisão
    GET  /api/v1/materiais/{id}/{arquivo}                   → baixa uma versão
    POST /api/v1/raio-x          {"url": "..."}            → o mesmo raio-x, sem o limite por dia
  Administração (só no computador da PRISMA ou com a senha):
    GET/POST /api/admin/parceiros, POST /api/admin/parceiros/{id}/revogar

Princípio que não muda: o que a IA gera precisa de revisão humana (P10). Para o parceiro, a PRISMA devolve as
versões como RASCUNHO, com a lista do que revisar; quem publica é a plataforma do parceiro, com o professor dela.
"""
from __future__ import annotations

import json
import re
import secrets
import shutil
import tempfile
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from . import contas, raiox

rotas = APIRouter()

RAIOX_POR_DIA = 15                       # por endereço de internet, no raio-x grátis
LIMITE_MATERIAL_RAIOX = 15 * 1024 * 1024
VERSOES_PARCEIRO = {"universal", "combinada", "ampliada", "audio", "lf2", "lf1", "braille"}
ID_PARCEIRO = re.compile(r"^[0-9a-f]{16}$")
_pedidos: dict[str, deque] = defaultdict(deque)


def _api():
    from . import api                    # import tardio: api.py também importa este arquivo
    return api


def _base() -> Path:
    api = _api()
    return api._DADOS or (api.RAIZ / "dados")        # backend/dados fica fora do Git


def _pasta_raiox() -> Path:
    return _base() / "raio-x"


def _pasta_parceiros() -> Path:
    return _base() / "parceiros"


def _limitar(request: Request) -> None:
    ip = _api()._ip(request)
    agora, fila = time.time(), _pedidos[ip]
    while fila and fila[0] < agora - 86400:
        fila.popleft()
    if len(fila) >= RAIOX_POR_DIA:
        raise HTTPException(429, f"O raio-x grátis faz até {RAIOX_POR_DIA} análises por dia. Volte amanhã, "
                                 "ou fale com o time PRISMA para ter uma chave de parceiro.")
    fila.append(agora)


# ---------------------------------------------------------------- raio-x

class PedidoRaioX(BaseModel):
    url: str


def _raiox_de_url(url: str) -> dict:
    try:
        final, html = raiox.buscar(url)
    except raiox.ErroRaioX as erro:
        raise HTTPException(422, str(erro))
    resultado = raiox.analisar_html(html, final)
    resultado["chave"] = raiox.guardar(_pasta_raiox(), resultado)
    return resultado


@rotas.post("/api/raio-x/pagina")
def raiox_pagina(corpo: PedidoRaioX, request: Request) -> dict:
    _limitar(request)
    return _raiox_de_url(corpo.url)


@rotas.post("/api/raio-x/exemplo/{nome}")
def raiox_exemplo(nome: str, request: Request) -> dict:
    """Raio-x das páginas do "Cursinho Exemplo" (site de teste, 05/11): lidas direto do disco, sem rede."""
    if nome not in ("ruim", "boa"):
        raise HTTPException(404, "Exemplo não encontrado.")
    _limitar(request)
    arq = _api().SITE / "teste-plataforma" / f"{nome}.html"
    resultado = raiox.analisar_html(arq.read_text(encoding="utf-8"), f"exemplo: Cursinho Exemplo ({nome})")
    resultado["chave"] = None                          # exemplo não ganha selo guardado
    resultado["selo"] = False
    return resultado


def _raiox_de_arquivo(arquivo: UploadFile) -> dict:
    api = _api()
    nome = Path(arquivo.filename or "material").name
    ext = Path(nome).suffix.lower()
    if ext not in (api.EXT_PDF | api.EXT_PPT | api.EXT_TEXTO):
        raise HTTPException(415, "O raio-x de material aceita PDF, PowerPoint e texto. Vídeo e áudio: crie uma conta.")
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp) / nome
        tamanho = 0
        with destino.open("wb") as f:
            while bloco := arquivo.file.read(1024 * 1024):
                tamanho += len(bloco)
                if tamanho > LIMITE_MATERIAL_RAIOX:
                    raise HTTPException(413, "No raio-x grátis o arquivo vai até 15 MB.")
                f.write(bloco)
        from . import inspecao, leitores
        problema = inspecao.conferir(destino, LIMITE_MATERIAL_RAIOX, "raio-x de material")
        if problema:                                   # arquivo feito para travar: recusa antes de ler (10/12)
            raise HTTPException(422, problema)
        try:
            doc = leitores.ler(destino, Path(tmp) / "trabalho")
        except Exception:
            raise HTTPException(422, "Não consegui ler este arquivo. Ele abre normalmente no seu computador?")
        doc.origem = nome
        return raiox.analisar_documento(doc)


@rotas.post("/api/raio-x/material")
def raiox_material(arquivo: UploadFile, request: Request) -> dict:
    _limitar(request)
    return _raiox_de_arquivo(arquivo)


@rotas.get("/api/raio-x/{chave}")
def raiox_guardado(chave: str) -> dict:
    resumo = raiox.ler_guardado(_pasta_raiox(), chave)
    if not resumo:
        raise HTTPException(404, "Este site ainda não passou pelo raio-x.")
    return resumo


@rotas.get("/api/selo/{chave}.svg")
def selo(chave: str) -> Response:
    resumo = raiox.ler_guardado(_pasta_raiox(), chave)
    return Response(raiox.selo_svg(resumo), media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=3600"})


# ---------------------------------------------------------------- parceiros

def _parceiro(request: Request) -> dict:
    cab = request.headers.get("authorization", "")
    chave = cab[7:].strip() if cab.lower().startswith("bearer ") else ""
    parceiro = contas.parceiro_da_chave(chave)
    if not parceiro:
        raise HTTPException(401, "Chave de parceiro ausente ou inválida. Use o cabeçalho Authorization: Bearer prisma_…")
    return parceiro


def _usar(parceiro: dict, tipo: str) -> int:
    try:
        return contas.usar_parceiro(parceiro, tipo)
    except contas.ErroConta as erro:
        raise HTTPException(erro.status, erro.texto)


@rotas.post("/api/v1/raio-x")
def v1_raiox(corpo: PedidoRaioX, request: Request) -> dict:
    p = _parceiro(request)
    restam = _usar(p, "raio-x")
    return {**_raiox_de_url(corpo.url), "restam_no_mes": restam}


@rotas.post("/api/v1/materiais", status_code=202)
def v1_material(arquivo: UploadFile, request: Request, versoes: str = "universal,combinada,ampliada,audio") -> dict:
    p = _parceiro(request)
    api = _api()
    pedidas = [v.strip() for v in versoes.split(",") if v.strip()]
    if not pedidas or any(v not in VERSOES_PARCEIRO for v in pedidas):
        raise HTTPException(422, f"Versões aceitas: {', '.join(sorted(VERSOES_PARCEIRO))}.")
    nome = Path(arquivo.filename or "material").name
    if Path(nome).suffix.lower() not in api.EXTENSOES:
        raise HTTPException(415, "Formato não aceito. Use PDF, PowerPoint, texto, áudio ou vídeo.")
    id_ = secrets.token_hex(8)
    pasta = _pasta_parceiros() / id_
    pasta.mkdir(parents=True)
    original = pasta / "original" / nome
    original.parent.mkdir()
    tamanho = 0
    with original.open("wb") as f:                     # 10/12: o mesmo limite de tamanho do professor
        while bloco := arquivo.file.read(1024 * 1024):
            tamanho += len(bloco)
            if tamanho > api.LIMITE_BYTES:
                break
            f.write(bloco)
    from . import inspecao
    problema = (f"passa de {api.LIMITE_BYTES // (1024 * 1024)} MB" if tamanho > api.LIMITE_BYTES
                else inspecao.conferir(original, api.LIMITE_BYTES, f"parceiro {p['id']}"))
    if problema:                                       # recusado não gasta o limite do mês
        shutil.rmtree(pasta, ignore_errors=True)
        raise HTTPException(413 if tamanho > api.LIMITE_BYTES else 422, problema)
    try:
        restam = _usar(p, "material")
    except HTTPException:
        shutil.rmtree(pasta, ignore_errors=True)
        raise
    estado = {"id": id_, "parceiro_id": p["id"], "estado": "processando", "arquivo": nome, "versoes": pedidas,
              "criado": time.time(),
              # link de leitura (05/11): a plataforma mostra a versão ao aluno sem expor a chave secreta dela
              "acesso": secrets.token_urlsafe(18)}
    (pasta / "estado.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    # o perfil pede as versões; "universal" e "combinada" sempre saem
    mapa = {"ampliada": "baixa_visao", "audio": "audio", "lf2": "leitura_facil", "braille": "braille"}
    perfil = {"necessidades": [mapa[v] for v in pedidas if v in mapa], "preferencias": []}

    def trabalho():
        from . import ia, pipeline
        try:
            try:
                provedor = ia.obter_provedor()
            except RuntimeError:
                provedor = None
            r = pipeline.adaptar(original, perfil, pasta, provedor, nome_pasta="versoes")
            estado.update(estado="rascunho", resultado={
                "versoes": {k: {kk: vv for kk, vv in v.items() if kk in ("status", "arquivo", "motivo")}
                            for k, v in r["versoes"].items()},
                "aplicado": r.get("transformacoes_aplicadas", []),
                "revisar": r.get("pendencias_para_o_professor", []),
                "pode_publicar": r.get("pode_publicar", False)})
        except Exception as erro:                       # noqa: BLE001
            from . import diario_erros
            estado.update(estado="falhou", erro=diario_erros.registrar("parceiro", erro))
        (pasta / "estado.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")

    if api.NA_VERCEL:
        trabalho()                                       # sem tarefa de fundo na Vercel: responde no fim
    else:
        threading.Thread(target=trabalho, name=f"parceiro-{id_}", daemon=True).start()
    return {"id": id_, "estado": estado["estado"], "restam_no_mes": restam,
            "acompanhar": f"/api/v1/materiais/{id_}"}


def _material_do_parceiro(id_: str, request: Request) -> tuple[Path, dict]:
    p = _parceiro(request)
    if not ID_PARCEIRO.match(id_):
        raise HTTPException(404, "Material não encontrado.")
    pasta = _pasta_parceiros() / id_
    try:
        estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HTTPException(404, "Material não encontrado.")
    if estado.get("parceiro_id") != p["id"]:
        raise HTTPException(404, "Material não encontrado.")
    return pasta, estado


@rotas.get("/api/v1/materiais/{id_}")
def v1_situacao(id_: str, request: Request) -> dict:
    _, estado = _material_do_parceiro(id_, request)
    saida = {k: estado[k] for k in ("id", "estado", "arquivo", "criado") if k in estado}
    if estado.get("estado") == "rascunho":
        res = estado["resultado"]
        acesso = estado.get("acesso", "")
        saida["versoes"] = {k: ({**v, "baixar": f"/api/v1/materiais/{id_}/{v['arquivo']}",
                                 "abrir": f"/api/v1/abrir/{id_}/{acesso}/{v['arquivo']}"} if v.get("arquivo") else v)
                            for k, v in res["versoes"].items()}
        saida["revisar_antes_de_publicar"] = res["revisar"]
        saida["aplicado"] = res["aplicado"]
        saida["aviso"] = ("Rascunho: um professor precisa revisar o que a IA gerou (descrições de imagem, Leitura "
                          "Fácil) antes de mostrar aos alunos. Princípio P10 do Manual PRISMA.")
    if estado.get("estado") == "falhou":
        saida["erro"] = estado.get("erro", "")
    return saida


@rotas.get("/api/v1/materiais/{id_}/{caminho:path}")
def v1_arquivo(id_: str, caminho: str, request: Request) -> FileResponse:
    pasta, _ = _material_do_parceiro(id_, request)
    base = (pasta / "versoes").resolve()
    alvo = (base / caminho).resolve()
    if base not in alvo.parents or not alvo.is_file() or alvo.suffix.lower() not in (".html", ".txt", ".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(404, "Arquivo não encontrado.")
    return FileResponse(alvo)


@rotas.get("/api/v1/abrir/{id_}/{acesso}/{caminho:path}")
def v1_abrir(id_: str, acesso: str, caminho: str) -> FileResponse:
    """Link de leitura de uma versão (com as imagens), para a plataforma mostrar ao aluno ou num iframe.
    Quem tem o link vê só aquele material; a chave do parceiro nunca aparece."""
    if not ID_PARCEIRO.match(id_):
        raise HTTPException(404, "Material não encontrado.")
    pasta = _pasta_parceiros() / id_
    try:
        estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HTTPException(404, "Material não encontrado.")
    if not estado.get("acesso") or not secrets.compare_digest(estado["acesso"], acesso):
        raise HTTPException(404, "Material não encontrado.")
    base = (pasta / "versoes").resolve()
    alvo = (base / caminho).resolve()
    if base not in alvo.parents or not alvo.is_file() or alvo.suffix.lower() not in (".html", ".png", ".jpg", ".jpeg", ".webp", ".gif"):
        raise HTTPException(404, "Arquivo não encontrado.")
    return FileResponse(alvo)


# ---------------------------------------------------------------- administração dos parceiros

class NovoParceiro(BaseModel):
    nome: str
    limite_mes: int = 100


@rotas.get("/api/admin/parceiros")
def admin_parceiros(request: Request) -> dict:
    _api()._admin(request)
    return {"parceiros": contas.listar_parceiros()}


@rotas.post("/api/admin/parceiros", status_code=201)
def admin_novo_parceiro(corpo: NovoParceiro, request: Request) -> dict:
    _api()._admin(request)
    try:
        novo = contas.criar_parceiro(corpo.nome, corpo.limite_mes)
    except contas.ErroConta as erro:
        raise HTTPException(422, erro.texto)
    return {"novo": novo, "parceiros": contas.listar_parceiros()}


@rotas.post("/api/admin/parceiros/{parceiro_id}/revogar")
def admin_revogar(parceiro_id: int, request: Request) -> dict:
    _api()._admin(request)
    contas.revogar_parceiro(parceiro_id)
    return {"parceiros": contas.listar_parceiros()}
