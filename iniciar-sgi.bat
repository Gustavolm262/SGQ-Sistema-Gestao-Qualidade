@echo off
chcp 65001 >nul
title SGQ - servidor (nao feche esta janela)
cd /d "%~dp0"
:: tira o bloqueio de seguranca do Windows (ficheiros vindos de um zip descarregado) para nao voltar a pedir confirmacao
powershell -NoProfile -Command "Get-ChildItem -LiteralPath '%~dp0' -Recurse -File | Unblock-File -ErrorAction SilentlyContinue" >nul 2>&1
echo ==========================================================
echo   SGQ em rede. Outros computadores abrem um destes enderecos:
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo      http://%%a:8080
echo ==========================================================
echo.
:inicio
python server.py --rede --sem-browser
echo.
echo O servidor parou. A reiniciar em 5 segundos... (feche a janela para sair)
timeout /t 5 >nul
goto inicio
