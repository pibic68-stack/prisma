@echo off
rem ============================================================
rem  PRISMA - teste com a IA de verdade e a internet de verdade
rem  Passa os materiais de teste (e os da pasta materiais-teste\do-time)
rem  pela IA escolhida na pagina Administracao, faz o raio-x de alguns
rem  sites e gera um .zip para mandar ao Claude. A janela nao fecha sozinha.
rem ============================================================
setlocal EnableExtensions
title PRISMA - teste com a IA de verdade
chcp 65001 >nul
cd /d "%~dp0.."
set "PY="
python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY ( py -3 -c "import sys" >nul 2>nul && set "PY=py -3" )
if not defined PY (
  echo  [ERRO] Python nao encontrado. Abra primeiro o publicar.bat: ele instala tudo.
  goto :fim
)
if not exist "%~dp0..\materiais-teste\do-time" mkdir "%~dp0..\materiais-teste\do-time"
echo.
echo  Ponha em materiais-teste\do-time os arquivos que quiser testar (ex.: o seminario).
echo  Essa pasta nao vai para o GitHub. Leva alguns minutos.
echo.
pushd "%~dp0..\backend"
%PY% -X utf8 -m adaptador.banco_de_provas
%PY% -X utf8 -m adaptador.teste_real
popd
for /f "delims=" %%D in ('dir /b /o-d "%~dp0..\backend\dados\teste-real\*.zip" 2^>nul') do (
  explorer /select,"%~dp0..\backend\dados\teste-real\%%D"
  goto :fim
)
:fim
echo.
pause
