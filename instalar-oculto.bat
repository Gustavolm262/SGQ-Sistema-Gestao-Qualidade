@echo off
chcp 65001 >nul
:: desbloqueia ANTES de pedir administrador: assim o aviso nao volta a aparecer na reabertura elevada
powershell -NoProfile -Command "Get-ChildItem -LiteralPath '%~dp0' -Recurse -File | Unblock-File -ErrorAction SilentlyContinue" >nul 2>&1
:: Execute como ADMINISTRADOR (botao direito > Executar como administrador).
net session >nul 2>&1
if errorlevel 1 (
  echo Execute este ficheiro como ADMINISTRADOR.
  pause
  exit /b 1
)
cd /d "%~dp0"
:: 1) tarefa: arranca escondido quando iniciar sessao no Windows
schtasks /create /tn "SGI servidor" /tr "wscript.exe \"%~dp0iniciar-sgi-oculto.vbs\"" /sc onlogon /rl highest /f
:: 2) atalho do site na area de trabalho
powershell -NoProfile -Command "$d=[Environment]::GetFolderPath('Desktop'); Set-Content -Path (Join-Path $d 'SGQ.url') -Value \"[InternetShortcut]`r`nURL=http://localhost:8080`r`n\" -Encoding ASCII; Write-Host ('Atalho criado em ' + $d)"
:: 3) arrancar agora
schtasks /run /tn "SGI servidor"
echo.
echo Pronto. O SGQ esta a arrancar escondido. Daqui a ~10 segundos abra o atalho "SGQ" da area de trabalho.
pause
