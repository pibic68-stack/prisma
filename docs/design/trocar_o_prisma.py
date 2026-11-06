"""PRISMA é feminino: "a PRISMA" (a plataforma). Troca "o/do/no/pelo/ao PRISMA" por "a/da/na/pela/à PRISMA".

    python docs/design/trocar_o_prisma.py web            (mostra o que mudaria)
    python docs/design/trocar_o_prisma.py web --gravar   (grava)

Só troca artigo e preposição colados em "PRISMA" (maiúsculo). Depois, revise a concordância à mão:
o script lista as linhas com palavras masculinas logo depois ("a PRISMA está pronto" → "pronta").
Não mexe em arquivos gerados (PDFs, web/prisma-instrucoes/index.html) nem em vendor/.
"""
import re
import sys
from pathlib import Path

TROCA = {"o": "a", "O": "A", "do": "da", "Do": "Da", "no": "na", "No": "Na",
         "pelo": "pela", "Pelo": "Pela", "ao": "à", "Ao": "À", "um": "uma", "Um": "Uma"}
PADRAO = re.compile(r"\b(o|O|do|Do|no|No|pelo|Pelo|ao|Ao|um|Um)(\s+)PRISMA\b")
SUSPEITAS = re.compile(r"PRISMA\b[^.<\"'\n]{0,40}?\b(pronto|ligado|desligado|aberto|fechado|novo|conectado|instalado|"
                       r"feito|criado|preparado|sozinho|ocupado|parado|gratuito|pensado|usado|atualizado|"
                       r"rodando no|disponível para ele|ele)\b")
EXTENSOES = {".html", ".js", ".py", ".md", ".css", ".json", ".bat", ".txt"}
PULAR = ("vendor", "prisma-instrucoes/index.html", "__pycache__", "node_modules", "prompts/conversas")


def arquivos(raiz):
    if Path(raiz).is_file():
        yield Path(raiz)
        return
    for p in Path(raiz).rglob("*"):
        if p.is_file() and p.suffix in EXTENSOES and not any(s in p.as_posix() for s in PULAR):
            yield p


def main():
    raiz, gravar = sys.argv[1], "--gravar" in sys.argv
    total = 0
    for p in arquivos(raiz):
        texto = p.read_text(encoding="utf8")
        novo, n = PADRAO.subn(lambda m: TROCA[m.group(1)] + m.group(2) + "PRISMA", texto)
        if n:
            total += n
            print(f"{p}: {n}")
            if gravar:
                p.write_text(novo, encoding="utf8", newline="")
        for i, linha in enumerate(novo.splitlines(), 1):
            if SUSPEITAS.search(linha):
                print(f"   revisar concordância {p}:{i}: {linha.strip()[:140]}")
    print("total:", total, "(gravado)" if gravar else "(só mostrando)")


if __name__ == "__main__":
    main()
