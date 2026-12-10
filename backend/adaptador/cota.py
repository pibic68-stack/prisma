"""Cota grátis da IA: quantos pedidos cada modelo fez hoje e quais esgotaram a cota do dia (10/12).

O plano grátis do Gemini tem dois limites, e cada MODELO tem os seus:
- por minuto (RPM): passa em segundos; o Google diz quanto esperar ("retryDelay").
- por dia (RPD): só volta à meia-noite do Pacífico (por volta das 5 h de Brasília).

Antes, os dois viravam "IA ocupada": a PRISMA esperava 2 s e 6 s à toa e tentava de novo. Agora:
- cota do dia acabou → o modelo é pulado até o dia virar, sem esperar;
- limite por minuto → espera o tempo que o Google pediu (até 30 s);
- `apertada()` avisa o pipeline para deixar os extras (desafios, guia da família) para depois.

Guarda só números e nomes de modelo (nada do material), em dados/cota-ia.json.
"""
from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = (Path(os.environ["PRISMA_DADOS"]) if os.environ.get("PRISMA_DADOS") else RAIZ / "dados") / "cota-ia.json"
PACIFICO = timezone(timedelta(hours=-8))          # o Google vira o dia da cota à meia-noite do Pacífico
ESPERA_MAXIMA = 30                                # segundos: mais que isso, é melhor tentar outro modelo
_trava = threading.Lock()


def hoje() -> str:
    return datetime.now(PACIFICO).strftime("%Y-%m-%d")


def _ler() -> dict:
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    if dados.get("dia") != hoje():                # dia novo: tudo zera
        dados = {"dia": hoje(), "modelos": {}}
    dados.setdefault("modelos", {})
    return dados


def _gravar(dados: dict) -> None:
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass                                      # sem disco para gravar: a contagem é só uma ajuda


def _modelo(dados: dict, modelo: str) -> dict:
    return dados["modelos"].setdefault(modelo, {"pedidos": 0, "esgotado": False, "limite": None})


def registrar(modelo: str) -> None:
    """Um pedido que deu certo."""
    with _trava:
        dados = _ler()
        _modelo(dados, modelo)["pedidos"] += 1
        _gravar(dados)


def esgotar(modelo: str, limite: int | None = None) -> None:
    """A cota do dia deste modelo acabou: pular até o dia virar."""
    with _trava:
        dados = _ler()
        m = _modelo(dados, modelo)
        m["esgotado"] = True
        if limite:
            m["limite"] = limite
        _gravar(dados)


def esgotado(modelo: str) -> bool:
    with _trava:
        return bool(_ler()["modelos"].get(modelo, {}).get("esgotado"))


def apertada(modelos: list[str] | None = None) -> bool:
    """Algum modelo (da lista, ou qualquer um) esgotou hoje: hora de poupar os pedidos que são extras."""
    with _trava:
        m = _ler()["modelos"]
    nomes = modelos if modelos is not None else list(m)
    return any(m.get(n, {}).get("esgotado") for n in nomes)


def resumo() -> dict:
    """Para a Administração: {"dia": ..., "modelos": {nome: {"pedidos", "esgotado", "limite"}}}."""
    with _trava:
        return _ler()


def ler_429(corpo: str) -> tuple[bool, float | None, int | None]:
    """Lê o erro 429 do Google: (é a cota do DIA?, quantos segundos esperar, limite do dia se veio).

    O corpo traz QuotaFailure ("quotaId": "...PerDay...", "quotaValue": "20") e RetryInfo ("retryDelay": "14s").
    Corpo que não dá para ler conta como limite por minuto (o comportamento antigo)."""
    try:
        detalhes = (json.loads(corpo).get("error") or {}).get("details") or []
    except (ValueError, AttributeError):
        detalhes = []
    por_dia, espera, limite = False, None, None
    for d in detalhes:
        if not isinstance(d, dict):
            continue
        for v in d.get("violations") or []:
            ident = str(v.get("quotaId", "")) + " " + str(v.get("quotaMetric", ""))
            if re.search(r"per\s*day|perday", ident, re.I):
                por_dia = True
                try:
                    limite = int(v.get("quotaValue"))
                except (TypeError, ValueError):
                    pass
        atraso = re.match(r"([\d.]+)s$", str(d.get("retryDelay", "")))
        if atraso:
            espera = float(atraso.group(1))
    if not por_dia and re.search(r"per\s*day|perday|daily", corpo or "", re.I) and "quota" in (corpo or "").lower():
        por_dia = True                            # formato novo do Google: o texto da mensagem fala do dia
    return por_dia, espera, limite
