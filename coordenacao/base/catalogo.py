"""Catálogo da base de pesquisa (PDFs que ficam FORA do Git, na pasta PRISMA_project do computador).

Gera: catalogo.md (lido por humanos e pelo Claude) e organizar-base.bat (copia da pasta hack para
PRISMA_project\\base\\<tema>\\<nome legível>.pdf, sem apagar nada). Arquivo novo: acrescente uma linha em ITENS.
Uso: python coordenacao/base/catalogo.py
"""
from pathlib import Path

AQUI = Path(__file__).parent
TEMAS = {
    "01-normas-braille-libras": "Normas oficiais e manuais (braille, matemática em braille, Libras)",
    "02-linguagem-simples": "Linguagem Simples, Leitura Fácil e adaptação de texto",
    "03-deficiencia-intelectual": "Deficiência intelectual e adaptação curricular",
    "04-tea-tdah": "Autismo (TEA) e TDAH",
    "05-visual-daltonismo": "Baixa visão, cegueira e daltonismo",
    "06-dua-tecnologia-assistiva": "Desenho Universal para a Aprendizagem e tecnologia assistiva",
    "07-pei-formacao-docente": "Plano Educacional Individualizado e formação de professores",
    "08-altas-habilidades-dislexia": "Altas habilidades e dislexia",
    "09-dados-e-ia": "Dados oficiais e IA aplicada à leitura",
    "10-prisma": "Arquivos da própria PRISMA",
}
# (arquivo na pasta hack, tema, nome legível, para que serve na PRISMA)
ITENS = [
    ("2018_MEC_SECADI_SANTOS_Grafia_Braille_Lingua_Portuguesa.pdf.pdf", "01", "MEC 2018 - Grafia Braille para a Língua Portuguesa", "regras do braille.py (P5.6)"),
    ("Código Matemático Unificado para a Língua Portuguesa - CMU (PDF).pdf", "01", "MEC - Código Matemático Unificado (CMU)", "matemática em braille (falta)"),
    ("Normas Técnicas - Produção de Textos em Braille.pdf", "01", "MEC - Normas técnicas de textos em braille", "formato do arquivo para o Braille Fácil"),
    ("Apostila_Transcricao_BF_SECADI_2021.pdf", "01", "SECADI 2021 - Apostila de transcrição no Braille Fácil", "anotações <*** ***>"),
    ("brfacil40.pdf", "01", "Manual do Braille Fácil 4.0", "importação do .txt"),
    ("334699.pdf", "01", "Anjos (UFSC) - Da tinta ao braille no CMU", "lacuna: fórmulas em braille"),
    ("webuser,+Espaço+17.18+-+MATERIAL+TÉCNICO-PEDAGÓGICO+1.pdf", "01", "INES - Dicionário Digital de Libras (material técnico)", "links de sinais (P5.5)"),
    ("Iconographia (1).pdf", "01", "INES - Iconographia (Libras)", "sinais por conceito"),
    ("A_contribuicao_dos_sinalarios_para_a_divulgacao_ci.pdf", "01", "Sinalários na divulgação científica", "sinais de ciências variam por região"),
    ("EN_Information_for_all.pdf", "02", "Inclusion Europe - Information for all (Leitura Fácil)", "base do P3"),
    ("21_07 TCC Gabriella Gouveia REVISADO FINAL.pdf", "02", "Campos (UFRN) - Linguagem Simples como inclusão", "P3"),
    ("ADAPTACAO_TEXTUAL_PARA_PESSOAS_COM_DEFIC.pdf", "02", "Adaptação textual para pessoas com DI (2021)", "níveis da Leitura Fácil"),
    ("Vista do LEITURA FÁCIL COMO ESTRATÉGIA DE ACESSIBILIDADE COGNITIVA PARA A EDUCAÇÃO INCLUSIVA DE ALUNOS COM DEFICIÊNCIA INTELECTUAL.pdf", "02", "Leitura Fácil como acessibilidade cognitiva (DI)", "P3"),
    ("View of Reescrita de Textos Jurídicos em Linguagem Simples_ BRITO, uma Solução Baseada em ChatGPT e Engenharia de Prompt para Leiturabilidade.pdf", "02", "BRITO - Linguagem Simples com ChatGPT", "como pedir à IA (ia.py)"),
    ("001296397.pdf", "02", "Serôa (UFRGS) - Instrumentos de avaliação da compreensão leitora", "medir se a Leitura Fácil ajuda (piloto)"),
    ("Vista do A INCLUSÃO DE ALUNOS COM DEFICIÊNCIA INTELECTUAL_ EM FOCO AS PRÁTICAS PEDAGÓGICAS.pdf", "03", "Inclusão de alunos com DI - práticas pedagógicas", "P7"),
    ("Vista do TRABALHO COLABORATIVO E ADAPTAÇÃO CURRICULAR_ UMA ESTRATÉGIA DE ENSINO NA APRENDIZAGEM DE ALUNOS COM DEFICIENCIA INTELECTUAL.pdf", "03", "Trabalho colaborativo e adaptação curricular (DI)", "P8.3"),
    ("Vista do ALÉM DAS BARREIRAS DA APRENDIZAGEM_ INTELIGÊNCIA ARTIFICIAL E METODOLOGIAS ATIVAS NA FORMAÇÃO DE PROFESSORES PARA A INCLUSÃO DE ESTUDANTES COM DEFICIÊNCIA INTELECTUAL.pdf", "03", "IA e metodologias ativas na formação para DI", "argumento do pitch"),
    ("moscardini_sf_me_arafcl.pdf", "03", "Moscardini (UNESP 2011) - DI em classes comuns", "matriz de barreiras"),
    ("2020_LCE.pdf", "03", "Adaptações de acesso ao currículo e materiais (2020)", "P2 e P7"),
    ("Vista do O USO DE TECNOLOGIAS DIGITAIS E TECNOLOGIA ASSISTIVA NO DESENHO UNIVERSAL PARA APRENDIZAGEM NA EDUCAÇÃO INCLUSIVA DE ESTUDANTES COM AUTISMO.pdf", "04", "Tecnologia assistiva e DUA para autismo", "P6"),
    ("Vista do Suporte Visual Digital para Estudantes com Transtorno do Espectro Autista_ Um Mapeamento Sistemático da Literatura.pdf", "04", "Suporte visual digital para TEA (mapeamento)", "P6 estrutura previsível"),
    ("Vista do O PAPEL DA COLABORAÇÃO ESCOLA-FAMÍLIA NA INCLUSÃO ESCOLAR DE UM ADOLESCENTE COM AUTISMO.pdf", "04", "Colaboração escola-família no autismo", "conta da família, P10.4"),
    ("2178-2679-apraxis-21-52-e13618.pdf", "04", "Práticas baseadas em evidência para autismo (Práxis 2025)", "nível de evidência"),
    ("pub_781160321.pdf", "04", "Práticas colaborativas para TEA e TDAH", "P8"),
    ("MAYARA_QUEVEDO.pdf", "04", "Quevedo (UFMA) - Ergonomia e design para crianças com autismo", "P2 página limpa"),
    ("tsuchiya_am_tcc_bauru.pdf", "04", "Tsuchiya (UNESP 2022) - DUA e TEA", "P5"),
    ("Vista do Daltonismo no ambiente educacional.pdf", "05", "Daltonismo no ambiente educacional", "P1; utilidade do modo daltonismo"),
    ("0290bc5513dc198cbd2d6b0854e312ab8283.pdf", "05", "Acessibilidade de pessoas com daltonismo (Inf. na Educação 2017)", "P1"),
    ("CAMILLA COSTA BACELAR.pdf", "05", "Bacelar (UFMA 2024) - Recursos educacionais para daltônicos", "P1; testar com daltônicos"),
    ("Vista do A ampliação de materiais para pessoas com deficiência visual e seu avanço no contexto educacional_.pdf", "05", "Ampliação de materiais para deficiência visual", "versão Letras grandes"),
    ("Vista do EDUCAÇÃO FREIRIANA NO CONTEXTO DAS POLÍTICAS LINGUÍSTICAS DE INCLUSÃO PARA ESTUDANTES COM DEFICIÊNCIA VISUAL.pdf", "05", "Educação freiriana e deficiência visual", "fundamento"),
    ("v19n01a05.pdf", "05", "Escolarização de pessoas com deficiência visual (RBEE 2013)", "fundamento"),
    ("O_processo_de_producao_adaptacao_de_mate.pdf", "05", "Adaptação de material de fonética para deficientes visuais", "P4"),
    ("Vista do Metodologia para a produção de imagens estáticas acessíveis no Ensino Superior.pdf", "05", "Imagens estáticas acessíveis no ensino superior", "P4 descrição de imagem"),
    ("baixados (1).pdf", "05", "Tecnologias assistivas no ensino de Física (C&E 2020)", "listas de física"),
    ("93603+DIAGRAMADO.pdf", "06", "Tecnologia assistiva no planejamento do DUA (REE 2025)", "P5"),
    ("Tese - Thatyana Machado Silva - 2022 - Completa.pdf", "06", "Silva (UERJ 2022) - DUA e autoscopia na formação", "guia do professor"),
    ("Vista do Tecnologia assistiva no contexto escolar_.pdf", "06", "Tecnologia assistiva no contexto escolar", "fundamento"),
    ("content.pdf", "06", "Encaixe - Montessori e DUA na adaptação de materiais", "P7 material concreto"),
    ("utopiaembuscadepossibilidade.pdf", "06", "Utopia em busca de possibilidade (UNILA) - interdisciplinar", "P8"),
    ("Vista do O PLANO EDUCACIONAL INDIVIDUALIZADO (PEI) E OS DESAFIOS GERADOS PELA FALTA DE FORMAÇÃO CONTINUADA PARA PROFESSORES.pdf", "07", "PEI e falta de formação continuada", "ideia relatório PEI"),
    ("out.pdf", "07", "A prática do professor na elaboração do PEI (RJ)", "ideia relatório PEI"),
    ("313165836050.pdf", "07", "Revisão integrativa sobre o PEI (REE)", "P10.5"),
    ("Dissertação Jéssica - Versão Final - corrigida 2.pdf", "07", "Santos (UFSCar 2020) - PEI nos Institutos Federais", "P10.5"),
    ("baixados.pdf", "07", "Formação docente e educação inclusiva (RBEE 2016)", "dor do professor"),
    ("Dissertacao_Onohara.pdf", "07", "Onohara (UNESP 2024) - Adaptação de leitura e escrita", "insegurança docente"),
    ("89341c27fedbe64d3c6e2ff1e7e572d1.pdf", "08", "Apostila - 30 atividades para altas habilidades", "desafios (P5.8)"),
    ("Enriquecimento_para_um_aluno_com_altas_habilidades.pdf", "08", "Enriquecimento para aluno com altas habilidades", "desafios (P5.8)"),
    ("294966.pdf", "08", "Ribeiro (UFSC) - Desmistificando a dislexia", "fonte para dislexia"),
    ("dislexia-guia-de-estilo.pdf", "08", "Guia de estilo para dislexia", "P2"),
    ("notas_estatisticas_censo_da_educacao_basica_2024.pdf", "09", "INEP - Censo Escolar 2024 (notas)", "números do pitch"),
    ("notas_estatisticas_censo_escolar_da_educacao_basica_2025.pdf", "09", "INEP - Censo Escolar 2025 (notas)", "números do pitch"),
    ("001241276.pdf", "09", "Osmar (UFRGS) - Modelos BERT para nível de leitura", "medir dificuldade do texto sem IA paga"),
    ("PRISMA-slides.pdf", "10", "PRISMA - slides do pitch (hackathon)", "histórico"),
    ("relatorio-pos-evento-prisma.pdf", "10", "PRISMA - relatório pós-evento (Ricardo)", "fases"),
    ("PRISMA_material_de_teste.zip", "10", "PRISMA - materiais de teste (zip)", "testes"),
]


def main():
    nome_tema = {k[:2]: k for k in TEMAS}
    linhas = ["# Base de pesquisa da PRISMA (catálogo)", "",
              "Gerado por `catalogo.py`. Os PDFs ficam FORA do Git (direitos autorais e tamanho), no computador do",
              "Gabriel em `Downloads\\PRISMA_project\\base\\`. Aqui fica o que cada um é e para que serve.", ""]
    for chave, titulo in TEMAS.items():
        itens = [i for i in ITENS if i[1] == chave[:2]]
        linhas += [f"## {titulo} ({len(itens)})", "", "| Arquivo na base | Para que serve na PRISMA |", "|---|---|"]
        linhas += [f"| {n} | {u} |" for _, _, n, u in itens] + [""]
    (AQUI / "catalogo.md").write_text("\n".join(linhas), encoding="utf-8")
    bat = ["@echo off", "chcp 65001 >nul", "rem Copia a base da pasta hack para PRISMA_project\\base (nao apaga nada). Gerado por catalogo.py.",
           'set ORIGEM=%USERPROFILE%\\Downloads\\hack', 'set DESTINO=%USERPROFILE%\\Downloads\\PRISMA_project\\base']
    for chave in TEMAS:
        bat.append(f'mkdir "%DESTINO%\\{chave}" 2>nul')
    for arq, t, nome, _ in ITENS:
        ext = Path(arq).suffix
        bat.append(f'if exist "%ORIGEM%\\{arq}" copy /y "%ORIGEM%\\{arq}" "%DESTINO%\\{nome_tema[t]}\\{nome}{ext}" >nul')
    bat += ["echo Pronto: a base esta em %DESTINO%", "explorer \"%DESTINO%\"", "pause"]
    (AQUI / "organizar-base.bat").write_text("\r\n".join(bat) + "\r\n", encoding="utf-8")
    print(len(ITENS), "itens")


if __name__ == "__main__":
    main()
