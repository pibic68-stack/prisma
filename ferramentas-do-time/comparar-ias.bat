@echo off
rem ============================================================
rem  PRISMA - compara as IAs com os materiais de teste
rem  Usa todas as IAs que ja tem chave (pagina Administracao).
rem  No fim, abre o relatorio no navegador. A janela nao fecha sozinha.
rem ============================================================
setlocal EnableExtensions
title PRISMA - comparar IAs
chcp 65001 >nul
cd /d "%~dp0.."
set "PY="
python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY ( py -3 -c "import sys" >nul 2>nul && set "PY=py -3" )
if not defined PY (
  echo  [ERRO] Python nao encontrado. Abra primeiro o publicar.bat: ele instala tudo.
  goto :fim
)
echo.
echo  Comparando as IAs. Leva alguns minutos ^(a IA gratuita tem limite por minuto^).
echo  Para escolher os materiais, edite a linha abaixo ou rode no terminal:
echo    python -m adaptador.comparar_ias --materiais ..\materiais-teste\listas\fisica --max 4
echo.
pushd "%~dp0..\backend"
%PY% -X utf8 -m adaptador.comparar_ias --max 6
popd
for /f "delims=" %%D in ('dir /b /ad /o-d "%~dp0..\backend\comparacoes" 2^>nul') do (
  start "" "%~dp0..\backend\comparacoes\%%D\relatorio.html"
  goto :fim
)
:fim
echo.
echo  Pressione qualquer tecla para fechar esta janela.
pause >nul
endlocal
