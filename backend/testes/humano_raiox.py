"""Uma pessoa seguindo as dicas do raio-x ao pé da letra (06/12, pedido do Gabriel).

`corrigir(html, resultado)` usa SÓ o que o raio-x mostrou (detalhe, exemplos e "como corrigir") para mudar a página,
como faria quem entregou um site, leu o relatório e quer melhorar. Se a dica não disser onde mexer, esta pessoa não
consegue corrigir, e o teste mostra a dica que precisa melhorar.
"""
import re

TEXTO_DA_IMAGEM = ("<p>" + " ".join(["Questão de exemplo: leia o enunciado e responda com as suas palavras."] * 30) + "</p>")


def _sem_decl(html: str, exemplo: str) -> str:
    """Apaga a declaração do exemplo "seletor { propriedade: valor }"."""
    m = re.search(r"\{\s*(.+?)\s*\}", exemplo)
    if not m:
        return html
    return html.replace(m.group(1) + ";", "").replace(m.group(1), "")


def corrigir(html: str, resultado: dict) -> tuple[str, list[str]]:
    feitos, sem_jeito = html, []
    for item in resultado["itens"]:
        if item["ok"] or item.get("nao_se_aplica"):
            continue
        t, ex, como = item["titulo"], item["exemplos"], item["como_corrigir"]
        antes = feitos
        if t.startswith("Imagens com texto"):
            for src in ex:
                feitos = re.sub(r'(<img[^>]*src="' + re.escape(src) + r'"[^>]*?)\s+alt="[^"]*"', r"\1", feitos)
                feitos = feitos.replace(f'src="{src}"', f'src="{src}" alt="Desenho da aula: a escola e a professora"')
        elif t.startswith("Links"):
            for vago in ex:
                if vago.startswith("<a href="):
                    alvo = vago.split(">")[0]
                    feitos = feitos.replace(alvo + ">", alvo + ' aria-label="Página inicial">', 1)
                    continue
                feitos = re.sub(r">\s*" + re.escape(vago) + r"\s*<", ">Abrir a lista de exercícios da semana<", feitos, flags=re.I)
            feitos = re.sub(r'\s(?:title|aria-label)="(?:link|aqui|clique aqui)"', "", feitos, flags=re.I)
        elif t.startswith("Zoom"):
            for e in ex:
                if e.startswith("<meta"):
                    feitos = re.sub(r",?\s*(user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?)", "", feitos)
                else:
                    feitos = _sem_decl(feitos, e)
        elif t.startswith("Som e vídeo"):
            feitos = re.sub(r"\sautoplay\b", "", feitos)
            for e in ex:
                if ".play(" in e:
                    feitos = feitos.replace(e, "")
        elif t.startswith("Letra de tamanho"):
            for e in ex:
                m = re.search(r"font-size:\s*([^ }]+)", e)
                if m:
                    feitos = feitos.replace(f"font-size: {m.group(1)}", "font-size: 1rem").replace(f"font-size:{m.group(1)}", "font-size: 1rem")
        elif t.startswith("Sem frases inteiras"):
            for e in ex:
                if "{" in e:
                    feitos = _sem_decl(feitos, e)
                else:                               # cada palavra em maiúsculas mostrada vira letra normal
                    for palavra in set(re.findall(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇ\-]{2,}\b", e)):
                        feitos = re.sub(r"(>[^<]*?)\b" + re.escape(palavra) + r"\b", lambda m: m.group(1) + palavra.capitalize(), feitos)
        elif t == "Título da página":
            feitos = re.sub(r"(<head[^>]*>)", r"\1<title>Colégio: avisos da semana</title>", feitos, 1)
        elif t.startswith("Títulos em ordem"):
            trocas = [tuple(map(int, re.findall(r"h(\d)", e))) for e in ex if e.startswith("troque")]
            marca = {de: f"@@H{para}@@" for de, para in trocas}          # troca tudo de uma vez, sem cascata
            for de, alvo in marca.items():
                feitos = re.sub(rf"<(/?)h{de}\b", lambda m, a=alvo: "<" + m.group(1) + a, feitos)
            feitos = re.sub(r"@@H(\d)@@", r"h\1", feitos)
            if any(e.startswith("acrescente um <h1>") for e in ex):
                feitos = re.sub(r"(<body[^>]*>)", r"\1<h1>Página da turma</h1>", feitos, 1)
        elif t.startswith("Campos de formulário"):
            for k, e in enumerate(ex):
                if e[:-1] in feitos:
                    feitos = feitos.replace(e[:-1], f'<label for="campo{k}">Campo {k + 1}</label>' + e[:-1] + f' id="campo{k}"', 1)
        elif t.startswith("Botões com nome"):
            for e in ex:
                m = re.search(r"o (\d+)º botão", e)
                if m:                                         # conta os botões da página, como a pessoa faria
                    n, achados = int(m.group(1)), list(re.finditer(r"<button\b", feitos))
                    if len(achados) >= n:
                        pos = achados[n - 1].end()
                        feitos = feitos[:pos] + ' aria-label="Menu"' + feitos[pos:]
                elif e[:-1] in feitos:
                    feitos = feitos.replace(e[:-1], e[:-1] + ' aria-label="Menu"', 1)
        elif t.startswith("Vídeos com legenda"):
            for e in ex:
                feitos = re.sub(re.escape(e[:-1]) + r"([^>]*)>", lambda m: m.group(0) + '<track kind="captions" src="legenda.vtt" srclang="pt">', feitos, 1)
        elif t.startswith("Quadros embutidos"):
            for e in ex:
                feitos = feitos.replace(e[:-1], e[:-1] + ' title="Vídeo da aula"', 1)
        elif t.startswith("Frases curtas"):
            for e in ex:
                inicio = e.rstrip("…")[:60]
                i = feitos.find(inicio)
                if i >= 0:
                    fim = feitos.find(".", i)
                    frase = feitos[i:fim]
                    nova = re.sub(r",\s+(\w)", lambda m: ". " + m.group(1).upper(), frase)  # divide nas vírgulas
                    feitos = feitos[:i] + nova + feitos[fim:]
        elif t.startswith("Contraste"):
            for e in ex:                         # troca a cor SÓ na regra mostrada, pela cor sugerida
                m = re.match(r"(.+?) \{ color: (#[0-9A-Fa-f]{3,6}) \}.*troque a cor para (#[0-9A-Fa-f]{6})", e)
                if m:
                    sel, velha, nova = m.groups()
                    i = feitos.find(sel + " {")
                    j = feitos.find("}", i)
                    if i >= 0:
                        feitos = feitos[:i] + re.sub(r"(?<![-\w])color\s*:\s*" + re.escape(velha), "color: " + nova, feitos[i:j], flags=re.I) + feitos[j:]
        elif t.startswith("Conteúdo em texto"):
            feitos = feitos.replace("</main>", TEXTO_DA_IMAGEM + "</main>", 1) if "</main>" in feitos \
                else feitos.replace("</body>", TEXTO_DA_IMAGEM + "</body>", 1)
        elif t.startswith("Texto alinhado"):
            feitos = re.sub(r"text-align\s*:\s*justify", "text-align: left", feitos)
        elif t.startswith("Sem abreviações"):
            for ab in re.findall(r"Abreviações: (.+)\.", item["detalhe"])[0].split(", "):
                feitos = re.sub(re.escape(ab), "por exemplo" if ab.startswith("ex") else "e outros", feitos, flags=re.I)
        elif t.startswith('Atalho "pular'):
            feitos = re.sub(r"(<body[^>]*>)", r'\1<a class="pular" href="#conteudo">Pular para o conteúdo</a>', feitos, 1)
        elif t.startswith("Idioma"):
            feitos = re.sub(r"<html(?![^>]*lang=)", '<html lang="pt-BR"', feitos, 1)
        if feitos == antes:
            sem_jeito.append(t)
    return feitos, sem_jeito
