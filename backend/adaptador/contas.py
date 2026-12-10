"""Contas, turmas e sessões da PRISMA (SQLite local em backend/dados/, fora do Git).

Quem entra e como:
  - escola:    cria a conta com nome, e-mail, senha e o CÓDIGO que vai passar aos professores; entra com e-mail e senha.
               Vê (só vê) as listas de professores, turmas, alunos e materiais dela;
  - professor: cria a conta com o código da escola (de uma escola cadastrada ou o PRISMA_CODIGO_ESCOLA do .env)
               e entra com e-mail e senha;
  - aluno:     código da turma + senha de 3 figurinhas (gerada pelo professor);
  - família:   código da família (gerado pelo professor para cada aluno).

LGPD (critérios P10.2 e P10.6): só apelido fictício e necessidades de aprendizagem. Nenhum diagnóstico,
nenhum nome real, nenhum dado de saúde.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# PRISMA_BANCO permite um banco separado (testes, demonstração)
# PRISMA_DADOS: pasta de dados (na nuvem, o volume persistente; ex.: /data)
BANCO = Path(os.environ.get("PRISMA_BANCO")
             or (Path(os.environ["PRISMA_DADOS"]) / "prisma.db" if os.environ.get("PRISMA_DADOS") else RAIZ / "dados" / "prisma.db"))

FIGURAS = ["coracao", "sol", "lua", "raio", "trofeu", "livro", "lampada", "carinha", "casa"]
PALAVRAS_TURMA = ["SOL", "LUA", "MAR", "RIO", "IPE", "ARARA", "ONCA", "CAJU", "PITANGA", "SABIA", "TUCANO", "BOTO"]
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"     # sem 0/O, 1/I/L: fáceis de confundir

# Lista fechada de necessidades (P10.2: nada de diagnóstico). As chaves batem com o pipeline.
NECESSIDADES = {
    "baixa_visao": "Letras grandes e alto contraste",
    "daltonismo": "Cor sempre com símbolo",
    "instrucoes_em_etapas": "Instruções em etapas",
    "leitura_facil": "Texto mais direto",
    # 02/11: expansão (sempre barreira ou apoio, nunca diagnóstico)
    "um_pedaco_por_vez": "Um pedaço por vez",
    "mais_espaco": "Mais espaço entre linhas e letras",
    "libras": "Apoio em Libras",
    "braille": "Material em braille (para o CAP ou o AEE)",
    "desafio": "Desafios para ir além",
}
PREFERENCIAS = {"audio": "Ouvir o material"}

SESSAO_CURTA = 12 * 3600          # sem "lembrar de mim"
SESSAO_LONGA = 30 * 24 * 3600     # com "lembrar de mim"
MAX_FALHAS = 8                    # tentativas erradas por janela, por IP e por alvo
JANELA_FALHAS = 15 * 60
# 10/12 (varredura de segurança):
FALHAS_POR_CONTA = 20             # senha errada numa mesma conta, por hora, somando todos os endereços
FALHAS_POR_TURMA = 40             # figurinhas erradas numa turma, de qualquer lugar (era 8: trancava a sala inteira)
TURMAS_ERRADAS_POR_IP = 30        # códigos de turma que não existem, por hora, por endereço (impede varrer os códigos)
CONTAS_NOVAS_POR_DIA = 10         # contas Grátis/Professor+ criadas por dia, por endereço


class ErroConta(Exception):
    """Erro com mensagem para a pessoa e o campo do formulário a destacar."""

    def __init__(self, texto: str, campo: str = "", status: int = 400):
        super().__init__(texto)
        self.texto, self.campo, self.status = texto, campo, status


# ---------- banco ----------

ESQUEMA = """
CREATE TABLE IF NOT EXISTS professores (
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
  senha TEXT NOT NULL, criado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS turmas (
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, codigo TEXT NOT NULL UNIQUE,
  professor_id INTEGER NOT NULL REFERENCES professores(id), criado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS alunos (
  id INTEGER PRIMARY KEY, apelido TEXT NOT NULL, turma_id INTEGER NOT NULL REFERENCES turmas(id),
  figuras TEXT NOT NULL, codigo_familia TEXT NOT NULL UNIQUE,
  necessidades TEXT NOT NULL DEFAULT '[]', preferencias TEXT NOT NULL DEFAULT '[]', criado REAL NOT NULL,
  UNIQUE (turma_id, figuras));
CREATE TABLE IF NOT EXISTS sessoes (
  token_hash TEXT PRIMARY KEY, perfil TEXT NOT NULL, ref_id INTEGER NOT NULL, expira REAL NOT NULL);
CREATE TABLE IF NOT EXISTS falhas (chave TEXT NOT NULL, quando REAL NOT NULL);
CREATE TABLE IF NOT EXISTS escolas (
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL UNIQUE, senha TEXT NOT NULL,
  codigo_hash TEXT NOT NULL UNIQUE, criado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS avaliacoes (
  aluno_id INTEGER NOT NULL REFERENCES alunos(id) ON DELETE CASCADE, material_id TEXT NOT NULL,
  estrelas INTEGER, sugestao TEXT NOT NULL DEFAULT '', pulou INTEGER NOT NULL DEFAULT 0, quando REAL NOT NULL,
  PRIMARY KEY (aluno_id, material_id));
CREATE TABLE IF NOT EXISTS aberturas (
  aluno_id INTEGER NOT NULL REFERENCES alunos(id) ON DELETE CASCADE, material_id TEXT NOT NULL,
  versao TEXT NOT NULL, quando REAL NOT NULL);
CREATE TABLE IF NOT EXISTS pilotos (
  codigo TEXT PRIMARY KEY, descricao TEXT NOT NULL DEFAULT '', criado REAL NOT NULL,
  valido_ate REAL, limite INTEGER NOT NULL DEFAULT 50, usos INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS parceiros (
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, chave_hash TEXT NOT NULL UNIQUE, dica TEXT NOT NULL,
  limite_mes INTEGER NOT NULL DEFAULT 100, ativo INTEGER NOT NULL DEFAULT 1, criado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS parceiros_usos (
  parceiro_id INTEGER NOT NULL REFERENCES parceiros(id) ON DELETE CASCADE, tipo TEXT NOT NULL, quando REAL NOT NULL);
CREATE TABLE IF NOT EXISTS recuperacoes (
  codigo_hash TEXT PRIMARY KEY, professor_id INTEGER NOT NULL REFERENCES professores(id) ON DELETE CASCADE,
  expira REAL NOT NULL, quem TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ocultos (
  aluno_id INTEGER NOT NULL REFERENCES alunos(id) ON DELETE CASCADE, material_id TEXT NOT NULL, quando REAL NOT NULL,
  PRIMARY KEY (aluno_id, material_id));
CREATE TABLE IF NOT EXISTS eventos (chave TEXT NOT NULL, quando REAL NOT NULL);
CREATE INDEX IF NOT EXISTS eventos_chave ON eventos (chave, quando);
"""


def _migrar(con) -> None:
    """Bancos criados antes das escolas: o professor ganha a coluna escola_id (vazia = código do .env)."""
    colunas = {r["name"] for r in con.execute("PRAGMA table_info(professores)")}
    if "escola_id" not in colunas:
        con.execute("ALTER TABLE professores ADD COLUMN escola_id INTEGER REFERENCES escolas(id)")
    # assinatura da escola (31/10): plano, período e forma de pagamento escolhidos no cadastro
    colunas = {r["name"] for r in con.execute("PRAGMA table_info(escolas)")}
    for coluna in ("plano", "periodo", "pagamento"):
        if coluna not in colunas:
            con.execute(f"ALTER TABLE escolas ADD COLUMN {coluna} TEXT NOT NULL DEFAULT ''")
    # planos de professor (02/11): "" = conta ligada a uma escola; "gratis", "mais" ou "piloto"
    colunas = {r["name"] for r in con.execute("PRAGMA table_info(professores)")}
    for coluna in ("plano", "periodo", "piloto"):
        if coluna not in colunas:
            con.execute(f"ALTER TABLE professores ADD COLUMN {coluna} TEXT NOT NULL DEFAULT ''")


@contextmanager
def conexao():
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(BANCO)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        con.executescript(ESQUEMA)
        _migrar(con)
        yield con
        con.commit()
    except ErroConta:
        con.commit()          # guarda a tentativa errada registrada antes do erro
        raise
    finally:
        con.close()


# ---------- senhas e códigos ----------

def _hash_senha(senha: str, sal: bytes | None = None) -> str:
    sal = sal or secrets.token_bytes(16)
    h = hashlib.scrypt(senha.encode("utf-8"), salt=sal, n=2 ** 14, r=8, p=1, dklen=32)
    return sal.hex() + "$" + h.hex()


def _confere_senha(senha: str, guardada: str) -> bool:
    sal, _ = guardada.split("$", 1)
    return hmac.compare_digest(_hash_senha(senha, bytes.fromhex(sal)), guardada)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _codigo(n: int) -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(n))


def normalizar_codigo(texto: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (texto or "").upper())


def _hash_codigo(codigo: str) -> str:
    """O código da escola fica guardado só como impressão digital (quem lê o banco não descobre o código)."""
    return hashlib.sha256(("prisma-escola:" + normalizar_codigo(codigo)).encode()).hexdigest()


def codigo_escola() -> str:
    """Lido do ambiente ou de backend/.env. Vazio = cadastro de professor fechado."""
    from . import ia
    return os.environ.get("PRISMA_CODIGO_ESCOLA") or ia._env().get("PRISMA_CODIGO_ESCOLA", "")


# ---------- limite de tentativas ----------

def _limitar(con, chave: str, maximo: int = MAX_FALHAS,
             mensagem: str = "Muitas tentativas erradas. Espere 15 minutos e tente de novo.") -> None:
    agora = time.time()
    con.execute("DELETE FROM falhas WHERE quando < ?", (agora - JANELA_FALHAS,))
    n = con.execute("SELECT COUNT(*) FROM falhas WHERE chave = ?", (chave,)).fetchone()[0]
    if n >= maximo:
        raise ErroConta(mensagem, status=429)


def _falhou(con, chave: str) -> None:
    con.execute("INSERT INTO falhas (chave, quando) VALUES (?, ?)", (chave, time.time()))


# Contadores com janela própria (10/12): tentativas por conta, senha da Administração, envios para a IA, contas
# novas por dia. Ficam no banco (e não na memória) para valer igual em todas as cópias do servidor.
GUARDAR_EVENTOS = 2 * 86400


def _conferir_evento(con, chave: str, maximo: int, janela: float, mensagem: str) -> None:
    n = con.execute("SELECT COUNT(*) FROM eventos WHERE chave = ? AND quando >= ?",
                    (chave, time.time() - janela)).fetchone()[0]
    if n >= maximo:
        raise ErroConta(mensagem, status=429)


def _anotar_evento(con, chave: str) -> None:
    agora = time.time()
    con.execute("DELETE FROM eventos WHERE quando < ?", (agora - GUARDAR_EVENTOS,))
    con.execute("INSERT INTO eventos (chave, quando) VALUES (?, ?)", (chave, agora))


def conferir_limite(chave: str, maximo: int, janela: float, mensagem: str, contar: bool = False) -> None:
    """Levanta ErroConta (429) se `chave` já chegou a `maximo` na janela. Com contar=True, também conta este uso."""
    with conexao() as con:
        _conferir_evento(con, chave, maximo, janela, mensagem)
        if contar:
            _anotar_evento(con, chave)


def anotar(chave: str) -> None:
    with conexao() as con:
        _anotar_evento(con, chave)


def esquecer(prefixo: str) -> int:
    """Apaga as tentativas guardadas com esse começo de chave (ex.: o professor destrava a turma)."""
    with conexao() as con:
        n = con.execute("DELETE FROM falhas WHERE chave LIKE ? ESCAPE '\\'",
                        (prefixo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%",)).rowcount
    return n


# ---------- senha nova (10/12) ----------
# Mínimo de 10 caracteres e nada das senhas que todo ataque tenta primeiro. Vale para conta nova e senha trocada;
# quem já tem conta continua entrando com a senha de antes.
SENHA_MINIMA = 10
SENHAS_COMUNS = {
    "1234567890", "12345678910", "0123456789", "1234567891", "123456789a", "a123456789", "1q2w3e4r5t",
    "qwertyuiop", "abcdefghij", "abc1234567", "senha12345", "senha123456", "minhasenha", "minhasenha1",
    "password12", "password123", "passw0rd123", "iloveyou12", "brasil1234", "brasil2026", "flamengo123",
    "corinthians", "palmeiras1", "vasco12345", "gremio1234", "prisma1234", "prisma2026", "escola1234",
    "escola2026", "professor1", "professora", "professor123", "aluno12345", "mudar12345", "trocar1234",
    "admin12345", "administrador", "1111111111", "0000000000", "9876543210",
}


def conferir_senha_nova(senha: str, email: str = "", campo: str = "senha_nova") -> None:
    senha = senha or ""
    if len(senha) < SENHA_MINIMA:
        raise ErroConta(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.", campo)
    simples = senha.lower()
    usuario = (email or "").split("@")[0].lower()
    if (simples in SENHAS_COMUNS or len(set(simples)) <= 2 or simples in "01234567890123456789"
            or simples in "abcdefghijklmnopqrstuvwxyz" or (usuario and len(usuario) >= 4 and usuario in simples)):
        raise ErroConta("Essa senha é fácil de adivinhar. Misture palavras, números e símbolos.", campo)


# ---------- sessões ----------

def _abrir_sessao(con, perfil: str, ref_id: int, lembrar: bool) -> tuple[str, int]:
    token = secrets.token_urlsafe(32)
    duracao = SESSAO_LONGA if lembrar else SESSAO_CURTA
    con.execute("INSERT INTO sessoes VALUES (?, ?, ?, ?)", (_hash_token(token), perfil, ref_id, time.time() + duracao))
    return token, duracao


def sessao(token: str | None) -> dict | None:
    """Quem é o dono do token, ou None. Devolve {perfil, id, nome, ...}."""
    if not token:
        return None
    with conexao() as con:
        con.execute("DELETE FROM sessoes WHERE expira < ?", (time.time(),))
        s = con.execute("SELECT * FROM sessoes WHERE token_hash = ?", (_hash_token(token),)).fetchone()
        if not s:
            return None
        if s["perfil"] == "escola":
            e = con.execute("SELECT id, nome, email FROM escolas WHERE id = ?", (s["ref_id"],)).fetchone()
            return e and {"perfil": "escola", "id": e["id"], "nome": e["nome"], "email": e["email"]}
        if s["perfil"] == "professor":
            p = con.execute("""SELECT p.id, p.nome, p.email, p.escola_id, e.nome AS escola FROM professores p
                               LEFT JOIN escolas e ON e.id = p.escola_id WHERE p.id = ?""", (s["ref_id"],)).fetchone()
            return p and {"perfil": "professor", "id": p["id"], "nome": p["nome"], "email": p["email"],
                          "escola_id": p["escola_id"], "escola": p["escola"]}
        a = con.execute("""SELECT a.*, t.nome AS turma_nome, t.codigo AS turma_codigo
                           FROM alunos a JOIN turmas t ON t.id = a.turma_id WHERE a.id = ?""", (s["ref_id"],)).fetchone()
        if not a:
            return None
        base = {"aluno_id": a["id"], "turma_id": a["turma_id"], "turma": a["turma_nome"],
                "necessidades": json.loads(a["necessidades"]), "preferencias": json.loads(a["preferencias"])}
        if s["perfil"] == "aluno":
            return {"perfil": "aluno", "id": a["id"], "nome": a["apelido"], **base}
        return {"perfil": "familia", "id": a["id"], "nome": "Família de " + a["apelido"], "apelido": a["apelido"], **base}


def sair(token: str | None) -> None:
    if token:
        with conexao() as con:
            con.execute("DELETE FROM sessoes WHERE token_hash = ?", (_hash_token(token),))


# ---------- professor ----------

EMAIL_VALIDO = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


# Planos de professor (02/11, docs/negocio): porta de entrada antes da escola assinar.
PLANOS_PROFESSOR = {
    "gratis": {"nome": "Grátis", "mensal": 0, "anual": 0, "materiais_por_mes": 5, "turmas": 1,
               "resumo": "5 materiais por mês, 1 turma, todas as versões"},
    "mais": {"nome": "Professor+", "mensal": 24.90, "anual": 249, "materiais_por_mes": 40, "turmas": None,
             "resumo": "40 materiais por mês, turmas sem limite, todas as versões"},
    "piloto": {"nome": "Piloto", "mensal": 0, "anual": 0, "materiais_por_mes": None, "turmas": None,
               "resumo": "tudo liberado durante o piloto, sem custo"},
}


def _piloto_valido(con, codigo: str):
    cod = normalizar_codigo(codigo)
    if not cod:
        return None
    p = con.execute("SELECT * FROM pilotos WHERE codigo = ?", (cod,)).fetchone()
    if not p or (p["valido_ate"] and p["valido_ate"] < time.time()) or p["usos"] >= p["limite"]:
        return None
    return p


def criar_professor(nome: str, email: str, senha: str, codigo: str, ip: str, lembrar: bool = False,
                    plano: str = "", periodo: str = ""):
    """Três jeitos de criar a conta: com o código da escola (plano da escola), com o código do piloto
    (tudo liberado) ou por conta própria, no plano Grátis ou Professor+ (pagamento: em breve)."""
    nome, email = (nome or "").strip(), (email or "").strip().lower()
    plano = (plano or "").strip().lower()
    esperado = codigo_escola()
    with conexao() as con:
        _limitar(con, f"escola:{ip}")
        escola, piloto = None, None
        if plano in ("gratis", "mais"):
            if plano == "mais" and periodo not in ("mensal", "anual"):
                raise ErroConta("Escolha mensal ou anual.", "periodo_prof")
        else:
            piloto = _piloto_valido(con, codigo)
            if piloto:
                plano = "piloto"
            else:
                escolas = con.execute("SELECT COUNT(*) FROM escolas").fetchone()[0]
                if not normalizar_codigo(codigo):
                    raise ErroConta("Digite o código da escola ou do piloto. Ou escolha um plano por conta própria.",
                                    "codigo_escola")
                if not esperado and not escolas:
                    _falhou(con, f"escola:{ip}")
                    raise ErroConta("Código não encontrado. Confira com quem passou o código.", "codigo_escola", 403)
                escola = con.execute("SELECT id, nome FROM escolas WHERE codigo_hash = ?",
                                     (_hash_codigo(codigo),)).fetchone()
                legado = bool(esperado) and hmac.compare_digest(normalizar_codigo(codigo), normalizar_codigo(esperado))
                if not escola and not legado:
                    _falhou(con, f"escola:{ip}")
                    raise ErroConta("Código errado. Peça o código à coordenação da escola (ou a quem convidou "
                                    "você para o piloto).", "codigo_escola", 403)
                plano = ""
        if len(nome) < 2:
            raise ErroConta("Digite o seu nome.", "nome")
        if not EMAIL_VALIDO.match(email):
            raise ErroConta("Digite um e-mail válido, como nome@escola.br.", "email_novo")
        conferir_senha_nova(senha, email, "senha_nova")
        if _email_usado(con, email):
            raise ErroConta("Já existe uma conta com esse e-mail. Use Entrar.", "email_novo", 409)
        if plano in ("gratis", "mais"):
            # conta por conta própria não pede código: um limite por dia impede um robô de criar centenas de contas
            # para gastar a cota da IA (item 4 da varredura de 10/12). Escola e piloto já passam por um código.
            _conferir_evento(con, f"conta-nova:{ip}", CONTAS_NOVAS_POR_DIA, 86400,
                             "Muitas contas novas criadas deste endereço hoje. Tente amanhã ou fale com o time PRISMA.")
            _anotar_evento(con, f"conta-nova:{ip}")
        cur = con.execute("INSERT INTO professores (nome, email, senha, criado, escola_id, plano, periodo, piloto) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (nome, email, _hash_senha(senha), time.time(), escola["id"] if escola else None, plano,
                           periodo if plano == "mais" else "", piloto["codigo"] if piloto else ""))
        if piloto:
            con.execute("UPDATE pilotos SET usos = usos + 1 WHERE codigo = ?", (piloto["codigo"],))
        token, duracao = _abrir_sessao(con, "professor", cur.lastrowid, lembrar)
    return token, duracao, {"perfil": "professor", "nome": nome, "plano": plano_do_professor_info(plano, periodo)}


def plano_do_professor_info(plano: str, periodo: str = "") -> dict:
    if plano in PLANOS_PROFESSOR:
        p = PLANOS_PROFESSOR[plano]
        info = {"plano": plano, "nome": p["nome"], "resumo": p["resumo"],
                "materiais_por_mes": p["materiais_por_mes"], "turmas": p["turmas"]}
        if plano == "mais":
            info.update(periodo=periodo, valor=p["anual"] if periodo == "anual" else p["mensal"],
                        pagamento="em breve")
        return info
    return {"plano": "escola", "nome": "Plano da escola", "resumo": "a escola assina a PRISMA",
            "materiais_por_mes": None, "turmas": None}


def plano_do_professor(professor_id: int) -> dict:
    with conexao() as con:
        r = con.execute("SELECT plano, periodo FROM professores WHERE id = ?", (professor_id,)).fetchone()
    return plano_do_professor_info(r["plano"] if r else "", r["periodo"] if r else "")


def criar_codigos_piloto(quantidade: int = 1, descricao: str = "", dias: int = 60, limite: int = 1) -> list[str]:
    """Códigos para os professores do piloto. Cada um vale para `limite` contas, por `dias` dias."""
    import secrets
    saida = []
    with conexao() as con:
        for _ in range(max(1, min(quantidade, 100))):
            cod = "PILOTO-" + secrets.token_hex(3).upper()
            con.execute("INSERT INTO pilotos (codigo, descricao, criado, valido_ate, limite) VALUES (?, ?, ?, ?, ?)",
                        (normalizar_codigo(cod), descricao[:80], time.time(), time.time() + dias * 86400 if dias else None, max(1, limite)))
            saida.append(cod)
    return saida


def listar_pilotos() -> list[dict]:
    with conexao() as con:
        itens = [dict(r) for r in con.execute("SELECT * FROM pilotos ORDER BY criado DESC")]
    for i in itens:
        i["codigo"] = "PILOTO-" + i["codigo"].removeprefix("PILOTO")
    return itens


def _email_usado(con, email: str) -> bool:
    """Um e-mail serve para uma conta só (de escola ou de professor): o login não precisa adivinhar o perfil."""
    return bool(con.execute("SELECT 1 FROM professores WHERE email = ? UNION SELECT 1 FROM escolas WHERE email = ?",
                            (email, email)).fetchone())


# ---------- escola ----------

# Planos do plano de negócio (pitch/plano-negocio/modelo.py): semestral = 10% a mais que metade do anual.
PLANOS = {
    "essencial": {"nome": "Essencial", "alunos": 200, "semestral": 4950, "anual": 9000},
    "escola": {"nome": "Escola", "alunos": 500, "semestral": 11550, "anual": 21000},
    "ampliado": {"nome": "Ampliado", "alunos": 1000, "semestral": 24750, "anual": 45000},
}
PERIODOS = {"semestral": "Semestral", "anual": "Anual"}
PAGAMENTOS = {"pix": "Pix", "cartao": "Cartão de crédito"}


def assinatura(plano: str, periodo: str, pagamento: str) -> dict:
    if plano not in PLANOS:
        raise ErroConta("Escolha um plano.", "plano")
    if periodo not in PERIODOS:
        raise ErroConta("Escolha semestral ou anual.", "periodo")
    if pagamento not in PAGAMENTOS:
        raise ErroConta("Escolha a forma de pagamento.", "pagamento")
    p = PLANOS[plano]
    return {"plano": plano, "plano_nome": p["nome"], "alunos": p["alunos"], "periodo": periodo,
            "periodo_nome": PERIODOS[periodo], "valor": p[periodo], "pagamento": pagamento,
            "pagamento_nome": PAGAMENTOS[pagamento]}


def criar_escola(nome: str, email: str, senha: str, codigo: str, ip: str, lembrar: bool = False,
                 plano: str = "", periodo: str = "", pagamento: str = ""):
    """A escola escolhe o código que vai passar aos professores. Ele é diferente da senha do painel."""
    nome, email, cod = (nome or "").strip(), (email or "").strip().lower(), normalizar_codigo(codigo)
    with conexao() as con:
        _limitar(con, f"nova-escola:{ip}")
        if not 3 <= len(nome) <= 120:
            raise ErroConta("Digite o nome da escola.", "escola_nome")
        if not EMAIL_VALIDO.match(email):
            raise ErroConta("Digite um e-mail válido, como coordenacao@escola.br.", "escola_email")
        conferir_senha_nova(senha, email, "escola_senha")
        if len(cod) < 6:
            raise ErroConta("O código para os professores precisa ter pelo menos 6 letras ou números.", "escola_codigo")
        if cod == normalizar_codigo(senha):
            raise ErroConta("Use um código diferente da senha: o código vai para os professores.", "escola_codigo")
        if _email_usado(con, email):
            _falhou(con, f"nova-escola:{ip}")
            raise ErroConta("Já existe uma conta com esse e-mail. Use Entrar.", "escola_email", 409)
        legado = codigo_escola()
        if con.execute("SELECT 1 FROM escolas WHERE codigo_hash = ?", (_hash_codigo(cod),)).fetchone() \
                or (legado and cod == normalizar_codigo(legado)):
            _falhou(con, f"nova-escola:{ip}")
            raise ErroConta("Esse código já está em uso. Escolha outro.", "escola_codigo", 409)
        assinatura(plano, periodo, pagamento)          # plano, período e forma de pagamento escolhidos
        cur = con.execute("INSERT INTO escolas (nome, email, senha, codigo_hash, criado, plano, periodo, pagamento) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (nome, email, _hash_senha(senha), _hash_codigo(cod), time.time(), plano, periodo, pagamento))
        token, duracao = _abrir_sessao(con, "escola", cur.lastrowid, lembrar)
    return token, duracao, {"perfil": "escola", "nome": nome}


def entrar_escola(email: str, senha: str, ip: str, lembrar: bool = False):
    email = (email or "").strip().lower()
    with conexao() as con:
        _limitar(con, f"escola-login:{ip}")
        _limitar_conta(con, email)
        e = con.execute("SELECT * FROM escolas WHERE email = ?", (email,)).fetchone()
        if not e or not _confere_senha(senha or "", e["senha"]):
            _falhou(con, f"escola-login:{ip}")
            _anotar_evento(con, f"conta:{email}")
            raise ErroConta("E-mail ou senha não conferem.", "senha", 401)
        token, duracao = _abrir_sessao(con, "escola", e["id"], lembrar)
    return token, duracao, {"perfil": "escola", "nome": e["nome"]}


def resumo_da_escola(escola_id: int) -> dict:
    """O que a escola vê: professores, turmas e alunos (apelidos fictícios). Os materiais vêm da API."""
    with conexao() as con:
        profs = []
        for p in con.execute("SELECT id, nome, email FROM professores WHERE escola_id = ? ORDER BY nome", (escola_id,)):
            turmas = []
            for t in con.execute("SELECT id, nome FROM turmas WHERE professor_id = ? ORDER BY criado", (p["id"],)):
                alunos = [a["apelido"] for a in con.execute("SELECT apelido FROM alunos WHERE turma_id = ? ORDER BY criado", (t["id"],))]
                turmas.append({"id": t["id"], "nome": t["nome"], "alunos": alunos})
            profs.append({"id": p["id"], "nome": p["nome"], "email": p["email"], "turmas": turmas})
        e = con.execute("SELECT plano, periodo, pagamento FROM escolas WHERE id = ?", (escola_id,)).fetchone()
        plano = None
        if e and e["plano"] in PLANOS and e["periodo"] in PERIODOS and e["pagamento"] in PAGAMENTOS:
            plano = assinatura(e["plano"], e["periodo"], e["pagamento"])
        return {"professores": profs, "assinatura": plano}


def ha_escolas() -> bool:
    with conexao() as con:
        return bool(con.execute("SELECT 1 FROM escolas LIMIT 1").fetchone())


def professores_da_escola(escola_id: int) -> dict[int, str]:
    with conexao() as con:
        return {r["id"]: r["nome"] for r in con.execute("SELECT id, nome FROM professores WHERE escola_id = ?", (escola_id,))}


def _limitar_conta(con, email: str) -> None:
    """Além do limite por endereço: quem troca de endereço a cada tentativa também para (item 3, 10/12)."""
    _conferir_evento(con, f"conta:{email}", FALHAS_POR_CONTA, 3600,
                     "Muitas tentativas erradas nesta conta. Espere uma hora ou peça um código de nova senha à escola.")


def entrar_professor(email: str, senha: str, ip: str, lembrar: bool = False):
    email = (email or "").strip().lower()
    with conexao() as con:
        _limitar(con, f"prof:{ip}")
        _limitar_conta(con, email)
        p = con.execute("SELECT * FROM professores WHERE email = ?", (email,)).fetchone()
        if not p or not _confere_senha(senha or "", p["senha"]):
            _falhou(con, f"prof:{ip}")
            _anotar_evento(con, f"conta:{email}")
            raise ErroConta("E-mail ou senha não conferem.", "senha", 401)
        token, duracao = _abrir_sessao(con, "professor", p["id"], lembrar)
    return token, duracao, {"perfil": "professor", "nome": p["nome"]}


# ---------- aluno e família ----------

def entrar_aluno(codigo_turma: str, figuras: list[str], ip: str, lembrar: bool = False):
    cod = normalizar_codigo(codigo_turma)
    with conexao() as con:
        # 10/12: códigos que não existem contam por endereço (cada código novo não ganha mais tentativas), e a
        # mesma mensagem para código errado e figurinha errada (a resposta não diz se a turma existe)
        _conferir_evento(con, f"turma-errada:{ip}", TURMAS_ERRADAS_POR_IP, 3600,
                         "Muitas tentativas erradas deste aparelho. Espere uma hora ou peça ajuda ao professor.")
        _limitar(con, f"turma:{cod}:{ip}")
        _limitar(con, f"turma:{cod}", FALHAS_POR_TURMA,   # também por turma, de qualquer lugar (senha curta)
                 "Muitas tentativas erradas nesta turma. Peça ao professor para destravar a turma, "
                 "ou espere 15 minutos.")
        t = con.execute("SELECT id FROM turmas WHERE REPLACE(codigo, '-', '') = ?", (cod,)).fetchone()
        a = t and con.execute("SELECT * FROM alunos WHERE turma_id = ? AND figuras = ?",
                              (t["id"], ",".join(figuras or []))).fetchone()
        if not a:
            _falhou(con, f"turma:{cod}:{ip}")
            if t:
                _falhou(con, f"turma:{cod}")
            else:
                _anotar_evento(con, f"turma-errada:{ip}")
            raise ErroConta("O código da turma ou as figurinhas não conferem. Confira no cartão, na ordem.",
                            "turma", 401)
        token, duracao = _abrir_sessao(con, "aluno", a["id"], lembrar)
    return token, duracao, {"perfil": "aluno", "nome": a["apelido"]}


def entrar_familia(codigo: str, ip: str, lembrar: bool = False):
    cod = normalizar_codigo(codigo)
    with conexao() as con:
        _limitar(con, f"familia:{ip}")
        a = con.execute("SELECT * FROM alunos WHERE REPLACE(codigo_familia, '-', '') = ?", (cod,)).fetchone()
        if not a:
            _falhou(con, f"familia:{ip}")
            raise ErroConta("Código não encontrado. Confira o bilhete da escola.", "codigo", 401)
        token, duracao = _abrir_sessao(con, "familia", a["id"], lembrar)
    return token, duracao, {"perfil": "familia", "nome": "Família de " + a["apelido"]}


# ---------- turmas e alunos (só o professor dono) ----------

def _turma_do_professor(con, turma_id: int, professor_id: int):
    t = con.execute("SELECT * FROM turmas WHERE id = ? AND professor_id = ?", (turma_id, professor_id)).fetchone()
    if not t:
        raise ErroConta("Turma não encontrada.", status=404)
    return t


def destravar_turma(professor_id: int, turma_id: int) -> int:
    """O professor dono apaga as tentativas erradas da turma: os alunos voltam a entrar na hora."""
    with conexao() as con:
        t = _turma_do_professor(con, turma_id, professor_id)
    return esquecer(f"turma:{normalizar_codigo(t['codigo'])}")


def criar_turma(professor_id: int, nome: str) -> dict:
    nome = (nome or "").strip()
    if not 2 <= len(nome) <= 60:
        raise ErroConta("Dê um nome à turma, como 5º ano A.", "nome_turma")
    with conexao() as con:
        r = con.execute("SELECT plano FROM professores WHERE id = ?", (professor_id,)).fetchone()
        limite = PLANOS_PROFESSOR.get(r["plano"] if r else "", {}).get("turmas")
        if limite and con.execute("SELECT COUNT(*) FROM turmas WHERE professor_id = ?", (professor_id,)).fetchone()[0] >= limite:
            raise ErroConta(f"O plano Grátis tem {limite} turma. Para mais turmas, conheça o Professor+.", "nome_turma", 402)
        for _ in range(50):
            codigo = f"{secrets.choice(PALAVRAS_TURMA)}-{secrets.randbelow(9000) + 1000}"
            if not con.execute("SELECT 1 FROM turmas WHERE codigo = ?", (codigo,)).fetchone():
                break
        cur = con.execute("INSERT INTO turmas (nome, codigo, professor_id, criado) VALUES (?, ?, ?, ?)",
                          (nome, codigo, professor_id, time.time()))
        return {"id": cur.lastrowid, "nome": nome, "codigo": codigo, "alunos": []}


def _validar_lista(itens, permitidos: dict, campo: str) -> list[str]:
    itens = list(dict.fromkeys(itens or []))
    if any(i not in permitidos for i in itens):
        raise ErroConta("Escolha só opções da lista.", campo)
    return itens


def criar_aluno(professor_id: int, turma_id: int, apelido: str, necessidades, preferencias) -> dict:
    apelido = (apelido or "").strip()
    if not 2 <= len(apelido) <= 30:
        raise ErroConta("Dê um apelido fictício ao aluno, como Aluno A.", "apelido")
    nec = _validar_lista(necessidades, NECESSIDADES, "necessidades")
    pref = _validar_lista(preferencias, PREFERENCIAS, "preferencias")
    with conexao() as con:
        _turma_do_professor(con, turma_id, professor_id)
        usadas = {r["figuras"] for r in con.execute("SELECT figuras FROM alunos WHERE turma_id = ?", (turma_id,))}
        livres = [f"{a},{b},{c}" for a in FIGURAS for b in FIGURAS for c in FIGURAS
                  if len({a, b, c}) == 3 and f"{a},{b},{c}" not in usadas]
        if not livres:
            raise ErroConta("Esta turma já tem o máximo de alunos.", "apelido")
        figuras = secrets.choice(livres)
        while True:
            codigo = f"{_codigo(4)}-{_codigo(4)}"
            if not con.execute("SELECT 1 FROM alunos WHERE codigo_familia = ?", (codigo,)).fetchone():
                break
        cur = con.execute("""INSERT INTO alunos (apelido, turma_id, figuras, codigo_familia, necessidades, preferencias, criado)
                             VALUES (?, ?, ?, ?, ?, ?, ?)""",
                          (apelido, turma_id, figuras, codigo, json.dumps(nec), json.dumps(pref), time.time()))
        return _aluno_dict(con.execute("SELECT * FROM alunos WHERE id = ?", (cur.lastrowid,)).fetchone())


def atualizar_aluno(professor_id: int, aluno_id: int, necessidades, preferencias) -> dict:
    nec = _validar_lista(necessidades, NECESSIDADES, "necessidades")
    pref = _validar_lista(preferencias, PREFERENCIAS, "preferencias")
    with conexao() as con:
        a = con.execute("SELECT * FROM alunos WHERE id = ?", (aluno_id,)).fetchone()
        if not a:
            raise ErroConta("Aluno não encontrado.", status=404)
        _turma_do_professor(con, a["turma_id"], professor_id)
        con.execute("UPDATE alunos SET necessidades = ?, preferencias = ? WHERE id = ?",
                    (json.dumps(nec), json.dumps(pref), aluno_id))
        return _aluno_dict(con.execute("SELECT * FROM alunos WHERE id = ?", (aluno_id,)).fetchone())


def remover_aluno(professor_id: int, aluno_id: int) -> None:
    with conexao() as con:
        a = con.execute("SELECT * FROM alunos WHERE id = ?", (aluno_id,)).fetchone()
        if not a:
            raise ErroConta("Aluno não encontrado.", status=404)
        _turma_do_professor(con, a["turma_id"], professor_id)
        con.execute("DELETE FROM sessoes WHERE perfil IN ('aluno', 'familia') AND ref_id = ?", (aluno_id,))
        con.execute("DELETE FROM alunos WHERE id = ?", (aluno_id,))


def _aluno_dict(a) -> dict:
    return {"id": a["id"], "apelido": a["apelido"], "figuras": a["figuras"].split(","),
            "codigo_familia": a["codigo_familia"], "necessidades": json.loads(a["necessidades"]),
            "preferencias": json.loads(a["preferencias"])}


def turmas_do_professor(professor_id: int) -> list[dict]:
    with conexao() as con:
        saida = []
        for t in con.execute("SELECT * FROM turmas WHERE professor_id = ? ORDER BY criado", (professor_id,)):
            alunos = [_aluno_dict(a) for a in con.execute("SELECT * FROM alunos WHERE turma_id = ? ORDER BY criado", (t["id"],))]
            saida.append({"id": t["id"], "nome": t["nome"], "codigo": t["codigo"], "alunos": alunos})
        return saida


def perfil_da_turma(professor_id: int, turma_id: int) -> dict:
    """União das necessidades da turma: o material sai com todas as versões que alguém da turma precisa."""
    with conexao() as con:
        t = _turma_do_professor(con, turma_id, professor_id)
        nec, pref = [], []
        for a in con.execute("SELECT necessidades, preferencias FROM alunos WHERE turma_id = ?", (turma_id,)):
            nec += json.loads(a["necessidades"])
            pref += json.loads(a["preferencias"])
        return {"turma": t["nome"], "necessidades": sorted(set(nec)), "preferencias": sorted(set(pref))}


# ---------- avaliação do material (aluno) e feedbacks (professor) ----------

MAX_PALAVRAS_SUGESTAO = 150


def avaliar(aluno_id: int, material_id: str, estrelas, sugestao: str, pular: bool) -> dict:
    """O aluno dá de 1 a 5 estrelas e/ou uma sugestão (as duas são opcionais) ou pula a avaliação."""
    sugestao = re.sub(r"\s+", " ", (sugestao or "")).strip()
    if pular:
        estrelas, sugestao = None, ""
    else:
        if estrelas is not None and (not isinstance(estrelas, int) or not 1 <= estrelas <= 5):
            raise ErroConta("Escolha de 1 a 5 estrelas.", "estrelas")
        if len(sugestao.split()) > MAX_PALAVRAS_SUGESTAO or len(sugestao) > 1500:
            raise ErroConta(f"A sugestão pode ter até {MAX_PALAVRAS_SUGESTAO} palavras.", "sugestao")
        if estrelas is None and not sugestao:
            raise ErroConta("Escolha as estrelas, escreva uma sugestão ou pule a avaliação.", "estrelas")
    with conexao() as con:
        con.execute("""INSERT INTO avaliacoes (aluno_id, material_id, estrelas, sugestao, pulou, quando) VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT (aluno_id, material_id) DO UPDATE SET estrelas = excluded.estrelas,
                       sugestao = excluded.sugestao, pulou = excluded.pulou, quando = excluded.quando""",
                    (aluno_id, material_id, estrelas, sugestao, 1 if pular else 0, time.time()))
    return {"estrelas": estrelas, "sugestao": sugestao, "pulou": bool(pular)}


def avaliacoes_do_aluno(aluno_id: int) -> dict[str, dict]:
    with conexao() as con:
        return {r["material_id"]: {"estrelas": r["estrelas"], "sugestao": r["sugestao"], "pulou": bool(r["pulou"])}
                for r in con.execute("SELECT * FROM avaliacoes WHERE aluno_id = ?", (aluno_id,))}


def avaliacoes_do_material(material_id: str) -> list[dict]:
    """Para o professor: nome (apelido) de quem avaliou, estrelas e sugestão. Quem pulou não aparece."""
    with conexao() as con:
        return [{"aluno": r["apelido"], "estrelas": r["estrelas"], "sugestao": r["sugestao"], "quando": r["quando"]}
                for r in con.execute("""SELECT a.apelido, v.* FROM avaliacoes v JOIN alunos a ON a.id = v.aluno_id
                                        WHERE v.material_id = ? AND v.pulou = 0 ORDER BY v.quando DESC""", (material_id,))]


def registrar_abertura(aluno_id: int, material_id: str, versao: str) -> None:
    """Qual versão o aluno abriu (sem nome: só o id interno). Serve para o piloto saber o que é usado de verdade."""
    with conexao() as con:
        con.execute("INSERT INTO aberturas (aluno_id, material_id, versao, quando) VALUES (?, ?, ?, ?)",
                    (aluno_id, material_id, versao[:30], time.time()))


def aberturas_do_material(material_id: str) -> dict[str, dict]:
    """{versao: {"vezes": n, "alunos": n}}"""
    with conexao() as con:
        return {r["versao"]: {"vezes": r["vezes"], "alunos": r["alunos"]} for r in con.execute(
            "SELECT versao, COUNT(*) AS vezes, COUNT(DISTINCT aluno_id) AS alunos FROM aberturas "
            "WHERE material_id = ? GROUP BY versao", (material_id,))}


def apagar_avaliacoes(material_id: str) -> None:
    with conexao() as con:
        con.execute("DELETE FROM avaliacoes WHERE material_id = ?", (material_id,))
        con.execute("DELETE FROM ocultos WHERE material_id = ?", (material_id,))


# ---------- família: tirar um material só do painel do próprio aluno ----------

def ocultar(aluno_id: int, material_id: str, sim: bool = True) -> None:
    with conexao() as con:
        if sim:
            con.execute("INSERT OR IGNORE INTO ocultos (aluno_id, material_id, quando) VALUES (?, ?, ?)",
                        (aluno_id, material_id, time.time()))
        else:
            con.execute("DELETE FROM ocultos WHERE aluno_id = ? AND material_id = ?", (aluno_id, material_id))


def ocultos_do_aluno(aluno_id: int) -> set[str]:
    with conexao() as con:
        return {r["material_id"] for r in con.execute("SELECT material_id FROM ocultos WHERE aluno_id = ?", (aluno_id,))}


# ---------- parceiros (04/11): outras plataformas usam a PRISMA pela API ----------
# A chave aparece UMA vez, na hora de criar (na Administração). O banco guarda só a impressão digital (SHA-256):
# se o banco vazar, as chaves não vazam. Sem cobrança automática por enquanto: cada chave tem um limite por mês.

def criar_parceiro(nome: str, limite_mes: int = 100) -> dict:
    nome = (nome or "").strip()[:80]
    if not nome:
        raise ErroConta("Dê um nome ao parceiro (por exemplo, o nome da plataforma).", "nome")
    limite_mes = max(1, min(int(limite_mes or 100), 100000))
    chave = "prisma_" + secrets.token_urlsafe(24)
    with conexao() as con:
        cur = con.execute("INSERT INTO parceiros (nome, chave_hash, dica, limite_mes, criado) VALUES (?, ?, ?, ?, ?)",
                          (nome, hashlib.sha256(chave.encode()).hexdigest(), chave[:11] + "…", limite_mes, time.time()))
        return {"id": cur.lastrowid, "nome": nome, "chave": chave, "limite_mes": limite_mes}


def listar_parceiros() -> list[dict]:
    inicio = _inicio_do_mes()
    with conexao() as con:
        linhas = con.execute("SELECT p.*, (SELECT COUNT(*) FROM parceiros_usos u WHERE u.parceiro_id = p.id "
                             "AND u.quando >= ?) AS usos_mes FROM parceiros p ORDER BY p.criado DESC", (inicio,)).fetchall()
    return [{"id": r["id"], "nome": r["nome"], "dica": r["dica"], "limite_mes": r["limite_mes"], "ativo": bool(r["ativo"]),
             "usos_mes": r["usos_mes"], "criado": r["criado"]} for r in linhas]


def revogar_parceiro(parceiro_id: int) -> None:
    with conexao() as con:
        con.execute("UPDATE parceiros SET ativo = 0 WHERE id = ?", (parceiro_id,))


def _inicio_do_mes() -> float:
    agora = time.localtime()
    return time.mktime((agora.tm_year, agora.tm_mon, 1, 0, 0, 0, 0, 0, -1))


def parceiro_da_chave(chave: str) -> dict | None:
    chave = (chave or "").strip()
    if not chave.startswith("prisma_"):
        return None
    with conexao() as con:
        r = con.execute("SELECT * FROM parceiros WHERE chave_hash = ? AND ativo = 1",
                        (hashlib.sha256(chave.encode()).hexdigest(),)).fetchone()
    return {"id": r["id"], "nome": r["nome"], "limite_mes": r["limite_mes"]} if r else None


def usar_parceiro(parceiro: dict, tipo: str) -> int:
    """Conta um uso. Devolve quantos sobram no mês; levanta ErroConta (429) se acabou."""
    with conexao() as con:
        usados = con.execute("SELECT COUNT(*) FROM parceiros_usos WHERE parceiro_id = ? AND quando >= ?",
                             (parceiro["id"], _inicio_do_mes())).fetchone()[0]
        if usados >= parceiro["limite_mes"]:
            raise ErroConta(f"O limite de {parceiro['limite_mes']} pedidos deste mês acabou. Fale com o time PRISMA.",
                            status=429)
        con.execute("INSERT INTO parceiros_usos (parceiro_id, tipo, quando) VALUES (?, ?, ?)",
                    (parceiro["id"], tipo, time.time()))
    return parceiro["limite_mes"] - usados - 1



# ---------- esqueci a senha (06/12) ----------
# A PRISMA não manda e-mail. A escola (para os professores dela) ou o time (Administração, para quem não tem
# escola) gera um código de uso único, válido por 24 h, e passa ao professor por um canal que já usam.
# O código fica guardado só como impressão digital; ao trocar a senha, todas as sessões do professor caem.
VALIDADE_RECUPERACAO = 24 * 3600


def criar_recuperacao(email: str, escola_id: int | None = None, quem: str = "admin") -> str:
    """Devolve o código (mostrado uma vez). Com `escola_id`, só vale para professor daquela escola."""
    email = (email or "").strip().lower()
    with conexao() as con:
        p = con.execute("SELECT id, escola_id FROM professores WHERE lower(email) = ?", (email,)).fetchone()
        if not p or (escola_id is not None and p["escola_id"] != escola_id):
            raise ErroConta("Não achei um professor com esse e-mail" + (" nesta escola." if escola_id else "."),
                            "email", 404)
        con.execute("DELETE FROM recuperacoes WHERE professor_id = ? OR expira < ?", (p["id"], time.time()))
        codigo = "REC-" + _codigo(8)
        con.execute("INSERT INTO recuperacoes VALUES (?, ?, ?, ?)",
                    (_hash_codigo(codigo), p["id"], time.time() + VALIDADE_RECUPERACAO, quem))
    return codigo


def redefinir_senha(email: str, codigo: str, nova: str, ip: str) -> None:
    email = (email or "").strip().lower()
    conferir_senha_nova(nova, email, "senha_nova")
    with conexao() as con:
        _limitar(con, f"recuperar:{ip}")
        r = con.execute("""SELECT r.professor_id FROM recuperacoes r JOIN professores p ON p.id = r.professor_id
                           WHERE r.codigo_hash = ? AND lower(p.email) = ? AND r.expira > ?""",
                        (_hash_codigo(codigo), email, time.time())).fetchone()
        if not r:
            _falhou(con, f"recuperar:{ip}")
            raise ErroConta("Código ou e-mail não conferem, ou o código passou de 24 horas. Peça um novo à escola.",
                            "codigo_recuperacao", 403)
        con.execute("UPDATE professores SET senha = ? WHERE id = ?", (_hash_senha(nova), r["professor_id"]))
        con.execute("DELETE FROM recuperacoes WHERE professor_id = ?", (r["professor_id"],))
        con.execute("DELETE FROM sessoes WHERE perfil = 'professor' AND ref_id = ?", (r["professor_id"],))
