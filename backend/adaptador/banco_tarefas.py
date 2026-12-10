"""Banco de provas de TODAS as tarefas da IA, com a IA de verdade (10/12).

O `banco_de_provas.py` mede só a Leitura Fácil. Este mede também: descrição de imagem, página escaneada, transcrição,
conceitos-chave, desafios, guia da família, glossário, kit de estudo (o gabarito proposto é comparado com o gabarito
do time), conferência pedagógica, pedido de criação, material criado e roteiro de vídeo.

Cada conferência é feita SEM IA (regras e gabaritos), e só com materiais do time (`materiais-teste/`): podem ir para a
IA gratuita. Cada rodada usa um cache só dela, para medir de verdade (resposta guardada não conta).

Uso (no computador do time, com a chave da IA em backend/.env):
    cd backend && python -m adaptador.banco_tarefas --rotulo depois
    python -m adaptador.banco_tarefas --rotulo forte --modelo gemini-3.1-flash-lite --forte gemini-3.5-flash-lite
    python -m adaptador.banco_tarefas --so kit,pedagogico      (só algumas tarefas)
Para medir um código antigo (o "antes"), rode este arquivo como script com --codigo <pasta backend do código antigo>:
ele usa só funções que já existiam.
Grava dados/banco-tarefas-<rotulo>.json. Compare duas rodadas com --comparar A B.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import traceback
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
MATERIAIS = RAIZ_PROJETO / "materiais-teste"
LISTAS = MATERIAIS / "listas"
DADOS = Path(__file__).resolve().parents[1] / "dados"

# listas com gabarito à parte: o kit de estudo propõe um gabarito, e ele é comparado com o do time
KIT = ["historia/historia_6ano", "geografia/geografia_8ano", "fisica/fisica_1em", "quimica/quimica_9ano",
       "portugues/portugues_2em"]
PEDAGOGICO = ["historia/historia_9ano", "geografia/geografia_1em", "quimica/quimica_2em"]
TEXTOS = ["1-texto-leitura-facil.pdf", "listas/teoria/teoria_fisica_leis_de_newton.pdf",
          "listas/historia/historia_8ano_lista.pdf", "listas/geografia/geografia_6ano_lista.pdf"]
# listas escaneadas (só imagem): quantas questões e figuras cada uma tem (materiais-teste/listas/LEIA-ME.txt)
ESCANEADAS = {"historia/historia_7ano_lista.pdf": (9, 1), "geografia/geografia_9ano_lista.pdf": (7, 2),
              "portugues/portugues_1em_lista.pdf": (7, 0), "fisica/fisica_2em_lista.pdf": (8, 1)}
FIGURAS = ["2-imagem-cores.pdf", "listas/fisica/fisica_9ano_lista.pdf", "listas/geografia/geografia_2em_lista.pdf",
           "listas/historia/historia_6ano_lista.pdf"]
PEDIDOS = [("material", "Uma ficha sobre frações com pizza, para o 4º ano, com 3 questões.", True),
           ("material", "Gráfico de barras com as chuvas de cada estação, para o 6º ano.", True),
           ("material", "Revisão de função do 1º grau para o 1º ano do ensino médio.", False),
           ("video", "Um vídeo curto explicando velocidade média com a fórmula v = d/t, para o 9º ano.", True),
           ("video", "Um vídeo sobre o ciclo da água para o 5º ano.", True)]
PROIBIDAS = re.compile(r"\b(diagn[oó]stic\w*|defici[eê]nci\w*|dificuldade\w*|laudo\w*|transtorno\w*|TDAH|autis\w*)\b", re.I)
BNCC = re.compile(r"^(?:EF\d{2}[A-Z]{2}\d{2}[A-Z]?|EM\d{2}[A-Z]{3}\d{3})$")   # EF06MA07, EF69LP01, EM13CNT104


def _palavras(t: str) -> list[str]:
    return re.findall(r"[^\W\d_]+|\d+", t or "")


def _frases(t: str) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?])\s+", (t or "").strip()) if f.strip()]


def _media(xs: list[float]) -> float:
    return round(sum(xs) / len(xs), 3) if xs else 0.0


# ---------------------------------------------------------------- leitura dos materiais (sem IA)

_DOCS: dict[str, tuple] = {}


def _ler(m, caminho: Path, ia=None):
    chave = f"{caminho}|{bool(ia)}"
    if chave not in _DOCS:
        pasta = Path(tempfile.mkdtemp(prefix="banco-"))
        _DOCS[chave] = (m["leitores"].ler(caminho, pasta, "small", ia), pasta)
    return _DOCS[chave]


def _texto(doc) -> str:
    return "\n".join((b.texto or " ".join(x.replace("\t", " ") for x in (b.itens or []))) for b in doc.blocos
                     if b.tipo != "imagem")


# ---------------------------------------------------------------- cada tarefa: roda e confere

def t_conceitos(m, ia):
    casos = []
    for nome in TEXTOS:
        doc, _ = _ler(m, MATERIAIS / nome)
        texto = _texto(doc)
        lista = m["ia"].extrair_conceitos(ia, texto)
        no_texto = [c for c in lista if m["conceitos"].contem(texto, c)]
        nota = (len(no_texto) / len(lista) if lista else 0) * (1 if 3 <= len(lista) <= 12 else 0.5)
        casos.append({"material": nome, "nota": round(nota, 3), "conceitos": lista,
                      "fora_do_texto": [c for c in lista if c not in no_texto]})
    return casos


def t_desafios(m, ia):
    casos = []
    for nome in TEXTOS[:3]:
        doc, _ = _ler(m, MATERIAIS / nome)
        ds = m["ia"].desafios(ia, _texto(doc))
        prob = []
        if not 1 <= len(ds) <= 3:
            prob.append(f"{len(ds)} desafios")
        for d in ds:
            if len(_frases(d["proposta"])) > 3:
                prob.append("proposta com mais de 3 frases")
            if PROIBIDAS.search(d["proposta"]):
                prob.append("fala de deficiência")
        casos.append({"material": nome, "nota": 0.0 if not ds else max(0.0, 1 - 0.25 * len(prob)), "problemas": prob,
                      "saida": ds})
    return casos


def t_familia(m, ia):
    casos = []
    for nome in TEXTOS[:3]:
        doc, _ = _ler(m, MATERIAIS / nome)
        guia = m["ia"].guia_familia(ia, _texto(doc))
        fr = _frases(guia)
        prob = []
        if not 3 <= len(fr) <= 5:
            prob.append(f"{len(fr)} frases")
        longas = [f for f in fr if len(_palavras(f)) > 15]
        if longas:
            prob.append(f"{len(longas)} frases com mais de 15 palavras")
        if PROIBIDAS.search(guia):
            prob.append("fala de deficiência ou dificuldade")
        if m["ia"].VAZOU.search(guia):
            prob.append("dá resposta")
        casos.append({"material": nome, "nota": 0.0 if not guia else max(0.0, 1 - 0.34 * len(prob)), "problemas": prob,
                      "saida": guia})
    return casos


def t_glossario(m, ia):
    casos = []
    for nome in TEXTOS[:3]:
        doc, _ = _ler(m, MATERIAIS / nome)
        pedidas = m["atividade"].palavras_dificeis(doc)
        itens = m["atividade"].glossario(ia, doc)
        prob = []
        pedidas_baixa = {p.lower() for p in pedidas}
        for x in itens:
            if x["palavra"].lower() not in pedidas_baixa:
                prob.append(f"palavra não pedida: {x['palavra']}")
            if len(_palavras(x["explicacao"])) > 15:
                prob.append(f"explicação longa: {x['palavra']}")
            if x["palavra"].lower() in x["explicacao"].lower():
                prob.append(f"usa a própria palavra: {x['palavra']}")
        cobertura = len({x["palavra"].lower() for x in itens} & pedidas_baixa) / len(pedidas) if pedidas else 1
        nota = cobertura * max(0.0, 1 - 0.1 * len(prob)) if pedidas else 1.0
        casos.append({"material": nome, "nota": round(nota, 3), "pedidas": pedidas, "problemas": prob, "saida": itens})
    return casos


def _letra(resp: str) -> str:
    r = (resp or "").strip().lower()
    # "a) Nilo; b) mumificação": lacunas, não uma letra só ("b) 3 s" continua sendo a letra b)
    if re.search(r"(?:^|[\s;,])a\)", r) and re.search(r"[\s;,]b\)", r):
        return ""
    vf = re.findall(r"\b([vf])\b", r)
    if len(vf) >= 2 and len(vf) * 2 >= len(re.findall(r"[a-z]+", r)):
        return "-".join(vf)
    mm = re.match(r"^(?:letra\s+|alternativa\s+)?\(?([a-e])\)?(?:[\s).,:–-]|$)", r)
    return mm.group(1) if mm else ""


def t_kit(m, ia):
    casos = []
    for base in KIT:
        doc, _ = _ler(m, LISTAS / f"{base}_lista.pdf")
        gab_doc, _ = _ler(m, LISTAS / f"{base}_gabarito.pdf")
        ref = m["atividade"].ler_gabarito_arquivo(gab_doc)
        kit = m["atividade"].kit_estudo(ia, doc)
        prop = {}
        for g in kit.get("gabarito") or []:
            try:
                prop[int(g.get("numero"))] = str(g.get("resposta", ""))
            except (TypeError, ValueError):
                pass
        objetivas = {n: _letra(r["resposta"]) for n, r in ref.items() if _letra(r["resposta"])}
        certas = [n for n, l in objetivas.items() if _letra(prop.get(n, "")) == l]
        erradas = {n: {"time": l, "ia": prop.get(n, "")} for n, l in objetivas.items() if n not in certas}
        prob = []
        if len(kit.get("cartoes") or []) == 0:
            prob.append("sem cartões")
        if not kit.get("resumo"):
            prob.append("sem resumo")
        elif len(_palavras(kit["resumo"])) > 170:
            prob.append("resumo longo")
        if PROIBIDAS.search(json.dumps(kit, ensure_ascii=False)):
            prob.append("fala de deficiência ou dificuldade")
        inventadas = [n for n in prop if n not in ref]
        if inventadas:
            prob.append(f"gabarito de questões que não existem: {inventadas}")
        acerto = len(certas) / len(objetivas) if objetivas else 0
        casos.append({"material": base, "nota": round(acerto * max(0.0, 1 - 0.15 * len(prob)), 3),
                      "acerto_gabarito": f"{len(certas)} de {len(objetivas)}", "erradas": erradas, "problemas": prob,
                      "cartoes": len(kit.get("cartoes") or []), "mapa": len(kit.get("mapa") or []),
                      "niveis": len(kit.get("niveis") or [])})
    return casos


def t_pedagogico(m, ia):
    casos = []
    for base in PEDAGOGICO:
        doc, _ = _ler(m, LISTAS / f"{base}_lista.pdf")
        n_questoes = len(m["atividade"].questoes_do_documento(doc))
        texto = _texto(doc)
        r = m["criacao"].conferencia_pedagogica(ia, texto)
        prob = []
        codigos = [b.get("codigo", "") for b in r.get("bncc") or []]
        ruins = [c for c in codigos if c and not BNCC.match(c)]
        if ruins:
            prob.append(f"códigos BNCC fora do formato: {ruins}")
        # o código tem de ser da etapa do material: lista do ensino médio com código do 6º ano é erro (antes, 10/12)
        # só cobra a etapa quando o próprio material diz a série (a lista do 1º ano do EM não diz: a IA não tem como saber)
        serie = re.search(r"_(\d)(ano|em)$", base)
        if serie and re.search(r"\d\s*[ºª°]\s*(?:ano|s[ée]rie)|ensino m[ée]dio|ensino fundamental", texto, re.I):
            esperado = "EM" if serie.group(2) == "em" else "EF"
            outra = [c for c in codigos if c and (not c.startswith(esperado) or
                     (esperado == "EF" and not re.match(rf"EF(?:0{serie.group(1)}|\d{serie.group(1)}|{serie.group(1)}\d)", c)))]
            if outra:
                prob.append(f"códigos BNCC de outra série: {outra}")
        if r.get("bncc") and not any(codigos):            # a PRISMA apaga código fora do formato: sobrou nenhum
            prob.append("nenhum código BNCC aproveitável")
        nums = [q.get("numero") for q in (r.get("bloom") or {}).get("questoes") or []]
        if n_questoes and len(set(nums)) < 0.8 * n_questoes:
            prob.append(f"Bloom de {len(set(nums))} de {n_questoes} questões")
        if any(isinstance(x, int) and x > n_questoes for x in nums) and n_questoes:
            prob.append("Bloom de questão que não existe")
        base_txt = {p.lower() for p in _palavras(texto)}
        for a in r.get("achados") or []:
            pal = [p.lower() for p in _palavras(a.get("trecho", "")) if len(p) > 3]
            if pal and sum(p in base_txt for p in pal) / len(pal) < 0.6:
                prob.append(f"trecho que não está no material: {a.get('trecho', '')[:50]}")
        if not r.get("objetivo"):
            prob.append("sem objetivo")
        casos.append({"material": base, "nota": max(0.0, 1 - 0.2 * len(prob)), "problemas": prob,
                      "questoes_material": n_questoes, "bncc": codigos, "achados": len(r.get("achados") or [])})
    return casos


def t_pedido(m, ia):
    casos = []
    for tipo, texto, fundamental in PEDIDOS:
        r = m["criacao"].melhorar_pedido(ia, tipo, texto)
        p = r["pedido"]
        prob = [f"sem {k}" for k in ("assunto", "serie", "objetivo") if not str(p.get(k, "")).strip()]
        if not p.get("conceitos"):
            prob.append("sem conceitos")
        if bool(p.get("faca_com_as_maos")) != fundamental:
            prob.append("'faça com as mãos' trocado")
        casos.append({"pedido": texto, "nota": max(0.0, 1 - 0.25 * len(prob)), "problemas": prob})
    return casos


def t_material(m, ia):
    casos = []
    for tipo, texto, _ in PEDIDOS:
        if tipo != "material":
            continue
        pedido = m["criacao"].melhorar_pedido(ia, tipo, texto)["pedido"]
        r = m["criacao"].criar_material(ia, pedido)
        nota = r["conferencia"]["nota"] / 100
        desenhos = [b for b in r["spec"].get("blocos") or [] if isinstance(b, dict) and b.get("tipo") == "desenho"]
        prob = []
        for d in desenhos:
            if d.get("forma") in ("barras", "pizza", "reta") and not m["criacao"]._valores_reais(d.get("valores"), len(d.get("itens") or [])):
                prob.append(f"{d.get('forma')} sem valores coerentes")
        questoes = [b for b in r["spec"].get("blocos") or [] if isinstance(b, dict) and b.get("tipo") == "questao"]
        vaz = [q for q in questoes if q.get("resposta") and str(q["resposta"]).strip().lower()[:12] in str(q.get("texto", "")).lower()
               and len(str(q["resposta"])) > 3]
        if vaz:
            prob.append("resposta dentro do texto da questão")
        casos.append({"pedido": texto, "nota": round(nota * max(0.0, 1 - 0.2 * len(prob)), 3),
                      "raio_x": r["conferencia"]["nota"], "tentativas": len(r["historico"]), "problemas": prob})
    return casos


def t_roteiro(m, ia):
    casos = []
    for tipo, texto, _ in PEDIDOS:
        if tipo != "video":
            continue
        pedido = m["criacao"].melhorar_pedido(ia, tipo, texto)["pedido"]
        r = m["criacao"].roteiro(ia, pedido)
        prob = list(r["libras_avisos"]) + list(r["cena_avisos"])
        if not 4 <= len(r["cenas"]) <= 6:
            prob.append(f"{len(r['cenas'])} cenas")
        if r["palavras"] > 150:
            prob.append(f"narração com {r['palavras']} palavras")
        casos.append({"pedido": texto, "nota": max(0.0, 1 - 0.15 * len(prob)), "problemas": prob,
                      "cenas": len(r["cenas"])})
    return casos


def t_imagem(m, ia):
    casos = []
    for nome in FIGURAS:
        doc, pasta = _ler(m, MATERIAIS / nome)
        imagens = [b for b in doc.blocos if b.tipo == "imagem"][:3]
        for b in imagens:
            colorida = b.arquivo in getattr(doc, "figuras_coloridas", set())
            texto = m["ia"].descrever_imagem(ia, pasta / b.arquivo, colorida=colorida)
            fr = _frases(texto)
            prob = []
            if re.match(r"\s*(imagem|foto|figura) de\b", texto, re.I):
                prob.append("começa com 'Imagem de'")
            if not texto.startswith(("DECORATIVA", "RESERVADO")) and not 2 <= len(fr) <= 10 and "Quadro 1" not in texto:
                prob.append(f"{len(fr)} frases")
            if m["ia"].VAZOU.search(texto):
                prob.append("dá a resposta")
            casos.append({"material": nome, "imagem": b.arquivo, "nota": max(0.0, 1 - 0.34 * len(prob)),
                          "problemas": prob, "saida": texto})
    return casos


def t_escaneada(m, ia):
    casos = []
    for nome, (n_q, n_fig) in ESCANEADAS.items():
        doc, _ = _ler(m, LISTAS / nome, ia)
        achadas = len(m["atividade"].questoes_do_documento(doc))
        figuras = sum(1 for b in doc.blocos if b.tipo in ("imagem",) or (b.tipo == "quadro" and "Figura" in (b.texto or "")))
        nota = max(0.0, 1 - abs(achadas - n_q) / n_q) * (1 if abs(figuras - n_fig) <= 1 else 0.8)
        casos.append({"material": nome, "nota": round(nota, 3), "questoes": f"{achadas} de {n_q}",
                      "figuras": f"{figuras} (esperado {n_fig})", "palavras": len(_palavras(_texto(doc)))})
    return casos


def t_transcricao(m, ia):
    r = m["ia"].transcrever_midia(ia, MATERIAIS / "3-audio-aula.wav")
    texto = " ".join(r["paragrafos"])
    prob = []
    if len(_palavras(texto)) < 30:
        prob.append("transcrição curta")
    if any(len(_frases(p)) > 6 for p in r["paragrafos"]):
        prob.append("parágrafo com mais de 5 frases")
    return [{"material": "3-audio-aula.wav", "nota": max(0.0, 1 - 0.5 * len(prob)), "problemas": prob,
             "palavras": len(_palavras(texto)), "inicio": texto[:200]}]


def t_leitura_facil(m, ia):
    r = m["banco_de_provas"].rodar(ia)
    return [{"material": "banco_de_provas.json", "nota": round(r["bons"] / r["total"], 3),
             "bons": f"{r['bons']} de {r['total']}",
             "problemas": [c["problema"] for c in r["casos"] if c["problema"]][:20]}]


TAREFAS = {"leitura_facil": t_leitura_facil, "conceitos": t_conceitos, "desafios": t_desafios, "familia": t_familia,
           "glossario": t_glossario, "kit": t_kit, "pedagogico": t_pedagogico, "pedido": t_pedido,
           "material": t_material, "roteiro": t_roteiro, "imagem": t_imagem, "escaneada": t_escaneada,
           "transcricao": t_transcricao}


# ---------------------------------------------------------------- rodar

def _modulos():
    import importlib
    nomes = ["ia", "cache", "leitores", "atividade", "criacao", "conceitos", "banco_de_provas", "progresso"]
    return {n: importlib.import_module(f"adaptador.{n}") for n in nomes}


def rodar(rotulo: str, so: list[str] | None = None, reaproveitar: bool = False) -> dict:
    m = _modulos()
    pasta_cache = DADOS / "banco-tarefas-cache" / rotulo
    if pasta_cache.exists() and not reaproveitar:
        import shutil
        shutil.rmtree(pasta_cache)
    pasta_cache.mkdir(parents=True, exist_ok=True)
    m["cache"].PASTA = pasta_cache                 # cada rodada mede de verdade: nada de resposta guardada
    ia = m["ia"].obter_provedor()
    if not ia:
        raise SystemExit("Nenhuma IA escolhida. Abra a Administração e cole a chave.")
    contador = {"pedidos": 0, "segundos": 0.0, "extras": 0, "falhas": 0}
    prog = m["progresso"]
    orig = (prog.pedido_ia, prog.tentativa_extra_ia, prog.falha_ia)

    def pedido(seg, modelo):
        contador["pedidos"] += 1
        contador["segundos"] += seg
        contador.setdefault("modelos", {}).setdefault(modelo, 0)
        contador["modelos"][modelo] += 1
        orig[0](seg, modelo)
    prog.pedido_ia = pedido
    prog.tentativa_extra_ia = lambda: (contador.__setitem__("extras", contador["extras"] + 1), orig[1]())
    prog.falha_ia = lambda: (contador.__setitem__("falhas", contador["falhas"] + 1), orig[2]())

    resultado = {"rotulo": rotulo, "quando": time.strftime("%Y-%m-%d %H:%M"),
                 "ia": getattr(ia, "assinatura", "?"),
                 "forte": os.environ.get("PRISMA_IA_MODELO_FORTE", ""), "pensar": os.environ.get("BANCO_PENSAR", ""),
                 "tarefas": {}}
    for nome, fn in TAREFAS.items():
        if so and nome not in so:
            continue
        antes = dict(contador)
        t0 = time.time()
        try:
            casos = fn(m, ia)
            erro = ""
        except Exception as e:                    # a tarefa toda caiu (IA fora, formato quebrado): nota zero, segue
            casos, erro = [], f"{type(e).__name__}: {e}"
            traceback.print_exc()
        resultado["tarefas"][nome] = {
            "nota": _media([c["nota"] for c in casos]) if casos else 0.0, "erro": erro, "casos": casos,
            "pedidos": contador["pedidos"] - antes["pedidos"], "segundos": round(time.time() - t0, 1),
            "tentativas_extras": contador["extras"] - antes["extras"], "falhas": contador["falhas"] - antes["falhas"]}
        print(f"{nome:14} nota {resultado['tarefas'][nome]['nota']:.2f}  pedidos {resultado['tarefas'][nome]['pedidos']:3}"
              f"  {resultado['tarefas'][nome]['segundos']:6.0f} s  {erro[:80]}", flush=True)
    resultado["total"] = {"nota_media": _media([t["nota"] for t in resultado["tarefas"].values()]),
                          "pedidos": contador["pedidos"], "segundos_ia": round(contador["segundos"]),
                          "por_modelo": contador.get("modelos", {})}
    DADOS.mkdir(exist_ok=True)
    destino = DADOS / f"banco-tarefas-{rotulo}.json"
    if so and destino.exists():                    # rodada parcial: junta com o que a rodada já tinha
        anterior = json.loads(destino.read_text(encoding="utf-8"))
        for nome, t in resultado["tarefas"].items():   # reconferência pelo cache: vale o gasto da rodada original
            if reaproveitar and t["pedidos"] == 0 and nome in anterior["tarefas"]:
                t["pedidos"] = anterior["tarefas"][nome]["pedidos"]
        anterior["tarefas"].update(resultado["tarefas"])
        resultado["tarefas"] = anterior["tarefas"]
        resultado["total"]["nota_media"] = _media([t["nota"] for t in resultado["tarefas"].values()])
        resultado["total"]["pedidos"] = sum(t["pedidos"] for t in resultado["tarefas"].values())
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nNota média {resultado['total']['nota_media']:.2f} com {contador['pedidos']} pedidos. Gravado em {destino}")
    return resultado


def avaliar_juiz(modelos: list[str]) -> dict:
    """Mede o juiz com os pares do banco de provas da Leitura Fácil: as respostas ruins de sentido, trecho trocado e
    resposta devem ser recusadas; as boas, aceitas. Mede também só os SUSPEITOS (é o que o juiz vê na plataforma)."""
    m = _modulos()
    ia_mod = m["ia"]
    from adaptador.leitor_pdf import proteger
    pasta_cache = DADOS / "banco-tarefas-cache" / "juiz"
    pasta_cache.mkdir(parents=True, exist_ok=True)
    m["cache"].PASTA = pasta_cache
    casos = json.loads((Path(ia_mod.__file__).resolve().parents[1] / "testes" / "banco_de_provas.json")
                       .read_text(encoding="utf-8"))["casos"]
    pares = []
    for c in casos:
        o = proteger(c["original"])[0]
        pares.append((o, proteger(c["boa"])[0], False))
        if c.get("ruim") and c["motivo"] in ("sentido", "trocado", "resposta"):
            pares.append((o, proteger(c["ruim"])[0], True))
    saida = {}
    for modelo in modelos:
        juiz = ia_mod.Gemini(ia_mod._config("GEMINI_API_KEY"), modelo, [])
        t0 = time.time()
        vs = ia_mod.julgar(juiz, [(o, n) for o, n, _ in pares])
        r = {"segundos": round(time.time() - t0)}
        for nome, filtro in (("todos", lambda o, n: True), ("suspeitos", lambda o, n: bool(ia_mod.suspeita_lf(o, n)))):
            sel = [(ruim, v) for (o, n, ruim), v in zip(pares, vs) if filtro(o, n)]
            pegos = sum(1 for ruim, v in sel if ruim and v["problema"] != "nenhum")
            ruins = sum(1 for ruim, _ in sel if ruim)
            falsos = sum(1 for ruim, v in sel if not ruim and v["problema"] != "nenhum")
            boas = sum(1 for ruim, _ in sel if not ruim)
            r[nome] = {"ruins_pegas": f"{pegos} de {ruins}", "boas_recusadas": f"{falsos} de {boas}"}
        r["erros_nas_boas"] = [{"original": o[:80], "novo": n[:80], "motivo": v["motivo"]}
                               for (o, n, ruim), v in zip(pares, vs) if not ruim and v["problema"] != "nenhum"][:10]
        saida[modelo] = r
        print(modelo, json.dumps({k: v for k, v in r.items() if k != "erros_nas_boas"}, ensure_ascii=False), flush=True)
    DADOS.mkdir(exist_ok=True)
    (DADOS / "banco-juiz.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return saida


def comparar(a: str, b: str) -> str:
    ra = json.loads((DADOS / f"banco-tarefas-{a}.json").read_text(encoding="utf-8"))
    rb = json.loads((DADOS / f"banco-tarefas-{b}.json").read_text(encoding="utf-8"))
    linhas = [f"{'tarefa':14} {a:>10} {b:>10}   pedidos {a} → {b}"]
    for t in TAREFAS:
        ta, tb = ra["tarefas"].get(t), rb["tarefas"].get(t)
        if not ta and not tb:
            continue
        na = f"{ta['nota']:.2f}" if ta else "-"
        nb = f"{tb['nota']:.2f}" if tb else "-"
        linhas.append(f"{t:14} {na:>10} {nb:>10}   {ta['pedidos'] if ta else '-'} → {tb['pedidos'] if tb else '-'}")
    linhas.append(f"{'média':14} {ra['total']['nota_media']:>10.2f} {rb['total']['nota_media']:>10.2f}   "
                  f"{ra['total']['pedidos']} → {rb['total']['pedidos']}")
    return "\n".join(linhas)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rotulo", default=time.strftime("%Y%m%d-%H%M"))
    ap.add_argument("--so", default="", help="tarefas separadas por vírgula: " + ",".join(TAREFAS))
    ap.add_argument("--modelo", default="", help="modelo principal (PRISMA_IA_MODELO)")
    ap.add_argument("--forte", default="", help="modelo das tarefas fortes (PRISMA_IA_MODELO_FORTE)")
    ap.add_argument("--reservas", default="", help="modelos reserva (PRISMA_IA_RESERVA)")
    ap.add_argument("--pensar", default="", help="raciocínio: rapida=minimal,forte=high")
    ap.add_argument("--reaproveitar", action="store_true", help="não apaga o cache desta rodada (continua de onde parou)")
    ap.add_argument("--comparar", nargs=2, metavar=("A", "B"))
    ap.add_argument("--codigo", default="", help="pasta backend de outro código (para medir o antes)")
    ap.add_argument("--avaliar-juiz", default="", help="modelos candidatos a juiz, separados por vírgula")
    ap.add_argument("--juiz", default="", help="modelo do juiz nesta rodada (PRISMA_IA_JUIZ)")
    ap.add_argument("--sem-exemplos", action="store_true", help="Leitura Fácil sem o exemplo de lista de exercícios")
    args = ap.parse_args(argv)
    if args.juiz:
        os.environ["PRISMA_IA_JUIZ"] = args.juiz
    if args.avaliar_juiz:
        avaliar_juiz([x.strip() for x in args.avaliar_juiz.split(",") if x.strip()])
        return
    if args.comparar:
        print(comparar(*args.comparar))
        return
    if args.modelo:
        os.environ["PRISMA_IA_MODELO"] = os.environ["PRISMA_GEMINI_MODELO"] = args.modelo
    if args.forte:
        os.environ["PRISMA_IA_MODELO_FORTE"] = args.forte
    if args.reservas:
        os.environ["PRISMA_IA_RESERVA"] = args.reservas
    if args.pensar:
        os.environ["BANCO_PENSAR"] = args.pensar
    if args.codigo:
        sys.path.insert(0, str(Path(args.codigo).resolve()))
    import importlib
    ia_mod = importlib.import_module("adaptador.ia")
    if args.pensar and hasattr(ia_mod, "PENSAR"):
        for par in args.pensar.split(","):
            k, v = par.split("=")
            ia_mod.PENSAR[k.strip()] = v.strip()
    if args.sem_exemplos and hasattr(ia_mod, "EXEMPLO_QUESTOES"):
        ia_mod.EXEMPLO_QUESTOES = None
    rodar(args.rotulo, [t for t in args.so.split(",") if t] or None, args.reaproveitar)


if __name__ == "__main__":
    main()
