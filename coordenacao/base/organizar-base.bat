@echo off
chcp 65001 >nul
rem Copia a base da pasta hack para PRISMA_project\base (nao apaga nada). Gerado por catalogo.py.
set ORIGEM=%USERPROFILE%\Downloads\hack
set DESTINO=%USERPROFILE%\Downloads\PRISMA_project\base
mkdir "%DESTINO%\01-normas-braille-libras" 2>nul
mkdir "%DESTINO%\02-linguagem-simples" 2>nul
mkdir "%DESTINO%\03-deficiencia-intelectual" 2>nul
mkdir "%DESTINO%\04-tea-tdah" 2>nul
mkdir "%DESTINO%\05-visual-daltonismo" 2>nul
mkdir "%DESTINO%\06-dua-tecnologia-assistiva" 2>nul
mkdir "%DESTINO%\07-pei-formacao-docente" 2>nul
mkdir "%DESTINO%\08-altas-habilidades-dislexia" 2>nul
mkdir "%DESTINO%\09-dados-e-ia" 2>nul
mkdir "%DESTINO%\10-prisma" 2>nul
if exist "%ORIGEM%\2018_MEC_SECADI_SANTOS_Grafia_Braille_Lingua_Portuguesa.pdf.pdf" copy /y "%ORIGEM%\2018_MEC_SECADI_SANTOS_Grafia_Braille_Lingua_Portuguesa.pdf.pdf" "%DESTINO%\01-normas-braille-libras\MEC 2018 - Grafia Braille para a Língua Portuguesa.pdf" >nul
if exist "%ORIGEM%\Código Matemático Unificado para a Língua Portuguesa - CMU (PDF).pdf" copy /y "%ORIGEM%\Código Matemático Unificado para a Língua Portuguesa - CMU (PDF).pdf" "%DESTINO%\01-normas-braille-libras\MEC - Código Matemático Unificado (CMU).pdf" >nul
if exist "%ORIGEM%\Normas Técnicas - Produção de Textos em Braille.pdf" copy /y "%ORIGEM%\Normas Técnicas - Produção de Textos em Braille.pdf" "%DESTINO%\01-normas-braille-libras\MEC - Normas técnicas de textos em braille.pdf" >nul
if exist "%ORIGEM%\Apostila_Transcricao_BF_SECADI_2021.pdf" copy /y "%ORIGEM%\Apostila_Transcricao_BF_SECADI_2021.pdf" "%DESTINO%\01-normas-braille-libras\SECADI 2021 - Apostila de transcrição no Braille Fácil.pdf" >nul
if exist "%ORIGEM%\brfacil40.pdf" copy /y "%ORIGEM%\brfacil40.pdf" "%DESTINO%\01-normas-braille-libras\Manual do Braille Fácil 4.0.pdf" >nul
if exist "%ORIGEM%\334699.pdf" copy /y "%ORIGEM%\334699.pdf" "%DESTINO%\01-normas-braille-libras\Anjos (UFSC) - Da tinta ao braille no CMU.pdf" >nul
if exist "%ORIGEM%\webuser,+Espaço+17.18+-+MATERIAL+TÉCNICO-PEDAGÓGICO+1.pdf" copy /y "%ORIGEM%\webuser,+Espaço+17.18+-+MATERIAL+TÉCNICO-PEDAGÓGICO+1.pdf" "%DESTINO%\01-normas-braille-libras\INES - Dicionário Digital de Libras (material técnico).pdf" >nul
if exist "%ORIGEM%\Iconographia (1).pdf" copy /y "%ORIGEM%\Iconographia (1).pdf" "%DESTINO%\01-normas-braille-libras\INES - Iconographia (Libras).pdf" >nul
if exist "%ORIGEM%\A_contribuicao_dos_sinalarios_para_a_divulgacao_ci.pdf" copy /y "%ORIGEM%\A_contribuicao_dos_sinalarios_para_a_divulgacao_ci.pdf" "%DESTINO%\01-normas-braille-libras\Sinalários na divulgação científica.pdf" >nul
if exist "%ORIGEM%\EN_Information_for_all.pdf" copy /y "%ORIGEM%\EN_Information_for_all.pdf" "%DESTINO%\02-linguagem-simples\Inclusion Europe - Information for all (Leitura Fácil).pdf" >nul
if exist "%ORIGEM%\21_07 TCC Gabriella Gouveia REVISADO FINAL.pdf" copy /y "%ORIGEM%\21_07 TCC Gabriella Gouveia REVISADO FINAL.pdf" "%DESTINO%\02-linguagem-simples\Campos (UFRN) - Linguagem Simples como inclusão.pdf" >nul
if exist "%ORIGEM%\ADAPTACAO_TEXTUAL_PARA_PESSOAS_COM_DEFIC.pdf" copy /y "%ORIGEM%\ADAPTACAO_TEXTUAL_PARA_PESSOAS_COM_DEFIC.pdf" "%DESTINO%\02-linguagem-simples\Adaptação textual para pessoas com DI (2021).pdf" >nul
if exist "%ORIGEM%\Vista do LEITURA FÁCIL COMO ESTRATÉGIA DE ACESSIBILIDADE COGNITIVA PARA A EDUCAÇÃO INCLUSIVA DE ALUNOS COM DEFICIÊNCIA INTELECTUAL.pdf" copy /y "%ORIGEM%\Vista do LEITURA FÁCIL COMO ESTRATÉGIA DE ACESSIBILIDADE COGNITIVA PARA A EDUCAÇÃO INCLUSIVA DE ALUNOS COM DEFICIÊNCIA INTELECTUAL.pdf" "%DESTINO%\02-linguagem-simples\Leitura Fácil como acessibilidade cognitiva (DI).pdf" >nul
if exist "%ORIGEM%\View of Reescrita de Textos Jurídicos em Linguagem Simples_ BRITO, uma Solução Baseada em ChatGPT e Engenharia de Prompt para Leiturabilidade.pdf" copy /y "%ORIGEM%\View of Reescrita de Textos Jurídicos em Linguagem Simples_ BRITO, uma Solução Baseada em ChatGPT e Engenharia de Prompt para Leiturabilidade.pdf" "%DESTINO%\02-linguagem-simples\BRITO - Linguagem Simples com ChatGPT.pdf" >nul
if exist "%ORIGEM%\001296397.pdf" copy /y "%ORIGEM%\001296397.pdf" "%DESTINO%\02-linguagem-simples\Serôa (UFRGS) - Instrumentos de avaliação da compreensão leitora.pdf" >nul
if exist "%ORIGEM%\Vista do A INCLUSÃO DE ALUNOS COM DEFICIÊNCIA INTELECTUAL_ EM FOCO AS PRÁTICAS PEDAGÓGICAS.pdf" copy /y "%ORIGEM%\Vista do A INCLUSÃO DE ALUNOS COM DEFICIÊNCIA INTELECTUAL_ EM FOCO AS PRÁTICAS PEDAGÓGICAS.pdf" "%DESTINO%\03-deficiencia-intelectual\Inclusão de alunos com DI - práticas pedagógicas.pdf" >nul
if exist "%ORIGEM%\Vista do TRABALHO COLABORATIVO E ADAPTAÇÃO CURRICULAR_ UMA ESTRATÉGIA DE ENSINO NA APRENDIZAGEM DE ALUNOS COM DEFICIENCIA INTELECTUAL.pdf" copy /y "%ORIGEM%\Vista do TRABALHO COLABORATIVO E ADAPTAÇÃO CURRICULAR_ UMA ESTRATÉGIA DE ENSINO NA APRENDIZAGEM DE ALUNOS COM DEFICIENCIA INTELECTUAL.pdf" "%DESTINO%\03-deficiencia-intelectual\Trabalho colaborativo e adaptação curricular (DI).pdf" >nul
if exist "%ORIGEM%\Vista do ALÉM DAS BARREIRAS DA APRENDIZAGEM_ INTELIGÊNCIA ARTIFICIAL E METODOLOGIAS ATIVAS NA FORMAÇÃO DE PROFESSORES PARA A INCLUSÃO DE ESTUDANTES COM DEFICIÊNCIA INTELECTUAL.pdf" copy /y "%ORIGEM%\Vista do ALÉM DAS BARREIRAS DA APRENDIZAGEM_ INTELIGÊNCIA ARTIFICIAL E METODOLOGIAS ATIVAS NA FORMAÇÃO DE PROFESSORES PARA A INCLUSÃO DE ESTUDANTES COM DEFICIÊNCIA INTELECTUAL.pdf" "%DESTINO%\03-deficiencia-intelectual\IA e metodologias ativas na formação para DI.pdf" >nul
if exist "%ORIGEM%\moscardini_sf_me_arafcl.pdf" copy /y "%ORIGEM%\moscardini_sf_me_arafcl.pdf" "%DESTINO%\03-deficiencia-intelectual\Moscardini (UNESP 2011) - DI em classes comuns.pdf" >nul
if exist "%ORIGEM%\2020_LCE.pdf" copy /y "%ORIGEM%\2020_LCE.pdf" "%DESTINO%\03-deficiencia-intelectual\Adaptações de acesso ao currículo e materiais (2020).pdf" >nul
if exist "%ORIGEM%\Vista do O USO DE TECNOLOGIAS DIGITAIS E TECNOLOGIA ASSISTIVA NO DESENHO UNIVERSAL PARA APRENDIZAGEM NA EDUCAÇÃO INCLUSIVA DE ESTUDANTES COM AUTISMO.pdf" copy /y "%ORIGEM%\Vista do O USO DE TECNOLOGIAS DIGITAIS E TECNOLOGIA ASSISTIVA NO DESENHO UNIVERSAL PARA APRENDIZAGEM NA EDUCAÇÃO INCLUSIVA DE ESTUDANTES COM AUTISMO.pdf" "%DESTINO%\04-tea-tdah\Tecnologia assistiva e DUA para autismo.pdf" >nul
if exist "%ORIGEM%\Vista do Suporte Visual Digital para Estudantes com Transtorno do Espectro Autista_ Um Mapeamento Sistemático da Literatura.pdf" copy /y "%ORIGEM%\Vista do Suporte Visual Digital para Estudantes com Transtorno do Espectro Autista_ Um Mapeamento Sistemático da Literatura.pdf" "%DESTINO%\04-tea-tdah\Suporte visual digital para TEA (mapeamento).pdf" >nul
if exist "%ORIGEM%\Vista do O PAPEL DA COLABORAÇÃO ESCOLA-FAMÍLIA NA INCLUSÃO ESCOLAR DE UM ADOLESCENTE COM AUTISMO.pdf" copy /y "%ORIGEM%\Vista do O PAPEL DA COLABORAÇÃO ESCOLA-FAMÍLIA NA INCLUSÃO ESCOLAR DE UM ADOLESCENTE COM AUTISMO.pdf" "%DESTINO%\04-tea-tdah\Colaboração escola-família no autismo.pdf" >nul
if exist "%ORIGEM%\2178-2679-apraxis-21-52-e13618.pdf" copy /y "%ORIGEM%\2178-2679-apraxis-21-52-e13618.pdf" "%DESTINO%\04-tea-tdah\Práticas baseadas em evidência para autismo (Práxis 2025).pdf" >nul
if exist "%ORIGEM%\pub_781160321.pdf" copy /y "%ORIGEM%\pub_781160321.pdf" "%DESTINO%\04-tea-tdah\Práticas colaborativas para TEA e TDAH.pdf" >nul
if exist "%ORIGEM%\MAYARA_QUEVEDO.pdf" copy /y "%ORIGEM%\MAYARA_QUEVEDO.pdf" "%DESTINO%\04-tea-tdah\Quevedo (UFMA) - Ergonomia e design para crianças com autismo.pdf" >nul
if exist "%ORIGEM%\tsuchiya_am_tcc_bauru.pdf" copy /y "%ORIGEM%\tsuchiya_am_tcc_bauru.pdf" "%DESTINO%\04-tea-tdah\Tsuchiya (UNESP 2022) - DUA e TEA.pdf" >nul
if exist "%ORIGEM%\Vista do Daltonismo no ambiente educacional.pdf" copy /y "%ORIGEM%\Vista do Daltonismo no ambiente educacional.pdf" "%DESTINO%\05-visual-daltonismo\Daltonismo no ambiente educacional.pdf" >nul
if exist "%ORIGEM%\0290bc5513dc198cbd2d6b0854e312ab8283.pdf" copy /y "%ORIGEM%\0290bc5513dc198cbd2d6b0854e312ab8283.pdf" "%DESTINO%\05-visual-daltonismo\Acessibilidade de pessoas com daltonismo (Inf. na Educação 2017).pdf" >nul
if exist "%ORIGEM%\CAMILLA COSTA BACELAR.pdf" copy /y "%ORIGEM%\CAMILLA COSTA BACELAR.pdf" "%DESTINO%\05-visual-daltonismo\Bacelar (UFMA 2024) - Recursos educacionais para daltônicos.pdf" >nul
if exist "%ORIGEM%\Vista do A ampliação de materiais para pessoas com deficiência visual e seu avanço no contexto educacional_.pdf" copy /y "%ORIGEM%\Vista do A ampliação de materiais para pessoas com deficiência visual e seu avanço no contexto educacional_.pdf" "%DESTINO%\05-visual-daltonismo\Ampliação de materiais para deficiência visual.pdf" >nul
if exist "%ORIGEM%\Vista do EDUCAÇÃO FREIRIANA NO CONTEXTO DAS POLÍTICAS LINGUÍSTICAS DE INCLUSÃO PARA ESTUDANTES COM DEFICIÊNCIA VISUAL.pdf" copy /y "%ORIGEM%\Vista do EDUCAÇÃO FREIRIANA NO CONTEXTO DAS POLÍTICAS LINGUÍSTICAS DE INCLUSÃO PARA ESTUDANTES COM DEFICIÊNCIA VISUAL.pdf" "%DESTINO%\05-visual-daltonismo\Educação freiriana e deficiência visual.pdf" >nul
if exist "%ORIGEM%\v19n01a05.pdf" copy /y "%ORIGEM%\v19n01a05.pdf" "%DESTINO%\05-visual-daltonismo\Escolarização de pessoas com deficiência visual (RBEE 2013).pdf" >nul
if exist "%ORIGEM%\O_processo_de_producao_adaptacao_de_mate.pdf" copy /y "%ORIGEM%\O_processo_de_producao_adaptacao_de_mate.pdf" "%DESTINO%\05-visual-daltonismo\Adaptação de material de fonética para deficientes visuais.pdf" >nul
if exist "%ORIGEM%\Vista do Metodologia para a produção de imagens estáticas acessíveis no Ensino Superior.pdf" copy /y "%ORIGEM%\Vista do Metodologia para a produção de imagens estáticas acessíveis no Ensino Superior.pdf" "%DESTINO%\05-visual-daltonismo\Imagens estáticas acessíveis no ensino superior.pdf" >nul
if exist "%ORIGEM%\baixados (1).pdf" copy /y "%ORIGEM%\baixados (1).pdf" "%DESTINO%\05-visual-daltonismo\Tecnologias assistivas no ensino de Física (C&E 2020).pdf" >nul
if exist "%ORIGEM%\93603+DIAGRAMADO.pdf" copy /y "%ORIGEM%\93603+DIAGRAMADO.pdf" "%DESTINO%\06-dua-tecnologia-assistiva\Tecnologia assistiva no planejamento do DUA (REE 2025).pdf" >nul
if exist "%ORIGEM%\Tese - Thatyana Machado Silva - 2022 - Completa.pdf" copy /y "%ORIGEM%\Tese - Thatyana Machado Silva - 2022 - Completa.pdf" "%DESTINO%\06-dua-tecnologia-assistiva\Silva (UERJ 2022) - DUA e autoscopia na formação.pdf" >nul
if exist "%ORIGEM%\Vista do Tecnologia assistiva no contexto escolar_.pdf" copy /y "%ORIGEM%\Vista do Tecnologia assistiva no contexto escolar_.pdf" "%DESTINO%\06-dua-tecnologia-assistiva\Tecnologia assistiva no contexto escolar.pdf" >nul
if exist "%ORIGEM%\content.pdf" copy /y "%ORIGEM%\content.pdf" "%DESTINO%\06-dua-tecnologia-assistiva\Encaixe - Montessori e DUA na adaptação de materiais.pdf" >nul
if exist "%ORIGEM%\utopiaembuscadepossibilidade.pdf" copy /y "%ORIGEM%\utopiaembuscadepossibilidade.pdf" "%DESTINO%\06-dua-tecnologia-assistiva\Utopia em busca de possibilidade (UNILA) - interdisciplinar.pdf" >nul
if exist "%ORIGEM%\Vista do O PLANO EDUCACIONAL INDIVIDUALIZADO (PEI) E OS DESAFIOS GERADOS PELA FALTA DE FORMAÇÃO CONTINUADA PARA PROFESSORES.pdf" copy /y "%ORIGEM%\Vista do O PLANO EDUCACIONAL INDIVIDUALIZADO (PEI) E OS DESAFIOS GERADOS PELA FALTA DE FORMAÇÃO CONTINUADA PARA PROFESSORES.pdf" "%DESTINO%\07-pei-formacao-docente\PEI e falta de formação continuada.pdf" >nul
if exist "%ORIGEM%\out.pdf" copy /y "%ORIGEM%\out.pdf" "%DESTINO%\07-pei-formacao-docente\A prática do professor na elaboração do PEI (RJ).pdf" >nul
if exist "%ORIGEM%\313165836050.pdf" copy /y "%ORIGEM%\313165836050.pdf" "%DESTINO%\07-pei-formacao-docente\Revisão integrativa sobre o PEI (REE).pdf" >nul
if exist "%ORIGEM%\Dissertação Jéssica - Versão Final - corrigida 2.pdf" copy /y "%ORIGEM%\Dissertação Jéssica - Versão Final - corrigida 2.pdf" "%DESTINO%\07-pei-formacao-docente\Santos (UFSCar 2020) - PEI nos Institutos Federais.pdf" >nul
if exist "%ORIGEM%\baixados.pdf" copy /y "%ORIGEM%\baixados.pdf" "%DESTINO%\07-pei-formacao-docente\Formação docente e educação inclusiva (RBEE 2016).pdf" >nul
if exist "%ORIGEM%\Dissertacao_Onohara.pdf" copy /y "%ORIGEM%\Dissertacao_Onohara.pdf" "%DESTINO%\07-pei-formacao-docente\Onohara (UNESP 2024) - Adaptação de leitura e escrita.pdf" >nul
if exist "%ORIGEM%\89341c27fedbe64d3c6e2ff1e7e572d1.pdf" copy /y "%ORIGEM%\89341c27fedbe64d3c6e2ff1e7e572d1.pdf" "%DESTINO%\08-altas-habilidades-dislexia\Apostila - 30 atividades para altas habilidades.pdf" >nul
if exist "%ORIGEM%\Enriquecimento_para_um_aluno_com_altas_habilidades.pdf" copy /y "%ORIGEM%\Enriquecimento_para_um_aluno_com_altas_habilidades.pdf" "%DESTINO%\08-altas-habilidades-dislexia\Enriquecimento para aluno com altas habilidades.pdf" >nul
if exist "%ORIGEM%\294966.pdf" copy /y "%ORIGEM%\294966.pdf" "%DESTINO%\08-altas-habilidades-dislexia\Ribeiro (UFSC) - Desmistificando a dislexia.pdf" >nul
if exist "%ORIGEM%\dislexia-guia-de-estilo.pdf" copy /y "%ORIGEM%\dislexia-guia-de-estilo.pdf" "%DESTINO%\08-altas-habilidades-dislexia\Guia de estilo para dislexia.pdf" >nul
if exist "%ORIGEM%\notas_estatisticas_censo_da_educacao_basica_2024.pdf" copy /y "%ORIGEM%\notas_estatisticas_censo_da_educacao_basica_2024.pdf" "%DESTINO%\09-dados-e-ia\INEP - Censo Escolar 2024 (notas).pdf" >nul
if exist "%ORIGEM%\notas_estatisticas_censo_escolar_da_educacao_basica_2025.pdf" copy /y "%ORIGEM%\notas_estatisticas_censo_escolar_da_educacao_basica_2025.pdf" "%DESTINO%\09-dados-e-ia\INEP - Censo Escolar 2025 (notas).pdf" >nul
if exist "%ORIGEM%\001241276.pdf" copy /y "%ORIGEM%\001241276.pdf" "%DESTINO%\09-dados-e-ia\Osmar (UFRGS) - Modelos BERT para nível de leitura.pdf" >nul
if exist "%ORIGEM%\PRISMA-slides.pdf" copy /y "%ORIGEM%\PRISMA-slides.pdf" "%DESTINO%\10-prisma\PRISMA - slides do pitch (hackathon).pdf" >nul
if exist "%ORIGEM%\relatorio-pos-evento-prisma.pdf" copy /y "%ORIGEM%\relatorio-pos-evento-prisma.pdf" "%DESTINO%\10-prisma\PRISMA - relatório pós-evento (Ricardo).pdf" >nul
if exist "%ORIGEM%\PRISMA_material_de_teste.zip" copy /y "%ORIGEM%\PRISMA_material_de_teste.zip" "%DESTINO%\10-prisma\PRISMA - materiais de teste (zip).zip" >nul
echo Pronto: a base esta em %DESTINO%
explorer "%DESTINO%"
pause
