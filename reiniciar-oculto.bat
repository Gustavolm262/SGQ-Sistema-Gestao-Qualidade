@echo off
chcp 65001 >nul
:: Reinicia o SGQ ESCONDIDO (sem janela). Use depois de atualizar ficheiros.
:: Fecha qualquer servidor antigo (mesmo o que arrancou por outro meio) e volta a abrir.

:: pede permissoes de administrador sozinho (a tarefa do Windows corre elevada)
net session >nul 2>&1
if errorlevel 1 (
  echo A pedir permissao de administrador...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

cd /d "%~dp0"

:: cria (ou refaz) o atalho "SGQ" na area de trabalho do utilizador (um so; apaga o da area de trabalho publica, que fazia aparecer dois)
set "SGQ_URL=http://localhost:8080/"
powershell -NoProfile -Command "$s=New-Object -ComObject WScript.Shell; $u=[Environment]::GetFolderPath('Desktop'); $p=[Environment]::GetFolderPath('CommonDesktopDirectory'); foreach($x in @('SGQ.url','SGQ.lnk')){ if($p){ Remove-Item (Join-Path $p $x) -Force -ErrorAction SilentlyContinue } }; try{ $l=$s.CreateShortcut((Join-Path $u 'SGQ.url')); $l.TargetPath=$env:SGQ_URL; $l.Save(); Write-Host ('Atalho SGQ criado em: '+$u) }catch{ Write-Host 'Nao foi possivel criar o atalho.' }"

echo A parar o SGQ antigo...
schtasks /end /tn "SGI servidor" >nul 2>&1
:: termina o ciclo do iniciar-sgi.bat e qualquer python a correr o server.py
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.CommandLine -like '*server.py*') -or ($_.CommandLine -like '*iniciar-sgi.bat*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
timeout /t 3 >nul

echo A arrancar o SGQ escondido...
start "" wscript.exe "%~dp0iniciar-sgi-oculto.vbs"

echo A aguardar o servidor...
timeout /t 8 >nul
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:8080/api/aparencia' -TimeoutSec 5; Write-Host 'SGQ a funcionar (novo servidor ativo).' } catch { Write-Host 'Nao respondeu ainda. Espere mais uns segundos e abra o site; se falhar, veja dados\servidor.log' }"
echo.
echo Agora carregue em Ctrl+F5 no navegador.
pause
