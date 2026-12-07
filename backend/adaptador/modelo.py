"""Formato interno do material: uma lista de blocos.

Todo leitor (PDF, PowerPoint, vídeo, texto) devolve um `Documento`.
Toda regra do manual recebe um `Documento` e devolve outro. Assim, cada peça
é independente e dá para testar sozinha.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional

# Tipos de bloco: titulo, paragrafo, lista, etapas, imagem, quadro, resposta, tabela
# tabela (04/11): itens = uma linha por item, células separadas por TAB; nivel = quantas linhas são cabeçalho
TIPOS = {"titulo", "paragrafo", "lista", "etapas", "imagem", "quadro", "resposta", "tabela"}


@dataclass
class Bloco:
    tipo: str
    texto: str = ""                      # titulo, paragrafo, quadro (título do quadro)
    itens: list[str] = field(default_factory=list)  # lista, etapas, quadro
    nivel: int = 2                       # nível do título (1 a 3)
    arquivo: str = ""                    # imagem: caminho relativo ao HTML
    alt: Optional[str] = None            # imagem: descrição; None = ainda não existe
    origem_alt: str = ""                 # imagem: quem escreveu a descrição ("ia", "professor" ou "" = original)
    colorida: bool = False               # imagem: tem cor que pode carregar informação (P1.2)
    arquivo_cores: str = ""              # imagem: cópia com símbolos sobre cada cor (P1.1); "" = não há
    cores_imagem: list[str] = field(default_factory=list)  # imagem: cores marcadas na cópia, na ordem da legenda
    pagina: int = 0                      # imagem: página (ou slide) do original; 0 = não se sabe. Para falar com o
                                         # professor ("a imagem 2, página 1") sem mostrar o nome do arquivo (07/12)


@dataclass
class Documento:
    titulo: str
    blocos: list[Bloco] = field(default_factory=list)
    origem: str = ""                     # nome do arquivo original
    aplicados: list[str] = field(default_factory=list)   # o que foi mudado (para o professor)
    pendencias: list[str] = field(default_factory=list)  # o que exige revisão humana
    cores: list[str] = field(default_factory=list)       # P1: cores de TEXTO colorido no original (já marcadas com símbolo)
    figuras_coloridas: list[str] = field(default_factory=list)  # P1: imagens/desenhos coloridos (arquivo ou "desenho")
    conceitos: list[dict] = field(default_factory=list)  # P3.7: [{"termo", "ok"}] conferidos nesta versão
    rotulo: str = ""                     # linha de cima da capa ("Física · 1ª série – EM"), quando o original tem

    def para_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Documento":
        blocos = [Bloco(**b) for b in d.get("blocos", [])]
        return cls(d["titulo"], blocos, d.get("origem", ""),
                   d.get("aplicados", []), d.get("pendencias", []),
                   d.get("cores", []), d.get("figuras_coloridas", []), d.get("conceitos", []),
                   d.get("rotulo", ""))


def n_de(qtd: int, singular: str, plural: str) -> str:
    """Número com a palavra no plural certo ("1 imagem", "3 imagens"). O Manual (P3) não aceita "imagem(ns)":
    todo texto para pessoas usa esta função (07/12; o teste `test_plural_sem_parenteses` barra o jeito antigo)."""
    return f"{qtd} {singular if qtd == 1 else plural}"
