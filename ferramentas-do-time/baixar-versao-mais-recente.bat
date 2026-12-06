@echo off
chcp 65001 >nul
rem Baixa a versão mais recente da PRISMA (a main do GitHub, com o trabalho do Gabriel e do Ricardo já juntado)
rem e guarda em Downloads\PRISMA_project\versoes. Fica só com as 3 mais novas (as outras são apagadas).
set DESTINO=%USERPROFILE%\Downloads\PRISMA_project\versoes
if not exist "%DESTINO%" mkdir "%DESTINO%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$d='%DESTINO%'; $n=Get-Date -Format 'yyyy-MM-dd_HHmm'; $z=Join-Path $d ('PRISMA-'+$n+'.zip');" ^
  "try { Invoke-WebRequest -UseBasicParsing 'https://github.com/pibic68-stack/prisma/archive/refs/heads/main.zip' -OutFile $z; Write-Host ('Baixado: '+$z) } catch { Write-Host 'Nao consegui baixar. Confira a internet.'; exit 1 };" ^
  "Get-ChildItem $d -Filter 'PRISMA-*.zip' | Sort-Object LastWriteTime -Descending | Select-Object -Skip 3 | ForEach-Object { Remove-Item $_.FullName; Write-Host ('Apagado (antigo): '+$_.Name) }"
echo.
echo Pronto. Para usar: botao direito no zip mais novo, "Extrair tudo", e dois cliques em publicar.bat.
explorer "%DESTINO%"
pause
