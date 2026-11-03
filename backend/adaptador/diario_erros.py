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
    """Escreve o erro no diário e devolve uma frase curta com o tipo e a mensagem (para o professor e o time)."""
    resumo = f"{type(erro).__name__}: {erro}"[:300]
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        with ARQUIVO.open("a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now():%d/%m/%Y %H:%M:%S}] {onde}\n")
            f.write("".join(traceback.format_exception(type(erro), erro, erro.__traceback__)))
        # o diário não cresce sem fim: guarda só o fim
        if ARQUIVO.stat().st_size > 2_000_000:
            ARQUIVO.write_text(ARQUIVO.read_text(encoding="utf-8")[-1_000_000:], encoding="utf-8")
    except OSError:
        pass
    print(f"[erro] {onde}: {resumo}", flush=True)
    return resumo
