"""Inspeção do arquivo enviado (10/12): antes da leitura de verdade, conferir se o arquivo é o que diz ser e se não
foi feito para travar a PRISMA.

Duas camadas:
1. Conferência rápida, sem abrir o conteúdo: tamanho, assinatura (os primeiros bytes batem com a extensão) e, no
   PowerPoint (que por dentro é um zip), quantos arquivos tem, quanto ocupa aberto, compressão exagerada
   (zip-bomba), macro, caminho estranho e XML com "entidades" (a bomba de XML).
2. Leitura de ensaio em OUTRO processo, com tempo limite: abre o PDF, o PowerPoint ou a foto e passa por todas as
   páginas e imagens. Se o ensaio travar, estourar o tempo ou cair, o arquivo é recusado e a PRISMA segue no ar.

Quem enviou recebe uma frase curta, sem detalhe técnico. O detalhe vai para o diário de erros (Administração).
Rodar à mão:  python -m adaptador.inspecao arquivo.pdf
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

PASTA_BACKEND = Path(__file__).resolve().parents[1]
TEMPO_ENSAIO = float(os.environ.get("PRISMA_INSPECAO_SEGUNDOS", "60"))

MAX_PAGINAS = 600                      # PDF ou slides
MAX_IMAGENS = 4000                     # imagens no arquivo inteiro
MAX_PIXELS = 80_000_000                # uma imagem (uma foto de 48 megapixels passa; uma "bomba" de 30000x30000 não)
MAX_ARQUIVOS_ZIP = 5000
MAX_ABERTO_ZIP = 1_500_000_000         # 1,5 GB depois de aberto
MAX_TEXTO = 20 * 1024 * 1024           # .txt e .md

RECUSA = "Este arquivo não parece seguro para abrir aqui"


# ---------------------------------------------------------------- 1. conferência rápida

def _assinatura_ok(ext: str, inicio: bytes) -> bool:
    if ext == ".pdf":
        return b"%PDF-" in inicio[:1024]
    if ext == ".pptx":
        return inicio.startswith(b"PK\x03\x04")
    if ext in (".jpg", ".jpeg"):
        return inicio.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return inicio.startswith(b"\x89PNG\r\n\x1a\n")
    if ext == ".webp":
        return inicio[:4] == b"RIFF" and inicio[8:12] == b"WEBP"
    if ext == ".wav":
        return inicio[:4] == b"RIFF" and inicio[8:12] == b"WAVE"
    if ext == ".ogg":
        return inicio.startswith(b"OggS")
    if ext == ".mp3":
        return inicio.startswith(b"ID3") or (len(inicio) > 1 and inicio[0] == 0xFF and inicio[1] & 0xE0 == 0xE0)
    if ext in (".mp4", ".mov", ".m4a"):
        return any(m in inicio[:64] for m in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip"))
    if ext in (".mkv", ".webm"):
        return inicio.startswith(b"\x1a\x45\xdf\xa3")
    if ext in (".txt", ".md"):
        return b"\x00" not in inicio           # texto não tem byte zero (programa disfarçado de .txt tem)
    return True


def problema_no_zip(z: zipfile.ZipFile, max_arquivos: int = MAX_ARQUIVOS_ZIP,
                    max_aberto: int = MAX_ABERTO_ZIP) -> str | None:
    """Zip-bomba e caminho estranho. Serve para o PowerPoint e para a cópia de segurança."""
    itens = z.infolist()
    if len(itens) > max_arquivos:
        return f"tem {len(itens)} arquivos dentro (o limite é {max_arquivos})"
    total = 0
    for i in itens:
        total += i.file_size
        if i.file_size > 20_000_000 and i.file_size > 200 * max(i.compress_size, 1):
            return "tem uma parte que cresce demais ao abrir (zip-bomba)"
        if i.flag_bits & 0x1:
            return "tem partes protegidas por senha"
    if total > max_aberto:
        return f"ocupa {total // 1_000_000} MB depois de aberto (o limite é {max_aberto // 1_000_000} MB)"
    return None


def _problema_no_pptx(caminho: Path) -> str | None:
    try:
        z = zipfile.ZipFile(caminho)
    except (zipfile.BadZipFile, OSError):
        return "o PowerPoint está corrompido"
    with z:
        nomes = set(z.namelist())
        if "[Content_Types].xml" not in nomes or "ppt/presentation.xml" not in nomes:
            return "não é um PowerPoint (.pptx) de verdade"
        if any(n.lower().endswith("vbaproject.bin") for n in nomes):
            return "tem macro (programa) dentro; salve como .pptx sem macros"
        if any(n.startswith("/") or "\\" in n or ".." in n.split("/") for n in nomes):
            return "tem caminho estranho dentro"
        problema = problema_no_zip(z)
        if problema:
            return problema
        for n in nomes:                        # bomba de XML: o Office nunca usa DOCTYPE nem ENTITY
            if n.endswith((".xml", ".rels")):
                with z.open(n) as f:
                    inicio = f.read(4096).upper()
                if b"<!DOCTYPE" in inicio or b"<!ENTITY" in inicio:
                    return "tem XML com entidades (pode travar a leitura)"
    return None


def conferencia_rapida(caminho: Path, limite_bytes: int | None = None) -> str | None:
    """Problema encontrado (frase curta) ou None."""
    caminho = Path(caminho)
    ext = caminho.suffix.lower()
    tamanho = caminho.stat().st_size
    if tamanho == 0:
        return "o arquivo está vazio"
    if limite_bytes and tamanho > limite_bytes:
        return f"passa de {limite_bytes // (1024 * 1024)} MB"
    if ext in (".txt", ".md") and tamanho > MAX_TEXTO:
        return f"é um texto de mais de {MAX_TEXTO // (1024 * 1024)} MB"
    with caminho.open("rb") as f:
        inicio = f.read(65536)
    if not _assinatura_ok(ext, inicio):
        if ext == ".pptx" and inicio.startswith(b"\xd0\xcf\x11\xe0"):
            return "é um PowerPoint antigo (.ppt) ou protegido por senha; salve como .pptx sem senha"
        return f"o conteúdo não bate com a extensão {ext}"
    if ext == ".pptx":
        return _problema_no_pptx(caminho)
    return None


# ---------------------------------------------------------------- 2. leitura de ensaio (roda em outro processo)

def _limitar_memoria() -> None:
    try:
        import resource                        # só existe no Linux (nuvem); no Windows vale o tempo limite
        tres_gb = 3 * 1024 ** 3
        resource.setrlimit(resource.RLIMIT_AS, (tres_gb, tres_gb))
    except Exception:                          # noqa: BLE001
        pass


def _pixels_ok(largura, altura) -> bool:
    try:
        return int(largura) * int(altura) <= MAX_PIXELS
    except (TypeError, ValueError):
        return True


def _ensaio_pdf(caminho: Path) -> str | None:
    import pymupdf
    with pymupdf.open(caminho) as doc:
        if doc.needs_pass:
            return "o PDF está protegido por senha"
        if doc.page_count > MAX_PAGINAS:
            return f"tem {doc.page_count} páginas (o limite é {MAX_PAGINAS})"
        imagens = 0
        for pagina in doc:
            pagina.get_text("text")             # obriga a ler o conteúdo de verdade, como a PRISMA vai ler
            for img in pagina.get_images(full=True):
                imagens += 1
                if not _pixels_ok(img[2], img[3]):
                    return f"tem uma imagem de {img[2]} x {img[3]} pontos, grande demais"
            if imagens > MAX_IMAGENS:
                return f"tem mais de {MAX_IMAGENS} imagens"
    return None


def _ensaio_pptx(caminho: Path) -> str | None:
    import io
    from PIL import Image
    from pptx import Presentation
    Image.MAX_IMAGE_PIXELS = None      # só o cabeçalho é lido; o tamanho é conferido por _pixels_ok
    apresentacao = Presentation(str(caminho))
    if len(apresentacao.slides) > MAX_PAGINAS:
        return f"tem {len(apresentacao.slides)} slides (o limite é {MAX_PAGINAS})"
    imagens = 0
    for slide in apresentacao.slides:
        for forma in slide.shapes:
            if getattr(forma, "has_text_frame", False) and forma.has_text_frame:
                forma.text_frame.text
            if getattr(forma, "shape_type", None) == 13:          # imagem
                imagens += 1
                try:
                    blob = forma.image.blob
                except Exception:              # noqa: BLE001 (imagem quebrada: o leitor de verdade pula)
                    continue
                try:
                    with Image.open(io.BytesIO(blob)) as im:      # lê só o cabeçalho
                        if not _pixels_ok(*im.size):
                            return f"tem uma imagem de {im.size[0]} x {im.size[1]} pontos, grande demais"
                except Exception:              # noqa: BLE001 (formato que o Pillow não lê: segue)
                    continue
    if imagens > MAX_IMAGENS:
        return f"tem mais de {MAX_IMAGENS} imagens"
    return None


def _ensaio_foto(caminho: Path) -> str | None:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None      # a conta é nossa (abaixo): o Pillow pararia com um erro e o ensaio não diria o motivo
    with Image.open(caminho) as im:
        if not _pixels_ok(*im.size):
            return f"a foto tem {im.size[0]} x {im.size[1]} pontos, grande demais"
        im.verify()
    return None


def ensaio(caminho: Path) -> str | None:
    """Chamado DENTRO do processo de ensaio."""
    ext = Path(caminho).suffix.lower()
    if ext == ".pdf":
        return _ensaio_pdf(caminho)
    if ext == ".pptx":
        return _ensaio_pptx(caminho)
    if ext in (".jpg", ".jpeg", ".png", ".webp"):
        return _ensaio_foto(caminho)
    return None                                # texto, áudio e vídeo: a conferência rápida basta


def _precisa_de_ensaio(caminho: Path) -> bool:
    return Path(caminho).suffix.lower() in (".pdf", ".pptx", ".jpg", ".jpeg", ".png", ".webp")


def ensaio_isolado(caminho: Path, tempo: float | None = None) -> str | None:
    """Roda o ensaio em outro processo. Travou, demorou ou caiu: o arquivo é recusado."""
    tempo = TEMPO_ENSAIO if tempo is None else tempo
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "adaptador.inspecao", "--ensaio", str(caminho)],
                           cwd=PASTA_BACKEND, capture_output=True, timeout=tempo, text=True, encoding="utf-8",
                           errors="replace")
    except subprocess.TimeoutExpired:
        return f"demorou mais de {int(tempo)} segundos só para abrir (pode ter sido feito para travar)"
    except OSError as erro:                    # sem como abrir outro processo: segue só com a conferência rápida
        from . import diario_erros
        diario_erros.registrar("inspeção do arquivo (ensaio não rodou)", erro)
        return None
    linhas = [x for x in (r.stdout or "").splitlines() if x.startswith("{")]
    if r.returncode != 0 or not linhas:
        return "não abriu: está corrompido ou foi feito para travar a leitura"
    return json.loads(linhas[-1]).get("problema")


# ---------------------------------------------------------------- o que a API chama

def conferir(caminho: Path, limite_bytes: int | None = None, onde: str = "envio") -> str | None:
    """Frase para quem enviou, ou None se o arquivo pode seguir. Recusa vai para o diário de erros."""
    caminho = Path(caminho)
    problema = conferencia_rapida(caminho, limite_bytes)
    if problema is None and _precisa_de_ensaio(caminho):
        problema = ensaio_isolado(caminho)
    if problema is None:
        return None
    try:
        from . import diario_erros
        diario_erros.registrar(f"arquivo recusado na inspeção ({onde}): {caminho.name}", RuntimeError(problema))
    except Exception:                          # noqa: BLE001 (anotar não pode impedir a resposta)
        pass
    return f"{RECUSA}: {problema}. Se ele abre normalmente no seu computador, salve de novo (Salvar como) e envie."


def _principal(args: list[str]) -> int:
    if args[:1] == ["--ensaio"] and len(args) == 2:
        _limitar_memoria()
        try:
            problema = ensaio(Path(args[1]))
        except Exception:                      # noqa: BLE001
            # a biblioteca recusou o arquivo sem travar: a leitura de verdade decide (ela tem um segundo leitor de
            # PDF e já explica "corrompido ou protegido por senha"). Recusa aqui só quem trava, estoura ou derruba.
            problema = None
        print(json.dumps({"problema": problema}, ensure_ascii=False))
        return 0
    for nome in args:
        print(nome, "->", conferir(Path(nome), onde="linha de comando") or "ok")
    return 0


if __name__ == "__main__":
    sys.exit(_principal(sys.argv[1:]))
