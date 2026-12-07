"""Junta tudo: arquivo da aula + perfil do aluno -> versões adaptadas + fila de revisão."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import progresso
from . import cache, leitor_pdf, leitores, regras, renderizador, transformacoes as t
from . import ia as ia_mod
from .modelo import Documento
from .modelo import n_de

SAIDA_PADRAO = Path(__file__).resolve().parents[1] / "saida"

# Qual necessidade/preferência do perfil pede qual versão do manual (ver "versoes_geradas").
# Quando o time quiser, isto pode migrar para o padroes.json.
PEDE_VERSAO = {
    "baixa_visao": "ampliada", "fonte_ampliada": "ampliada",
    "leitura_facil": "lf2", "alfabetizacao": "lf2",
    "audio": "audio",
    "braille": "braille",
}
PRECISA_IA = {"lf1", "lf2"}
ROTULO_VERSAO = {"lf1": "Leitura Fácil I", "lf2": "Leitura Fácil II"}
NOME_VERSAO = {**ROTULO_VERSAO, "universal": "Padrão", "ampliada": "Ampliada", "audio": "Ouvir",
               "combinada": "Do meu jeito", "braille": "Braille"}
# Que ajuste da página "Do meu jeito" cada necessidade liga na primeira vez (o aluno muda quando quiser).
AJUSTE_DA_NECESSIDADE = {
    "baixa_visao": ["grande", "contraste"], "daltonismo": ["simbolos"], "leitura_facil": ["direto"],
    "audio": ["ouvir"], "instrucoes_em_etapas": ["passos"], "um_pedaco_por_vez": ["passos"],
    "mais_espaco": ["espaco"], "libras": ["libras"],
}


def ajustes_do_perfil(perfil: dict | None) -> list[str]:
    saida: list[str] = []
    for item in (perfil or {}).get("necessidades", []) + (perfil or {}).get("preferencias", []):
        for a in AJUSTE_DA_NECESSIDADE.get(item, []):
            if a not in saida:
                saida.append(a)
    return saida


def versoes_do_perfil(perfil: dict | None) -> list[str]:
    pedidas = ["universal", "combinada"]
    if perfil:
        for item in perfil.get("necessidades", []) + perfil.get("preferencias", []):
            v = PEDE_VERSAO.get(item)
            if v and v not in pedidas:
                pedidas.append(v)
    return pedidas


def pede_simbolos(perfil: dict | None) -> bool:
    """Símbolos desenhados por cima das imagens coloridas: só quando algum aluno da turma tem
    "Cor sempre com símbolo" (daltonismo). Decisão do time em 31/10: sem esse aluno, a imagem fica limpa."""
    return bool(perfil) and "daltonismo" in (perfil.get("necessidades") or []) + (perfil.get("preferencias") or [])


def _identificador(nome: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", nome.lower()).strip("-") or "material"


def preparar(caminho: Path, manual: dict, ia=None, modelo_audio: str = "small",
             descricoes: dict | None = None, perfil: dict | None = None) -> tuple[Documento, Path]:
    """Lê o arquivo (usando o cache se já foi lido) e aplica as regras comuns a todos."""
    # "leitor-v2": leitor de PDF com matemática e cor (31/10). Mudou o leitor, o cache antigo não serve mais.
    # v7 (04/11): ligadura dentro da letra, faixa do cabeçalho vira rótulo, subtítulo menor, índices da legenda,
    # tabelas de verdade.
    # a leitura de áudio, vídeo e PDF escaneado depende da IA: cada IA tem a sua leitura guardada
    quem = ""
    if ia is not None:
        quem = ia_mod._quem(ia, "audio" if caminho.suffix.lower() in leitores.EXT_MIDIA else "imagem")
    chave = cache.arquivo(caminho, extras=modelo_audio + "|leitor-v34|" + quem)   # v34 (07/12): figura recortada nítida na largura da coluna, página da imagem; v17 (06/12, 2ª): parágrafo em maiúsculas vira frase; v16: ITA e desenho técnico (convenções, colunas, ê justificado, índice junto da figura, quadro de fotos); v15 (06/12): enunciado numerado em letra maior não é título; v14 (06/12): ligadura "ﬁ" de um caractere vira "fi"; v13 (06/11): fontes do LaTeX
    pasta = cache.pasta_de(chave)
    guardado = cache.ler(chave, "documento")
    if guardado:
        doc = Documento.de_dict(guardado)
        progresso.anotar("Arquivo já lido antes: usei a leitura guardada.")
    else:
        progresso.etapa("Lendo o arquivo" + (" e transcrevendo o áudio" if caminho.suffix.lower() in leitores.EXT_MIDIA else ""))
        doc = leitores.ler(caminho, pasta, modelo_audio, ia)
        cache.gravar(chave, "documento", doc.para_dict())

    # descrições escritas pelo professor (chave = caminho da imagem, ex.: "imagens/img-001.png")
    for b in doc.blocos:
        if b.tipo == "imagem" and descricoes and descricoes.get(b.arquivo, "").strip():
            b.alt, b.origem_alt = descricoes[b.arquivo].strip(), "professor"

    # P4: se a IA falhar (sem internet, limite...), a imagem fica "sem descrição" e o professor é avisado
    erros_ia: list[str] = []

    faltam = [b for b in doc.blocos if b.tipo == "imagem" and not b.alt]
    if ia and faltam:
        progresso.etapa(f"Descrevendo {n_de(len(faltam), 'imagem', 'imagens')} com a IA", len(faltam))

    def descrever(arquivo: str, contexto: str = "") -> str | None:
        if not ia or erros_ia:             # a IA já falhou neste envio: não fica esperando imagem por imagem
            progresso.passo()
            return None
        try:
            texto = ia_mod.descrever_imagem(ia, pasta / arquivo, colorida=arquivo in doc.figuras_coloridas,
                                            contexto=leitor_pdf.para_fala(contexto) if contexto else "")
            progresso.passo(f"Imagem {Path(arquivo).name} descrita.")
            return texto
        except ia_mod.ErroIA as erro:
            if not erros_ia:
                erros_ia.append(erro)
            progresso.passo(f"Imagem {Path(arquivo).name}: fica para você descrever.")
            return None

    doc = t.arrumar_estrutura(doc)                    # sumário, subtítulos numerados, marcadores (P6)
    doc = t.linhas_de_resposta(doc)                   # pontilhado vira espaço de resposta (antes da IA)
    doc = t.cor_com_simbolo(doc)                      # P1
    if pede_simbolos(perfil):
        _simbolos_nas_imagens(doc, pasta)             # P1.1 dentro das imagens: só se a turma marcou "Cor sempre com símbolo"
    doc = t.instrucoes_em_etapas(doc)                 # P6
    doc = t.sinalizar_linguagem_figurada(doc)         # P6 (só avisa)
    doc = t.imagens_com_descricao(doc, descrever)     # P4
    doc = t.quadro_hoje_vamos(doc, regras.maximo_etapas_hoje_vamos(manual))  # P6.1
    if erros_ia:                                     # o detalhe vai para o diário do time; o professor lê o que fazer
        from . import diario_erros
        doc.pendencias.append("P4.2: para a PRISMA escrever as descrições das imagens, use \"Gerar as versões de "
                              "novo\" daqui a pouco. Se preferir, escreva você mesmo abaixo ("
                              + diario_erros.para_pessoa("descrever imagens", erros_ia[0]) + ").")
    return doc, pasta


def _simbolos_nas_imagens(doc, pasta: Path) -> None:
    """Imagem colorida ganha uma cópia com símbolos sobre cada cor e a legenda (P1.1)."""
    from .simbolos_imagem import marcar_cores
    marcadas = 0
    for b in doc.blocos:
        if b.tipo != "imagem" or not b.colorida or not (pasta / b.arquivo).exists():
            continue
        destino = Path(b.arquivo).with_name(Path(b.arquivo).stem + "-cores.png").as_posix()
        try:
            cores = marcar_cores(pasta / b.arquivo, pasta / destino)
        except Exception:                       # imagem estranha: fica sem símbolos, o professor já foi avisado (P1.2)
            cores = []
        if cores:
            b.arquivo_cores, b.cores_imagem = destino, cores
            marcadas += 1
    if marcadas:
        doc.aplicados.append(
            f"P1.1 Cor nunca sozinha: {n_de(marcadas, 'imagem colorida ganhou', 'imagens coloridas ganharam')} símbolos sobre cada cor e uma legenda.")


def _origem_imagem(b) -> str:
    if not b.alt:
        return "pendente"
    return b.origem_alt or "original"


_PLURAL = re.compile(r"(\w+)\((s|es|ns|ões|m)\)")


def mensagem_legivel(texto: str) -> str:
    """Mensagem para o professor: fórmulas sem marcação e "imagem(ns)" no número certo ("1 imagem", "3 imagens")."""
    texto = leitor_pdf.para_leitura(texto)

    def concorda(m):
        antes = texto[max(0, m.start() - 40):m.start()]
        numeros = re.findall(r"(?<![\d.])(\d+)(?![\d.])", antes)   # "P6.2" não conta
        palavra, fim = m.group(1), m.group(2)
        if numeros and numeros[-1] == "1":
            return palavra
        if fim == "ns":
            return palavra[:-1] + "ns" if palavra.endswith("m") else palavra + "ns"
        if fim == "ões":
            return palavra[:-3] + "ções" if palavra.endswith("ção") else palavra[:-2] + "ões"
        return palavra + fim
    return _PLURAL.sub(concorda, texto)


def _contexto_ia(doc) -> str:
    """G5 (05/12): a IA sabe para quem escreve (disciplina, série, tipo de material)."""
    tipo = "lista de exercícios" if sum(1 for b in doc.blocos if getattr(b, "tipo", "") in ("questao", "item")) >= 3 \
        or len(re.findall(r"(?m)^\s*\d{1,2}\s*[.)-]", "\n".join(getattr(b, "texto", "") or "" for b in doc.blocos))) >= 3 \
        else "texto de aula"
    partes = [p for p in (getattr(doc, "rotulo", "") or "", getattr(doc, "titulo", "") or "", tipo) if p]
    return "; ".join(partes)


def adaptar(caminho: Path, perfil: dict | None = None, saida: Path = SAIDA_PADRAO,
            ia=None, modelo_audio: str = "small", descricoes: dict | None = None,
            nome_pasta: str | None = None) -> dict:
    caminho = Path(caminho)
    manual = regras.carregar_manual()
    doc, pasta_trabalho = preparar(caminho, manual, ia, modelo_audio, descricoes, perfil)
    # Gabarito (06/12): achado antes de tudo; se o professor pediu para separar, sai de TODAS as versões dos alunos
    from . import atividade
    achado = atividade.achar_gabarito(doc)
    if (perfil or {}).get("separar_gabarito") and achado["achado"]:
        atividade.tirar_gabarito(doc, achado["indices"])

    pasta = Path(saida) / (nome_pasta or _identificador(caminho.stem))
    pasta.mkdir(parents=True, exist_ok=True)

    versoes: dict[str, dict] = {}
    extra_aplicados: list[str] = []
    extra_pendencias: list[str] = []
    limites_p31 = regras.limites(manual, "P3.1")          # [20, 15, 10]: todos, nível II, nível I
    lista_conceitos: list[str] = []
    origem_conceitos = ""
    conferencia: dict[str, dict] = {}
    if ia and any(v in PRECISA_IA for v in versoes_do_perfil(perfil)):
        from . import conceitos as conceitos_mod
        progresso.etapa("Listando os conceitos-chave que não podem sumir")
        try:
            lista_conceitos, origem_conceitos = conceitos_mod.escolher(doc, (perfil or {}).get("conceitos"), ia)
        except Exception as erro:              # a lista é uma ajuda: sem ela, a Leitura Fácil sai mesmo assim
            from . import diario_erros
            diario_erros.registrar("conceitos-chave", erro)

    docs_diretos: dict[str, Documento] = {}
    def _gerar_versao(v: str):
        """Gera o HTML de uma versão (ou None quando ela fica pendente ou falhou com aviso)."""
        nonlocal extra_aplicados, extra_pendencias
        if v in PRECISA_IA:
            if not ia:
                versoes[v] = {"status": "pendente_ia",
                              "motivo": "Esta versão precisa da IA, e nenhuma IA foi escolhida neste computador."}
                return None
            maximo = int(limites_p31[1] if v == "lf2" else limites_p31[2])
            try:
                versao_doc = t.leitura_facil(
                    doc, v, lambda textos, refazer=False, obrigatorios=None, v=v, m=maximo:
                    ia_mod.leitura_facil(ia, textos, v, m, refazer, obrigatorios, (perfil or {}).get("pedido_ia", ""),
                                         _contexto_ia(doc)),
                    maximo, lista_conceitos, ((perfil or {}).get("trechos_professor") or {}).get(v))
                for c in versao_doc.conceitos:
                    conferencia.setdefault(c["termo"], {})[v] = c["ok"]
            except ia_mod.ErroIA as erro:
                from . import diario_erros
                ref = diario_erros.para_pessoa(f"{NOME_VERSAO.get(v, v)} de {caminho.name}", erro)
                versoes[v] = {"status": "falhou", "motivo": f"Esta versão não saiu agora ({ref}). "
                                                            "Use \"Gerar as versões de novo\" em alguns minutos."}
                progresso.anotar(f"{NOME_VERSAO.get(v, v)} não saiu: {erro}", "erro")
                return None
            extra_aplicados += versao_doc.aplicados[len(doc.aplicados):]
            extra_pendencias += versao_doc.pendencias[len(doc.pendencias):]
            docs_diretos[v] = versao_doc
            return renderizador.para_html(versao_doc, "padrao", manual, pasta_trabalho, pasta, versao=v)
        elif v == "audio":
            extra_aplicados.append("P5: versão para ouvir criada (lê o texto em voz alta pelo navegador).")
            return renderizador.para_html(doc, "padrao", manual, pasta_trabalho, pasta, audio=True, versao=v)
        else:
            return renderizador.para_html(doc, "ampliada" if v == "ampliada" else "padrao",
                                          manual, pasta_trabalho, pasta, versao=v)

    for v in versoes_do_perfil(perfil):
        if v in ("combinada", "braille"):
            continue                                   # saem no fim, juntando as outras
        progresso.etapa(f"Gerando a versão {NOME_VERSAO.get(v, v)}")
        try:
            html = _gerar_versao(v)
        except Exception as erro:              # uma versão com problema não derruba as outras (a Padrão sim)
            if v == "universal":
                raise
            from . import diario_erros
            ref = diario_erros.para_pessoa(f"versão {v} de {caminho.name}", erro)
            versoes[v] = {"status": "falhou", "motivo": f"Esta versão não saiu agora ({ref}). Use \"Gerar as versões de novo\"."}
            progresso.anotar(f"{NOME_VERSAO.get(v, v)} não saiu ({ref}).", "erro")
            continue
        if html is None:
            continue
        (pasta / f"{v}.html").write_text(html, encoding="utf-8")
        versoes[v] = {"status": "gerada", "arquivo": f"{v}.html"}

    # Desafios para ir além (altas habilidades): "diferencie, não acrescente"
    desafios: list[dict] = []
    texto_desafios = "\n".join(b.texto if b.tipo in ("titulo", "paragrafo") else " ".join(b.itens).replace("\t", " ")
                                for b in doc.blocos if b.tipo in ("titulo", "paragrafo", "lista", "etapas", "tabela"))
    if ia and "desafio" in (perfil or {}).get("necessidades", []) and len(texto_desafios.split()) < 40:
        # material quase só de imagem: sem texto não há do que partir (não é falha da IA, 05/11)
        extra_aplicados.append("Desafios para ir além: o material tem pouco texto para propor desafios. "
                               "Depois de descrever as imagens, use \"Gerar as versões de novo\".")
    elif ia and "desafio" in (perfil or {}).get("necessidades", []):
        progresso.etapa("Propondo desafios para ir além")
        try:
            desafios = ia_mod.desafios(ia, texto_desafios)
        except Exception as erro:
            from . import diario_erros
            diario_erros.registrar('desafios', erro)        # o detalhe técnico fica no diário do time
            extra_pendencias.append("Desafios para ir além: ficam para a próxima geração. Use \"Gerar as versões "
                                    "de novo\" quando quiser recebê-los.")
        if desafios:
            extra_pendencias.append(f"Desafios para ir além: a IA propôs {len(desafios)}. Leia antes de aprovar.")

    # Vídeo em cartões (06/12): material criado pela PRISMA a partir de um roteiro aprovado pelo professor
    if (perfil or {}).get("video"):
        try:
            from . import criacao
            (pasta / "video.html").write_text(criacao.video_html(perfil["video"]), encoding="utf-8")
            versoes["video"] = {"status": "gerada", "arquivo": "video.html"}
            extra_pendencias.append("Vídeo: assista inteiro antes de aprovar (texto de tela, desenho e narração).")
        except Exception as erro:
            from . import diario_erros
            diario_erros.registrar("video", erro)
            versoes["video"] = {"status": "falhou", "motivo": "O vídeo não saiu agora. Use \"Gerar as versões de novo\"."}

    # Guia para a família (P10.4, 06/12): o professor pode reescrever; sem texto do professor, a IA propõe
    guia_familia = ((perfil or {}).get("guia_familia_professor") or "").strip()
    origem_guia = "professor" if guia_familia else ""
    if not guia_familia and ia and len(texto_desafios.split()) >= 40:
        progresso.etapa("Escrevendo o guia para a família")
        try:
            guia_familia = ia_mod.guia_familia(ia, texto_desafios)
            origem_guia = "ia" if guia_familia else ""
        except Exception as erro:
            from . import diario_erros
            diario_erros.registrar('guia_familia', erro)
        if guia_familia:
            extra_pendencias.append("Guia para a família: leia o texto proposto antes de aprovar (você pode reescrever).")

    # Do meu jeito: junta tudo numa página, e cada aluno liga o que ajuda
    progresso.etapa("Gerando a versão Do meu jeito")
    direto = docs_diretos.get("lf2") or docs_diretos.get("lf1")
    try:
        extras = _extras_html((perfil or {}).get("sinais") or {}, desafios)
        html = renderizador.para_html_combinado(doc, direto, manual, pasta_trabalho, pasta, extras)
        (pasta / "combinada.html").write_text(html, encoding="utf-8")
        combinada = {"status": "gerada", "arquivo": "combinada.html"}
        extra_aplicados.append("P5: versão Do meu jeito criada (texto direto, ouvir, um pedaço por vez, mais espaço, "
                               "letra grande, contraste e Libras numa página só; cada aluno liga o que ajuda).")
    except Exception as erro:
        from . import diario_erros
        combinada = {"status": "falhou", "motivo": f"Não saiu agora ({diario_erros.para_pessoa('Do meu jeito', erro)})."}
    versoes = {"universal": versoes.pop("universal"), "combinada": combinada, **versoes}

    # Braille: arquivo para o Braille Fácil + prévia
    if "braille" in versoes_do_perfil(perfil):
        from . import braille
        progresso.etapa("Preparando o arquivo para o Braille Fácil")
        try:
            (pasta / "braille.txt").write_bytes(braille.para_braille_facil(doc).encode("cp1252", errors="replace"))
            (pasta / "braille.html").write_text(braille.pagina_previa(doc, "braille.txt"), encoding="utf-8")
            versoes["braille"] = {"status": "gerada", "arquivo": "braille.html"}
            extra_pendencias.append("Braille: o arquivo está pronto para o Braille Fácil. A transcrição final e a "
                                    "impressão são do CAP ou do AEE; confira as anotações de fórmulas e imagens.")
        except Exception as erro:
            from . import diario_erros
            versoes["braille"] = {"status": "falhou", "motivo": f"Não saiu agora ({diario_erros.para_pessoa('braille', erro)})."}

    # Responder na tela, gabarito do professor, selo e kit de estudo (06/12)
    progresso.etapa("Preparando onde responder e o gabarito")
    try:
        extra_atividade = atividade.finalizar(pasta, doc, perfil, ia, versoes, extra_pendencias, achado)
    except Exception as erro:              # é um extra: as versões já estão prontas
        from . import diario_erros
        diario_erros.registrar("atividade", erro)
        extra_atividade = {}

    # o professor lê as mensagens como texto comum: fórmula legível (x⁴, a₁) e plural certo (06/11)
    aplicados = list(dict.fromkeys(mensagem_legivel(m) for m in doc.aplicados + extra_aplicados))
    pendencias = list(dict.fromkeys(mensagem_legivel(m) for m in doc.pendencias + extra_pendencias))
    # P4.1: imagem sem descrição bloqueia a publicação
    bloqueios = [p for p in pendencias if p.startswith("P4.1")]
    # material criado COMO vídeo: o vídeo é o principal, vem primeiro e em destaque (07/12)
    if (versoes.get("video") or {}).get("status") == "gerada":
        versoes = {"video": versoes.pop("video"), **versoes}
    revisao = {
        "material": doc.origem,
        "titulo": doc.titulo,
        "aluno": (perfil or {}).get("aluno"),
        "status": "aguardando_aprovacao_do_professor",   # P10.1: nada chega ao aluno sem aprovar
        "pode_publicar": not bloqueios,
        "bloqueios": bloqueios,
        "versoes": versoes,
        "imagens": [{"arquivo": b.arquivo, "alt": b.alt or "", "origem": _origem_imagem(b)}
                    for b in doc.blocos if b.tipo == "imagem"],
        "ajustes": ajustes_do_perfil(perfil),
        "desafios": desafios,
        "guia_familia": {"texto": guia_familia, "origem": origem_guia},
        # o professor revisa o texto mais direto trecho por trecho e pode reescrever (05/11)
        "trechos": {v: getattr(d, "trechos", []) for v, d in docs_diretos.items()},
        "pedido_ia": (perfil or {}).get("pedido_ia", ""),
        "conceitos": {"lista": lista_conceitos, "origem": origem_conceitos,
                      "conferencia": [{"termo": k, "versoes": vs} for k, vs in conferencia.items()]},
        "transformacoes_aplicadas": aplicados,
        "pendencias_para_o_professor": pendencias,
        "destaque": "video" if (versoes.get("video") or {}).get("status") == "gerada" else "",
        **extra_atividade,
    }
    tmp = pasta / ".revisao.json.tmp"                 # troca de uma vez: o site pode estar lendo agora
    tmp.write_text(json.dumps(revisao, ensure_ascii=False, indent=2), encoding="utf-8")
    import os
    os.replace(tmp, pasta / "revisao.json")
    revisao["pasta"] = str(pasta)
    return revisao


def _extras_html(sinais: dict, desafios: list[dict]) -> str:
    """Quadros que entram no fim da página Do meu jeito: sinais em Libras (links do professor) e desafios."""
    import html as h
    partes = []
    links = [(t, u) for t, u in sinais.items() if isinstance(u, str) and u.startswith(("https://", "http://"))]
    if links:
        partes.append('<aside class="quadro" aria-labelledby="t-sinais"><h2 id="t-sinais">Sinais em Libras</h2><ul>'
                      + "".join(f'<li><a href="{h.escape(u)}" target="_blank" rel="noopener">{h.escape(t)}</a></li>'
                                for t, u in links) + "</ul></aside>")
    if desafios:
        partes.append('<aside class="quadro desafios" aria-labelledby="t-desafios"><h2 id="t-desafios">Para ir além</h2>'
                      + "".join(f"<h3>{h.escape(d['titulo'])}</h3><p>{h.escape(d['proposta'])}</p>" for d in desafios)
                      + "</aside>")
    return "\n".join(partes)
