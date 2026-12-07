"""Relatório do professor (05/11): tudo o que um professor fez na PRISMA, num .zip para levar embora.

Para quê: no fim do piloto, o time manda a cada professor o que ele produziu (e o professor também baixa sozinho,
no painel, quando quiser). Dentro do .zip:
  - relatorio.html : uma página para abrir e imprimir: números, materiais, versões, o que os alunos abriram,
                     estrelas e sugestões (pelo apelido fictício), conceitos conferidos e o que o professor ajustou;
  - materiais.csv  : a mesma informação em planilha (abre no Excel ou no Google Planilhas);
  - versoes/…      : as páginas de cada material (as versões, com as imagens), para usar sem internet.
Nada de dado de saúde: o perfil é por necessidades ("letra grande"), nunca diagnóstico (P10.2).
"""
from __future__ import annotations
from .modelo import n_de

import csv
import html
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path

NOME_VERSAO = {"universal": "Padrão", "ampliada": "Letras grandes", "audio": "Ouvir", "lf2": "Texto mais direto",
               "lf1": "Texto mais direto (nível I)", "combinada": "Do meu jeito", "braille": "Braille"}


def _ler(pasta: Path, nome: str) -> dict:
    try:
        return json.loads((pasta / nome).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def dados(professor: dict, materiais: list[tuple[str, Path]], avaliacoes, aberturas) -> dict:
    """Junta os números. `avaliacoes(id)` e `aberturas(id)` vêm de contas.py (assim este arquivo não abre o banco)."""
    linhas = []
    for id_, pasta in materiais:
        estado, revisao = _ler(pasta, "estado.json"), _ler(pasta, "revisao.json")
        if not estado:
            continue
        lista = avaliacoes(id_)
        notas = [a["estrelas"] for a in lista if a.get("estrelas")]
        perfil = estado.get("perfil") or {}
        trechos = sum(len(v or {}) for v in (perfil.get("trechos_professor") or {}).values())
        conceitos = (revisao.get("conceitos") or {}).get("conferencia") or []
        linhas.append({
            "id": id_, "titulo": revisao.get("titulo") or estado.get("arquivo") or id_, "estado": estado.get("estado", ""),
            "turma": estado.get("turma_nome", ""), "criado": estado.get("criado", ""),
            "publicado": estado.get("publicado", ""), "ia": estado.get("ia", ""),
            "versoes": [k for k, v in (revisao.get("versoes") or {}).items() if v.get("status") == "gerada"],
            "aberturas": aberturas(id_), "avaliacoes": lista,
            "media": round(sum(notas) / len(notas), 1) if notas else None,
            "conceitos_ok": sum(1 for c in conceitos if all((c.get("versoes") or {}).values())),
            "conceitos": len(conceitos), "trechos_do_professor": trechos,
            "pedido_ia": perfil.get("pedido_ia", ""), "pasta": pasta,
        })
    publicados = [m for m in linhas if m["estado"] == "publicado"]
    todas = [a for m in linhas for a in m["avaliacoes"] if a.get("estrelas")]
    return {"professor": professor, "materiais": linhas, "gerado": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "numeros": {"materiais": len(linhas), "publicados": len(publicados),
                        "versoes": sum(len(m["versoes"]) for m in linhas),
                        "aberturas": sum(v.get("vezes", 0) for m in linhas for v in m["aberturas"].values()),
                        "avaliacoes": len(todas),
                        "media": round(sum(a["estrelas"] for a in todas) / len(todas), 1) if todas else None,
                        "ajustes": sum(m["trechos_do_professor"] + (1 if m["pedido_ia"] else 0) for m in linhas)}}


def _num(v) -> str:
    return "–" if v is None else str(v).replace(".", ",")


def pagina(d: dict) -> str:
    e = lambda t: html.escape(str(t if t is not None else ""), quote=True)
    n = d["numeros"]
    cartoes = "".join(f'<div class="num"><strong>{_num(v)}</strong><span>{e(r)}</span></div>' for r, v in [
        ("materiais enviados", n["materiais"]), ("publicados para a turma", n["publicados"]),
        ("versões criadas", n["versoes"]), ("vezes que alunos abriram", n["aberturas"]),
        ("avaliações dos alunos", n["avaliacoes"]), ("média de estrelas", n["media"]),
        ("ajustes seus no texto da IA", n["ajustes"])])
    blocos = []
    for m in d["materiais"]:
        abre = "".join(f"<li>{e(NOME_VERSAO.get(k, k))}: {n_de(v.get('vezes', 0), 'vez', 'vezes')}, {n_de(v.get('alunos', 0), 'aluno', 'alunos')}</li>"
                       for k, v in m["aberturas"].items()) or "<li>Nenhum aluno abriu ainda.</li>"
        sugest = "".join(f"<li><strong>{e(a.get('aluno', 'aluno'))}</strong>: {e(n_de(a['estrelas'], 'estrela', 'estrelas') if a.get('estrelas') else 'sem estrelas')}"
                         + (f". “{e(a['sugestao'])}”" if a.get("sugestao") else "") + "</li>"
                         for a in m["avaliacoes"] if not a.get("pulou")) or "<li>Nenhuma avaliação ainda.</li>"
        versoes = ", ".join(e(NOME_VERSAO.get(v, v)) for v in m["versoes"]) or "nenhuma"
        ajuste = []
        if m["trechos_do_professor"]:
            ajuste.append(f"{n_de(m['trechos_do_professor'], 'trecho reescrito', 'trechos reescritos')} por você")
        if m["pedido_ia"]:
            ajuste.append(f"pedido para a IA: “{e(m['pedido_ia'])}”")
        blocos.append(f"""<section class="material"><h2>{e(m['titulo'])}</h2>
<p class="meta">{e(m['turma'] or 'sem turma')} · {'publicado' if m['estado'] == 'publicado' else e(m['estado'])}
{(' em ' + e(m['publicado'][:10])) if m['publicado'] else ''}</p>
<p><strong>Versões:</strong> {versoes}.</p>
{f"<p><strong>Conceitos-chave:</strong> {m['conceitos_ok']} de {m['conceitos']} continuaram no texto mais direto.</p>" if m['conceitos'] else ''}
{f"<p><strong>O que você ajustou:</strong> {'; '.join(ajuste)}.</p>" if ajuste else ''}
<h3>O que os alunos abriram</h3><ul>{abre}</ul>
<h3>Estrelas e sugestões</h3><ul>{sugest}</ul></section>""")
    prof = d["professor"]
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório PRISMA · {e(prof.get('nome', ''))}</title>
<style>
body {{ font-family: "Atkinson Hyperlegible Next", Verdana, sans-serif; font-size: 19px; line-height: 1.6; color: #1E2235;
  background: #FBF7EE; margin: 0 auto; max-width: 34em; padding: 24px 16px 64px; }}
h1 {{ font-size: 1.8em; line-height: 1.2; margin: 0 0 .3em; }} h2 {{ margin: 0 0 .2em; }} h3 {{ font-size: 1em; margin: 1em 0 .2em; }}
.rotulo {{ font-family: "Departure Mono", monospace; margin: 0; }}
.espectro {{ display: flex; height: 10px; max-width: 16rem; margin: 8px 0 24px; }}
.espectro span {{ flex: 1; }}
.nums {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(9rem, 1fr)); gap: 10px; margin: 0 0 28px; }}
.num {{ background: #fff; border: 3px solid #1E2235; box-shadow: 4px 4px 0 #1E2235; padding: 10px 12px; }}
.num strong {{ display: block; font-size: 1.6em; }} .num span {{ font-size: .85em; }}
.material {{ background: #fff; border: 3px solid #1E2235; box-shadow: 4px 4px 0 #1E2235; padding: 16px 18px; margin: 0 0 22px;
  break-inside: avoid; }}
.meta {{ margin: 0 0 8px; color: #3A3F5C; }} ul {{ margin: 0; padding-left: 1.2em; }}
footer {{ margin-top: 32px; border-top: 3px dotted #1E2235; padding-top: 12px; font-size: .9em; }}
@media print {{ body {{ background: #fff; }} .num, .material {{ box-shadow: none; }} }}
</style></head><body>
<p class="rotulo">Relatório PRISMA · gerado em {e(d['gerado'])}</p>
<h1>O que {e(prof.get('nome', 'você'))} fez na PRISMA</h1>
<div class="espectro" aria-hidden="true"><span style="background:#E5533D"></span><span style="background:#FFAD60"></span>
<span style="background:#FFC93C"></span><span style="background:#7BD389"></span><span style="background:#57B3F9"></span>
<span style="background:#B89AF0"></span></div>
<div class="nums">{cartoes}</div>
{''.join(blocos) or '<p>Nenhum material ainda.</p>'}
<footer>As versões de cada material estão na pasta <strong>versoes</strong> deste arquivo .zip e abrem sem internet.
Os alunos aparecem pelo apelido fictício. Obrigado por testar a PRISMA!</footer>
</body></html>"""


def planilha(d: dict) -> str:
    saida = io.StringIO()
    w = csv.writer(saida, delimiter=";")
    w.writerow(["material", "turma", "estado", "publicado", "versoes", "aberturas", "avaliacoes", "media_estrelas",
                "sugestoes", "conceitos_ok", "trechos_reescritos", "pedido_ia"])
    for m in d["materiais"]:
        w.writerow([m["titulo"], m["turma"], m["estado"], m["publicado"][:10] if m["publicado"] else "",
                    ", ".join(NOME_VERSAO.get(v, v) for v in m["versoes"]),
                    ", ".join(f"{NOME_VERSAO.get(k, k)}: {v.get('vezes', 0)}" for k, v in m["aberturas"].items()),
                    len(m["avaliacoes"]), _num(m["media"]),
                    " | ".join(f"{a.get('aluno', '')}: {a['sugestao']}" for a in m["avaliacoes"] if a.get("sugestao")),
                    f"{m['conceitos_ok']} de {m['conceitos']}" if m["conceitos"] else "", m["trechos_do_professor"],
                    m["pedido_ia"]])
    return "﻿" + saida.getvalue()


def zip_do_professor(d: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("relatorio.html", pagina(d))
        z.writestr("materiais.csv", planilha(d))
        for m in d["materiais"]:
            pasta: Path = m["pasta"]
            nome = "".join(c if c.isalnum() or c in "-_ " else "-" for c in m["titulo"])[:60].strip() or m["id"]
            for arq in pasta.rglob("*"):
                rel = arq.relative_to(pasta)
                if arq.is_file() and (arq.suffix.lower() in (".html", ".txt") or rel.parts[0] == "imagens") \
                        and arq.name not in ("estado.json", "revisao.json", "descricoes.json"):
                    z.write(arq, f"versoes/{nome} ({m['id'][:4]})/{rel.as_posix()}")
    return buf.getvalue()
