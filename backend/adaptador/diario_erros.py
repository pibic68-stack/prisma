"""Guarda o erro completo (com o caminho no código) quando algo dá errado na produção de um material.

Para o professor aparece uma frase curta; para o time fica o detalhe em backend/dados/erros.log (ou na pasta
PRISMA_DADOS), para descobrir a causa sem precisar repetir o erro. O arquivo nunca guarda o conteúdo do material.
"""
from __future__ import annotations

import os
import traceback
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = (Path(os.environ["PRISMA_DADOS"]) if os.environ.get("PRISMA_DADOS") else RAIZ / "dados") / "erros.log"


def registrar(onde: str, erro: BaseException) -> str:
    """Escreve o erro no diário e devolve uma frase curta com o tipo e a mensagem (para o time)."""
    return _gravar(onde, erro)[0]


def para_pessoa(onde: str, erro: BaseException) -> str:
    """Grava o erro completo e devolve só um código curto ("código E4F2A1") para mostrar a quem usa (05/11).
    O detalhe técnico ("IA ocupada, erro 503") tira a confiança de quem usa; o time acha tudo pelo código no diário
    (página Administração, "Últimos problemas")."""
    return f"código {_gravar(onde, erro)[1]}"


def _gravar(onde: str, erro: BaseException) -> tuple[str, str]:
    import secrets
    resumo = f"{type(erro).__name__}: {erro}"[:300]
    ref = secrets.token_hex(3).upper()
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        with ARQUIVO.open("a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now():%d/%m/%Y %H:%M:%S}] [código {ref}] {onde}\n")
            f.write("".join(traceback.format_exception(type(erro), erro, erro.__traceback__)))
        # o diário não cresce sem fim: guarda só o fim
        if ARQUIVO.stat().st_size > 2_000_000:
            ARQUIVO.write_text(ARQUIVO.read_text(encoding="utf-8")[-1_000_000:], encoding="utf-8")
    except OSError:
        pass
    print(f"[erro {ref}] {onde}: {resumo}", flush=True)
    return resumo, ref


def ultimos(n: int = 30) -> list[dict]:
    """Os últimos erros do diário, do mais novo para o mais antigo: quando, código, onde e a última linha."""
    import re
    try:
        texto = ARQUIVO.read_text(encoding="utf-8")
    except OSError:
        return []
    saida = []
    for bloco in re.split(r"\n(?=\[\d{2}/\d{2}/\d{4} )", texto):
        m = re.match(r"\[([^\]]+)\] (?:\[código (\w+)\] )?(.*)", bloco.strip())
        if not m:
            continue
        linhas = [l for l in bloco.strip().splitlines() if l.strip()]
        saida.append({"quando": m.group(1), "codigo": m.group(2) or "", "onde": m.group(3)[:120],
                      "erro": linhas[-1][:300] if len(linhas) > 1 else ""})
    return saida[-n:][::-1]
