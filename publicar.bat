@echo off
rem ============================================================
rem  PRISMA - liga o site e cria o link publico (trycloudflare.com)
rem  Basta dar dois cliques. A janela NUNCA fecha sozinha:
rem  se algo der errado, ela mostra o motivo e espera uma tecla.
rem ============================================================
setlocal EnableExtensions
title PRISMA - publicar
chcp 65001 >nul
cd /d "%~dp0"

rem --- 0. avisos de pasta errada (rodar de dentro do zip) ---
if not exist "backend\adaptador\api.py" (
  echo.
  echo  [ERRO] Nao achei a pasta "backend" ao lado deste arquivo.
  echo         Se voce abriu o .bat de dentro do .zip, extraia o zip inteiro
  echo         ^(clique direito, Extrair tudo^) e abra o publicar.bat da pasta extraida.
  goto :fim
)

rem --- 1. Python ---
set "PY="
python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY ( py -3 -c "import sys" >nul 2>nul && set "PY=py -3" )
if not defined PY (
  echo.
  echo  Python nao encontrado. Instalando sozinho pelo Windows ^(1 a 3 minutos, so uma vez^)...
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
  for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
)
if not defined PY (
  echo.
  echo  [ERRO] Nao consegui instalar o Python sozinho.
  echo         Instale em https://www.python.org/downloads/ e MARQUE a caixa
  echo         "Add python.exe to PATH" na primeira tela. Depois abra este arquivo de novo.
  goto :fim
)
echo  Python: %PY%

rem --- 2. bibliotecas (instala sozinho se faltar) ---
%PY% -c "import fastapi, uvicorn, multipart, pymupdf, pdfminer, PIL, pptx" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Instalando as bibliotecas do PRISMA ^(na primeira vez ou quando chega uma nova; 1 a 3 minutos^)...
  %PY% -m pip install --disable-pip-version-check -r backend\requirements-nuvem.txt
  if errorlevel 1 (
    echo.
    echo  [ERRO] A instalacao falhou. Confira a internet e tente de novo.
    goto :fim
  )
)

rem --- 2b. IA: agora se escolhe na pagina Administracao (nada de colar chave nesta janela preta) ---
set "TEM_IA="
if exist "backend\.env" findstr /r /c:"^PRISMA_IA=..*" /c:"^GEMINI_API_KEY=..*" "backend\.env" >nul 2>nul && set "TEM_IA=1"
if not defined TEM_IA (
  echo.
  echo  Nenhuma IA escolhida ainda. Quando o site abrir, va para a pagina Administracao:
  echo  escolha a IA, cole a chave e clique em "Testar agora". So uma vez.
)

rem --- 3. cloudflared (baixa sozinho se faltar) ---
set "CF="
where cloudflared >nul 2>nul && set "CF=cloudflared"
if not defined CF if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" set "CF=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
if not defined CF if exist "%~dp0ferramentas\cloudflared.exe" set "CF=%~dp0ferramentas\cloudflared.exe"
if not defined CF (
  echo.
  echo  Baixando o cloudflared ^(cria o link publico, ~40 MB, so uma vez^)...
  if not exist "%~dp0ferramentas" mkdir "%~dp0ferramentas"
  curl.exe -L --fail -o "%~dp0ferramentas\cloudflared.exe" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
  if exist "%~dp0ferramentas\cloudflared.exe" set "CF=%~dp0ferramentas\cloudflared.exe"
)

rem --- 4. servidor (janela propria, que fica aberta para mostrar erros) ---
echo.
echo  Fechando qualquer PRISMA antigo que ainda esteja ligado...
for /f "tokens=5" %%P in ('netstat -ano ^| findstr /r /c:":8000 .*LISTENING"') do taskkill /f /pid %%P >nul 2>nul
taskkill /f /fi "WINDOWTITLE eq PRISMA servidor*" >nul 2>nul
timeout /t 2 /nobreak >nul
echo  Ligando o servidor do PRISMA ^(versao desta pasta^)...
start "PRISMA servidor (nao feche)" /min cmd /k "cd /d "%~dp0backend" && %PY% -X utf8 -m adaptador.api"

set /a N=0
:espera
set /a N+=1
curl.exe -s -o nul http://127.0.0.1:8000/ && goto :no_ar
if %N% GEQ 40 (
  echo.
  echo  [ERRO] O servidor nao respondeu em 40 segundos.
  echo         Abra a janela "PRISMA servidor" na barra de tarefas: o motivo esta escrito nela.
  echo         ^(Porta 8000 ocupada? Feche outras janelas do PRISMA e tente de novo.^)
  goto :fim
)
timeout /t 1 /nobreak >nul
goto :espera

:no_ar
echo  Servidor no ar: http://127.0.0.1:8000  ^(pasta: %~dp0^)
if defined TEM_IA ( start "" http://127.0.0.1:8000/compartilhar.html ) else ( start "" http://127.0.0.1:8000/admin.html )

if not defined CF (
  echo.
  echo  [AVISO] Nao consegui o cloudflared, entao NAO ha link publico.
  echo          O site funciona so neste computador, em http://127.0.0.1:8000
  goto :fim
)

echo.
echo  Criando o link publico. Ele so aparece quando ja estiver funcionando
echo  ^(leva ate 1 minuto^). Se o Windows perguntar sobre o firewall, clique em Permitir.
echo  Para desligar: feche esta janela e a janela "PRISMA servidor".
echo.
pushd "%~dp0backend"
%PY% -X utf8 -m adaptador.tunel "%CF%"
popd

:fim
echo.
echo  Pressione qualquer tecla para fechar esta janela.
pause >nul
endlocal
