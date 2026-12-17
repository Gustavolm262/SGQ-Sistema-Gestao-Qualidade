@echo off
chcp 65001 >nul
echo A parar o SGQ...
schtasks /end /tn "SGI servidor" >nul 2>&1
taskkill /f /im python.exe >nul 2>&1
echo SGQ parado. Para voltar a arrancar: duplo clique em iniciar-sgi-oculto.vbs
pause
