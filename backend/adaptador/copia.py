"""Cópias de segurança (05/11): se o computador quebrar, o site cair ou uma atualização der errado, nada se perde.

O que entra na cópia: o banco (contas, turmas, alunos fictícios, estrelas), os materiais com as versões, os envios
originais, os raio-x guardados e os materiais dos parceiros. NÃO entra: chaves de IA (ficam no .env) nem o cache
da IA (está no Git).

Como funciona:
- **automática**: ao ligar a PRISMA e depois a cada 24 h, uma cópia .zip vai para `backend/copias/` (fica fora do
  Git). Guarda as 14 mais novas. Desligar: PRISMA_COPIA_AUTOMATICA=0.
- **fora do computador**: com PRISMA_COPIA_PASTA apontando para uma pasta do Google Drive, OneDrive ou Dropbox
  instalados no Windows, cada cópia também vai para lá, e o próprio programa de nuvem envia para a internet.
  É o jeito mais simples de ter cópia fora do computador, sem servidor nenhum.
- **na mão**: na página Administração, "Fazer cópia agora", "Baixar" e "Restaurar". Antes de restaurar, a PRISMA
  faz uma cópia do que existe agora (dá para voltar atrás).
- Na Vercel, quem guarda tudo é o Postgres (`estado_nuvem.py`); este módulo é para o computador do time.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
GUARDAR = 14


def pasta_copias() -> Path:
    return Path(os.environ.get("PRISMA_COPIAS") or (RAIZ / "copias"))


def _o_que_copiar() -> list[tuple[Path, str]]:
    """(pasta ou arquivo de origem, nome dentro do .zip)"""
    from . import api, contas
    base = api._DADOS or (RAIZ / "dados")
    return [(api.SAIDA, "saida"), (api.ENVIOS, "envios"), (base / "raio-x", "raio-x"),
            (base / "parceiros", "parceiros"), (contas.BANCO, "prisma.db")]


def fazer(motivo: str = "manual") -> Path:
    """Cria uma cópia .zip e devolve o caminho. O banco é copiado pela API de cópia do SQLite (consistente
    mesmo com a PRISMA ligada)."""
    destino = pasta_copias()
    destino.mkdir(parents=True, exist_ok=True)
    nome = f"prisma-{datetime.now():%Y-%m-%d_%H%M%S}-{motivo}.zip"
    arq = destino / nome
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(arq, "w", zipfile.ZIP_DEFLATED) as z:
        for origem, nome_zip in _o_que_copiar():
            if not origem.exists():
                continue
            if origem.suffix == ".db":
                copia_db = Path(tmp) / "prisma.db"
                # fechar de verdade: o "with" do sqlite3 só confirma, não fecha, e no Windows o arquivo ficava preso
                de, para = sqlite3.connect(origem), sqlite3.connect(copia_db)
                try:
                    de.backup(para)
                finally:
                    para.close()
                    de.close()
                z.write(copia_db, nome_zip)
                continue
            for f in origem.rglob("*"):
                if f.is_file() and not f.name.endswith(".tmp"):
                    z.write(f, f"{nome_zip}/{f.relative_to(origem).as_posix()}")
        z.writestr("LEIA-ME.txt", f"Cópia da PRISMA feita em {datetime.now():%d/%m/%Y %H:%M} ({motivo}).\n"
                                  "Para restaurar: página Administração, Cópias de segurança, Restaurar.\n")
    externa = os.environ.get("PRISMA_COPIA_PASTA", "").strip()
    if externa:
        try:
            Path(externa).mkdir(parents=True, exist_ok=True)
            shutil.copy2(arq, Path(externa) / nome)
            _limpar(Path(externa))
        except OSError:
            pass                                       # a pasta da nuvem pode estar fora do ar: a cópia local fica
    _limpar(destino)
    return arq


def _limpar(pasta: Path) -> None:
    copias = sorted(pasta.glob("prisma-*.zip"))
    for velha in copias[:-GUARDAR]:
        try:
            velha.unlink()
        except OSError:
            pass


def listar() -> list[dict]:
    pasta = pasta_copias()
    if not pasta.exists():
        return []
    return [{"nome": a.name, "tamanho_mb": round(a.stat().st_size / 1e6, 1),
             "quando": datetime.fromtimestamp(a.stat().st_mtime).strftime("%d/%m/%Y %H:%M")}
            for a in sorted(pasta.glob("prisma-*.zip"), reverse=True)]


def caminho(nome: str) -> Path | None:
    arq = (pasta_copias() / nome).resolve()
    if arq.parent != pasta_copias().resolve() or not arq.name.startswith("prisma-") or arq.suffix != ".zip" or not arq.exists():
        return None
    return arq


def restaurar(arquivo_zip: Path) -> Path:
    """Volta os dados de uma cópia. Antes, guarda o que existe agora (cópia "antes-de-restaurar")."""
    with zipfile.ZipFile(arquivo_zip) as z:
        nomes = z.namelist()
        if "prisma.db" not in nomes and not any(n.startswith("saida/") for n in nomes):
            raise ValueError("Este arquivo não parece uma cópia da PRISMA.")
        for n in nomes:                                # nada de caminho para fora das pastas
            # 10/12: no Windows, "saida/C:/Users/..." escapava da pasta (a letra de disco troca o começo do caminho)
            if n.startswith("/") or ":" in n or "\\" in n or ".." in n.split("/"):
                raise ValueError("Cópia com caminho estranho: não restaurei nada.")
        from . import inspecao
        problema = inspecao.problema_no_zip(z)        # zip-bomba: pequeno no envio, gigante ao abrir
        if problema:
            raise ValueError(f"Não restaurei esta cópia: {problema}")
        antes = fazer("antes-de-restaurar")
        alvos = {nome_zip: origem for origem, nome_zip in _o_que_copiar()}
        for nome_zip, origem in alvos.items():
            if nome_zip == "prisma.db":
                if "prisma.db" in nomes:
                    origem.parent.mkdir(parents=True, exist_ok=True)
                    with z.open("prisma.db") as de, open(origem, "wb") as para:
                        shutil.copyfileobj(de, para)
                continue
            if any(n.startswith(nome_zip + "/") for n in nomes):
                if origem.exists():
                    shutil.rmtree(origem)
                base = origem.resolve()
                for n in nomes:
                    if n.startswith(nome_zip + "/") and not n.endswith("/"):
                        destino = origem / n[len(nome_zip) + 1:]
                        if base not in destino.resolve().parents:      # segunda trava: o destino fica na pasta
                            raise ValueError("Cópia com caminho estranho: parei a restauração.")
                        destino.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(n) as de, open(destino, "wb") as para:
                            shutil.copyfileobj(de, para)
    return antes


_ligada = False


def automatica() -> None:
    """Uma cópia ao ligar e outra a cada 24 h, em segundo plano (só no computador do time)."""
    global _ligada
    import sys
    if _ligada or os.environ.get("PRISMA_COPIA_AUTOMATICA", "1").strip() == "0" or os.environ.get("VERCEL") \
            or "unittest" in sys.modules:             # os testes nunca fazem cópia de verdade
        return
    _ligada = True

    def laco():
        while True:
            try:
                fazer("automatica")
            except Exception as erro:                  # noqa: BLE001 (a cópia nunca derruba a PRISMA)
                from . import diario_erros
                diario_erros.registrar("cópia de segurança automática", erro)
            time.sleep(24 * 3600)
    threading.Thread(target=laco, name="prisma-copia", daemon=True).start()
