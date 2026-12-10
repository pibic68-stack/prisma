"""Administração da PRISMA: escolher a IA, zerar os dados (guardando uma cópia) e criar códigos de piloto.

Quem pode usar:
- quem está no próprio computador que roda a PRISMA (como a página Compartilhar);
- de fora (ex.: site na nuvem), só com a senha de administração (variável PRISMA_ADMIN_SENHA). Sem essa variável,
  a administração simplesmente não existe fora do computador.

Zerar NÃO apaga: tudo (contas, turmas, materiais, avaliações) vai para backend/arquivo/<data>/ com um resumo.
As respostas guardadas da IA (cache) ficam, para não gastar a cota de novo.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

from . import contas, ia

RAIZ = Path(__file__).resolve().parents[1]
_DADOS = Path(os.environ["PRISMA_DADOS"]) if os.environ.get("PRISMA_DADOS") else None
PASTA_ARQUIVO = (_DADOS or RAIZ) / "arquivo"
NA_VERCEL = bool(os.environ.get("VERCEL"))

def _png_teste() -> bytes:
    """Imagem de teste (24x24 px: metade azul, metade laranja), para conferir se a IA lê imagens."""
    import struct
    import zlib
    linhas = b"".join(b"\x00" + (bytes((31, 111, 178)) * 12 + bytes((255, 173, 96)) * 12) for _ in range(24))

    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", 24, 24, 8, 2, 0, 0, 0))
            + bloco(b"IDAT", zlib.compress(linhas)) + bloco(b"IEND", b""))


PNG_TESTE = _png_teste()


SENHA_MINIMA = 16                # a senha de administração abre tudo: precisa ser longa (10/12)


def senha_curta() -> bool:
    esperado = os.environ.get("PRISMA_ADMIN_SENHA", "")
    return bool(esperado) and len(esperado) < SENHA_MINIMA


def autorizado(do_computador: bool, senha: str | None) -> bool:
    if do_computador:
        return True
    esperado = os.environ.get("PRISMA_ADMIN_SENHA", "")
    return bool(esperado) and not senha_curta() and hmac.compare_digest((senha or "").encode(), esperado.encode())


# ---------- números e arquivo ----------

def resumo_atual(saida: Path) -> dict:
    with contas.conexao() as con:
        conta = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                 for t in ("escolas", "professores", "turmas", "alunos", "avaliacoes")}
        professores = [dict(r) for r in con.execute(
            "SELECT nome, email, plano, piloto, criado FROM professores ORDER BY criado")]
        escolas = [dict(r) for r in con.execute("SELECT nome, email, plano, periodo, criado FROM escolas ORDER BY criado")]
    for p in professores + escolas:
        p["criado"] = datetime.fromtimestamp(p["criado"]).strftime("%d/%m/%Y %H:%M")
    materiais = [p for p in saida.glob("*") if (p / "estado.json").exists()] if saida.exists() else []
    publicados = sum(1 for p in materiais if json.loads((p / "estado.json").read_text(encoding="utf-8")).get("estado") == "publicado")
    return {**conta, "materiais": len(materiais), "publicados": publicados,
            "lista_professores": professores, "lista_escolas": escolas}


def arquivos() -> list[dict]:
    if not PASTA_ARQUIVO.exists():
        return []
    saida = []
    for pasta in sorted(PASTA_ARQUIVO.iterdir(), reverse=True):
        try:
            r = json.loads((pasta / "resumo.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        saida.append({"nome": pasta.name, **{k: r.get(k) for k in ("quando", "motivo", "escolas", "professores",
                                                                     "turmas", "alunos", "materiais", "avaliacoes")}})
    return saida


def ver_arquivo(nome: str) -> dict:
    pasta = PASTA_ARQUIVO / Path(nome).name
    try:
        return json.loads((pasta / "resumo.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise FileNotFoundError(nome) from None


def zerar(saida: Path, envios: Path, motivo: str = "", limpar_cache: bool = False) -> dict:
    """Guarda tudo em arquivo/<data>/ e recomeça do zero (com as contas de demonstração novas)."""
    from . import cache, demo
    quando = datetime.now()
    destino = PASTA_ARQUIVO / quando.strftime("%Y-%m-%d_%Hh%Mm%Ss")
    destino.mkdir(parents=True, exist_ok=True)
    resumo = {"quando": quando.strftime("%d/%m/%Y %H:%M"), "motivo": motivo[:200], **resumo_atual(saida)}
    (destino / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")

    def mover(origem: Path, nome: str) -> None:
        if origem.exists():
            shutil.move(str(origem), str(destino / nome))

    for sufixo in ("", "-wal", "-shm"):
        mover(Path(str(contas.BANCO) + sufixo), contas.BANCO.name + sufixo)
    mover(demo.ARQUIVO, "demo.json")
    if NA_VERCEL:                  # na nuvem o estado inteiro vai para o banco: guarda só o resumo e as contas
        shutil.rmtree(saida, ignore_errors=True)
        shutil.rmtree(envios, ignore_errors=True)
    else:
        mover(saida, "saida")
        mover(envios, "envios")
    if limpar_cache:
        shutil.rmtree(cache.PASTA, ignore_errors=True)
    saida.mkdir(parents=True, exist_ok=True)
    envios.mkdir(parents=True, exist_ok=True)
    demo.garantir()                # contas de demonstração novas (senhas novas, sem materiais)
    return {"ok": True, "arquivo": destino.name, "resumo": {k: v for k, v in resumo.items() if not k.startswith("lista_")}}


# ---------- IA ----------

def estado_ia() -> dict:
    catalogo = {k: {c: v for c, v in i.items() if c != "chave"} | {"variavel_chave": i["chave"]}
                for k, i in ia.CATALOGO.items()}
    return {**ia.descricao_config(), "catalogo": catalogo, "pode_gravar": not NA_VERCEL}


def gravar_ia(escolhas: dict, chaves: dict, reserva: str | None = None, modelos_reserva: str | None = None) -> dict:
    """escolhas = {"texto": {"servico", "modelo"}, "imagem": {...}, "audio": {...}}; chaves = {"groq": "..."}."""
    if NA_VERCEL:
        raise PermissionError("No site da nuvem, a IA é escolhida nas variáveis de ambiente do projeto (veja docs/ia).")
    valores: dict[str, str] = {}
    for servico, chave in (chaves or {}).items():
        if servico in ia.CATALOGO and ia.CATALOGO[servico]["chave"] and chave and chave.strip():
            valores[ia.CATALOGO[servico]["chave"]] = chave.strip()
    for tarefa in ia.TAREFAS:
        e = (escolhas or {}).get(tarefa) or {}
        servico = (e.get("servico") or "").strip().lower()
        if servico and servico not in ia.CATALOGO:
            raise ValueError(f"Serviço desconhecido: {servico}")
        variavel = "PRISMA_IA" if tarefa == "texto" else f"PRISMA_IA_{tarefa.upper()}"
        valores[variavel] = servico
        if servico:
            sufixo = "" if tarefa == "texto" else "_" + tarefa.upper()
            valores[f"PRISMA_{servico.upper()}_MODELO{sufixo}"] = (e.get("modelo") or "").strip()
    if modelos_reserva is not None:
        lista = [m.strip() for m in re.split(r"[,\s]+", modelos_reserva) if m.strip()]
        valores["PRISMA_IA_RESERVA"] = ",".join(lista)
    if reserva is not None:
        reserva = reserva.strip().lower()
        if reserva and reserva not in ia.CATALOGO:
            raise ValueError(f"Serviço desconhecido: {reserva}")
        valores["PRISMA_IA_SEGUNDA"] = reserva
    ia.salvar_config(valores)
    return estado_ia()


def testar_ia(com_imagem: bool = True) -> dict:
    """Um pedido curto de Leitura Fácil (e de imagem): mostra se cada parte está respondendo, e em quanto tempo."""
    try:
        provedor = ia.obter_provedor()
    except RuntimeError as erro:
        return {"ok": False, "erro": str(erro)}
    if not provedor:
        return {"ok": False, "erro": "Nenhuma IA escolhida."}
    resultado = {"ok": True, "partes": []}
    inicio = time.time()
    try:
        textos, glossario, _ = ia.leitura_facil(
            _SemCache(provedor), ["A condensação ocorre quando o vapor de água, ao encontrar temperaturas mais baixas "
                                  "na atmosfera, transforma-se em pequenas gotas que formam as nuvens."], "lf2", 15,
            obrigatorios=[["condensação"]])
        resultado["partes"].append({"tarefa": "texto", "ok": True, "segundos": round(time.time() - inicio, 1),
                                    "amostra": textos[0][:200], "glossario": len(glossario),
                                    "conceito_mantido": "condensa" in textos[0].lower()})
    except ia.ErroIA as erro:
        resultado["ok"] = False
        resultado["partes"].append({"tarefa": "texto", "ok": False, "erro": str(erro)})
    if com_imagem and provedor.para("imagem") is not None:
        inicio = time.time()
        try:
            resposta = provedor.gerar("Responda em português, em uma frase curta.", "Quais cores aparecem nesta imagem?",
                                      (PNG_TESTE, "image/png"))
            resultado["partes"].append({"tarefa": "imagem", "ok": True, "segundos": round(time.time() - inicio, 1),
                                        "amostra": resposta[:200]})
        except ia.ErroIA as erro:
            resultado["ok"] = False
            resultado["partes"].append({"tarefa": "imagem", "ok": False, "erro": str(erro)})
    return resultado


class _SemCache:
    """Embrulha o provedor para o teste: muda a assinatura e assim nunca usa resposta guardada."""
    def __init__(self, p):
        self.p = p
        self.assinatura = f"teste-{time.time()}"

    def para(self, tarefa):
        return self

    def gerar(self, *a, **k):
        return self.p.gerar(*a, **k)
