@echo off
setlocal EnableExtensions EnableDelayedExpansion
rem ====================================================================
rem  SGQ - instalacao num so passo (Windows)
rem  Duplo clique, ou:  instalar.bat   (instalar/atualizar o servico)
rem                     instalar.bat desinstalar   (retira o servico e a regra do firewall)
rem  Cria as pastas, encontra (ou instala) o Python, instala as dependencias,
rem  regista o servico "SGI servidor" (arranca com o Windows, sem janela)
rem  e abre a porta no firewall. Pode correr de novo sem estragar nada.
rem ====================================================================
cd /d "%~dp0"
set "PASTA=%CD%"
set "TAREFA=SGI servidor"

rem --- precisa de administrador: pede-o sozinho
net session >nul 2>&1
if errorlevel 1 (
  echo A pedir permissao de administrador...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%*' -Verb RunAs -WorkingDirectory '%PASTA%'"
  exit /b
)

if /i "%~1"=="desinstalar" goto :desinstalar

echo.
echo === 1/6  Pastas ===
if not exist "dados" mkdir "dados"
if not exist "dados\copias" mkdir "dados\copias"
if not exist "config.ini" (
  if exist "config.exemplo.ini" (
    copy /y "config.exemplo.ini" "config.ini" >nul
    echo Criado config.ini a partir do exemplo. Abra-o e ponha os dados do PostgreSQL ^(ver docs\mudar-de-servidor.md^).
  ) else (
    echo AVISO: nao ha config.ini nem config.exemplo.ini.
  )
) else (
  echo config.ini ja existe: mantido.
)

echo.
echo === 2/6  Python ===
set "PY="
if exist "%PASTA%\python\python.exe" set "PY=%PASTA%\python\python.exe"
if not defined PY call :procurar_python
if not defined PY (
  echo Python nao encontrado. A tentar instalar com o winget ^(para todos os utilizadores^)...
  where winget >nul 2>&1
  if not errorlevel 1 (
    winget install --id Python.Python.3.12 -e --scope machine --silent --accept-package-agreements --accept-source-agreements
    call :procurar_python
  )
)
if not defined PY (
  echo.
  echo ERRO: nao foi possivel encontrar nem instalar o Python.
  echo   Instale o Python 3.10 ou mais recente em https://www.python.org/downloads/windows/
  echo   ^(marque "Add python.exe to PATH" e "Install for all users"^) e corra este ficheiro de novo.
  echo   Alternativa sem internet: copie uma pasta Python "embeddable" para "%PASTA%\python".
  goto :fim_erro
)
echo Python: %PY%
"%PY%" -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" || (echo ERRO: e preciso Python 3.9 ou mais recente. & goto :fim_erro)

echo.
echo === 3/6  Dependencias ===
if exist "requirements.txt" (
  "%PY%" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 echo AVISO: nao foi possivel instalar as dependencias ^(sem internet?^). Se o programa nao abrir, instale-as depois com:  "%PY%" -m pip install -r requirements.txt
)

echo.
echo === 4/6  Servico ===
rem o ficheiro tem "iniciar-sgi" no nome: assim o programa sabe que tem um supervisor e o botao Reiniciar do site funciona sozinho
> "iniciar-sgi-servico.cmd" (
  echo @echo off
  echo rem Gerado por instalar.bat. Mantem o servidor SGQ a correr: se ele terminar ^(reinicio pedido no site, erro...^), arranca outra vez.
  echo cd /d "%PASTA%"
  echo set SGQ_SUPERVISOR=1
  echo :ciclo
  echo echo %%date%% %%time%%  a iniciar ^>^> "dados\servico.log"
  echo "%PY%" server.py --rede --sem-browser
  echo echo %%date%% %%time%%  terminou com o codigo %%errorlevel%% ^>^> "dados\servico.log"
  echo ping -n 6 127.0.0.1 ^>nul
  echo goto ciclo
)
schtasks /Delete /TN "%TAREFA%" /F >nul 2>&1
schtasks /Create /TN "%TAREFA%" /TR "\"%PASTA%\iniciar-sgi-servico.cmd\"" /SC ONSTART /RU SYSTEM /RL HIGHEST /F
if errorlevel 1 (
  echo ERRO: nao foi possivel registar o servico.
  goto :fim_erro
)

echo.
echo === 5/6  Firewall ===
set "PORTA=8080"
for /f "usebackq delims=" %%a in (`"%PY%" -c "import configparser;c=configparser.ConfigParser();c.read('config.ini',encoding='utf-8');print(int(c.get('servidor','porta',fallback='8080')))" 2^>nul`) do set "PORTA=%%a"
netsh advfirewall firewall delete rule name="%TAREFA%" >nul 2>&1
netsh advfirewall firewall add rule name="%TAREFA%" dir=in action=allow protocol=TCP localport=%PORTA% >nul
echo Porta %PORTA% aberta para a rede local.

echo.
echo === 6/6  Arrancar ===
schtasks /End /TN "%TAREFA%" >nul 2>&1
rem se ja havia um servidor aberto a mao, pede-lhe para terminar
if exist "parar-sgi.bat" call "parar-sgi.bat" >nul 2>&1
schtasks /Run /TN "%TAREFA%"
echo.
echo Pronto. O servidor arranca sozinho com o Windows.
echo   Endereco neste computador:  http://localhost:%PORTA%
echo   Registo do arranque:        dados\servico.log   ^(e dados\servidor.log^)
echo   Se nao abrir:               docs\se-nao-abre.md
echo.
pause
exit /b 0

:procurar_python
rem 1) py launcher  2) python no PATH (ignora o falso "python" da Microsoft Store)  3) locais habituais
for /f "usebackq delims=" %%p in (`py -3 -c "import sys;print(sys.executable)" 2^>nul`) do if not defined PY set "PY=%%p"
if defined PY goto :eof
for /f "usebackq delims=" %%p in (`python -c "import sys;print(sys.executable)" 2^>nul`) do if not defined PY set "PY=%%p"
if defined PY goto :eof
for /d %%d in ("%ProgramFiles%\Python3*") do if exist "%%d\python.exe" set "PY=%%d\python.exe"
for /d %%d in ("%ProgramFiles(x86)%\Python3*") do if exist "%%d\python.exe" if not defined PY set "PY=%%d\python.exe"
goto :eof

:desinstalar
echo A retirar o servico e a regra do firewall...
schtasks /End /TN "%TAREFA%" >nul 2>&1
schtasks /Delete /TN "%TAREFA%" /F
netsh advfirewall firewall delete rule name="%TAREFA%" >nul 2>&1
echo Feito. Os dados e o config.ini nao foram apagados.
pause
exit /b 0

:fim_erro
echo.
pause
exit /b 1
