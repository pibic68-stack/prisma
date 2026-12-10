"""Estado compartilhado na Vercel: todas as cópias do site enxergam as mesmas contas e materiais.

Por que existe: na Vercel cada pedido pode cair numa cópia diferente do servidor, cada uma com a sua pasta /tmp.
Sem isto, a pessoa entra (cópia A) e o painel pergunta "quem sou eu?" para a cópia B, que não conhece a
sessão: volta para a tela de entrada.

Como funciona (simples, feito para a demonstração):
- a pasta de dados inteira (banco SQLite, materiais, respostas da IA) vira um .tar.gz guardado num Postgres;
- antes de cada pedido, a cópia confere a versão guardada; se for mais nova que a dela, baixa e abre;
- depois de um pedido que mudou algum arquivo, ela sobe a pasta de novo com versão + 1.
Ligado só quando há DATABASE_URL (ou POSTGRES_URL): a Vercel cria essa variável ao ligar um Postgres (Neon)
em Storage. Sem ela, nada muda.
"""
from __future__ import annotations

import io
import os
import shutil
import tarfile
import threading
from contextlib import contextmanager
from pathlib import Path

_trava = threading.Lock()
_versao_local = -1
CHAVE_DA_TRAVA = 20261210          # número qualquer, fixo: todas as cópias usam a mesma trava
ESPERA_DA_TRAVA = 120              # segundos esperando outro pedido terminar antes de desistir


def url() -> str:
    return os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or ""


def ligado() -> bool:
    return bool(url()) or bool(os.environ.get("PRISMA_ESTADO_ARQUIVO"))


class _Postgres:
    def __init__(self, endereco: str):
        import psycopg
        self.con = psycopg.connect(endereco, autocommit=True, connect_timeout=10)
        self.con.execute("CREATE TABLE IF NOT EXISTS prisma_estado (id INTEGER PRIMARY KEY, versao BIGINT NOT NULL, "
                         "dados BYTEA NOT NULL)")

    def versao(self) -> int:
        r = self.con.execute("SELECT versao FROM prisma_estado WHERE id = 1").fetchone()
        return r[0] if r else 0

    def dados(self) -> tuple[int, bytes] | None:
        r = self.con.execute("SELECT versao, dados FROM prisma_estado WHERE id = 1").fetchone()
        return (r[0], bytes(r[1])) if r else None

    def guardar(self, dados: bytes, se_versao: int | None = None) -> int | None:
        if se_versao is not None:                  # só grava se ninguém gravou depois (senão devolve None)
            r = self.con.execute("UPDATE prisma_estado SET versao = versao + 1, dados = %s WHERE id = 1 AND versao = %s "
                                 "RETURNING versao", (dados, se_versao)).fetchone()
            return r[0] if r else None
        r = self.con.execute("INSERT INTO prisma_estado (id, versao, dados) VALUES (1, 1, %s) "
                             "ON CONFLICT (id) DO UPDATE SET versao = prisma_estado.versao + 1, dados = EXCLUDED.dados "
                             "RETURNING versao", (dados,)).fetchone()
        return r[0]

    @contextmanager
    def trava(self):
        """Um pedido que muda dados por vez, em todas as cópias do servidor (trava do próprio Postgres)."""
        self.con.execute(f"SET lock_timeout = '{ESPERA_DA_TRAVA}s'")
        self.con.execute("SELECT pg_advisory_lock(%s)", (CHAVE_DA_TRAVA,))
        try:
            yield
        finally:
            self.con.execute("SELECT pg_advisory_unlock(%s)", (CHAVE_DA_TRAVA,))


class _Arquivo:
    """Para os testes: o "banco" é um arquivo local."""
    def __init__(self, caminho: str):
        self.caminho = Path(caminho)
        self._trava = threading.Lock()

    @contextmanager
    def trava(self):
        if not self._trava.acquire(timeout=ESPERA_DA_TRAVA):
            raise TimeoutError("trava ocupada")
        try:
            yield
        finally:
            self._trava.release()

    def versao(self) -> int:
        d = self.dados()
        return d[0] if d else 0

    def dados(self) -> tuple[int, bytes] | None:
        if not self.caminho.exists():
            return None
        bruto = self.caminho.read_bytes()
        return int.from_bytes(bruto[:8], "big"), bruto[8:]

    def guardar(self, dados: bytes, se_versao: int | None = None) -> int | None:
        atual = self.versao()
        if se_versao is not None and atual != se_versao:
            return None
        v = atual + 1
        self.caminho.write_bytes(v.to_bytes(8, "big") + dados)
        return v


_armazem = None


def _abrir():
    global _armazem
    if _armazem is None:
        _armazem = _Arquivo(os.environ["PRISMA_ESTADO_ARQUIVO"]) if os.environ.get("PRISMA_ESTADO_ARQUIVO") \
            else _Postgres(url())
    return _armazem


def foto(pasta: Path) -> tuple:
    """Assinatura rápida da pasta (nome, tamanho, data de cada arquivo): diz se algo mudou."""
    itens = []
    for raiz, _, arquivos in os.walk(pasta):
        for a in arquivos:
            p = os.path.join(raiz, a)
            try:
                st = os.stat(p)
            except OSError:
                continue
            itens.append((p, st.st_size, st.st_mtime_ns))
    return tuple(sorted(itens))


def baixar(pasta: Path) -> None:
    """Se o estado guardado é mais novo que o desta cópia, troca a pasta pelo guardado."""
    global _versao_local
    with _trava:
        try:
            arm = _abrir()
            v = arm.versao()
            if v <= _versao_local:
                return
            d = arm.dados()
        except Exception as erro:              # banco fora do ar: segue com o que tem
            print(f"[estado] não consegui ler o estado guardado: {erro}", flush=True)
            return
        if not d:
            return
        versao, dados = d
        if pasta.exists():
            shutil.rmtree(pasta, ignore_errors=True)
        pasta.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as tar:
            tar.extractall(pasta, filter="data")
        _versao_local = versao


def subir(pasta: Path, so_se_ninguem_gravou: bool = False) -> bool:
    """Guarda a pasta inteira como a versão mais nova. Com so_se_ninguem_gravou, desiste se outra cópia gravou
    depois que esta baixou (devolve False, e a próxima vez esta cópia baixa de novo)."""
    global _versao_local
    with _trava:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=3) as tar:
            tar.add(pasta, arcname=".")
        try:
            nova = _abrir().guardar(buf.getvalue(), _versao_local if so_se_ninguem_gravou else None)
        except Exception as erro:
            print(f"[estado] não consegui guardar o estado: {erro}", flush=True)
            return False
        if nova is None:
            _versao_local = -1
            return False
        _versao_local = nova
        return True


METODOS_QUE_MUDAM = ("POST", "PUT", "PATCH", "DELETE")


def instalar(app, pasta: Path) -> None:
    """Liga a sincronização em volta de cada pedido do FastAPI.

    10/12 (item 9 da varredura): antes, dois pedidos ao mesmo tempo em cópias diferentes baixavam a mesma versão e o
    segundo a gravar apagava o que o primeiro fez (uma conta criada, um material aprovado). Agora:
    - pedido que muda dados (POST, PUT, PATCH, DELETE): um por vez, com a trava do Postgres, do baixar ao gravar;
    - leitura (GET) que mexeu em algo pequeno (limpar sessão vencida, contar abertura): grava só se ninguém gravou
      no meio; se alguém gravou, a mudança pequena é descartada, nunca a do outro.
    """
    if not ligado():
        return
    from contextlib import nullcontext
    from fastapi.responses import JSONResponse

    @app.middleware("http")
    async def sincronizar(request, chamar):
        caminho = request.url.path
        if not caminho.startswith("/api/"):           # páginas e arquivos do site não mexem nos dados
            return await chamar(request)
        muda = request.method in METODOS_QUE_MUDAM
        try:
            trava = _abrir().trava() if muda else nullcontext()
            trava.__enter__()
        except Exception as erro:                     # noqa: BLE001 (esperou demais ou o banco não respondeu)
            print(f"[estado] trava ocupada: {erro}", flush=True)
            return JSONResponse({"detail": "A PRISMA está salvando o pedido de outra pessoa. Tente de novo em um minuto."},
                                status_code=503)
        try:
            baixar(pasta)
            antes = foto(pasta)
            resposta = await chamar(request)
            if foto(pasta) != antes:
                subir(pasta, so_se_ninguem_gravou=not muda)
            return resposta
        finally:
            trava.__exit__(None, None, None)
