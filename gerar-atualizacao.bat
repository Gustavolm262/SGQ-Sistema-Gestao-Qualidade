@echo off
chcp 65001 >nul
:: Gera o pacote de atualização (.zip) só com o código do programa, pronto para enviar ao servidor.
:: Use na pasta do programa (a do server.py), depois de testar tudo. Não leva dados/, config.ini nem tests/.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); Invoke-Expression $t.Substring($t.LastIndexOf('##PS##')+6)"
echo.
pause
exit /b
##PS##
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$raiz = (Get-Location).Path
$vf = Join-Path $raiz 'sgq\nucleo\versao.py'
if (-not (Test-Path $vf)) {
  Write-Host ''
  Write-Host 'ERRO: este ficheiro tem de estar na pasta do programa (a que tem o server.py e a pasta sgq).' -ForegroundColor Red
  return
}
$m = [regex]::Match([IO.File]::ReadAllText($vf), '(?m)^VERSAO\s*=\s*["'']([0-9.]+)["'']')
$ver = if ($m.Success) { $m.Groups[1].Value } else { 'sem-versao' }
$saida = Join-Path $raiz 'atualizacoes-geradas'
New-Item -ItemType Directory -Force -Path $saida | Out-Null
$zip = Join-Path $saida ('atualizacao-' + $ver + '.zip')
if (Test-Path $zip) { Remove-Item $zip -Force }

# só o código: pastas sgq, static e docs + os ficheiros soltos da raiz (nunca dados, config.ini, tests nem caches)
$lista = New-Object System.Collections.ArrayList
foreach ($d in 'sgq', 'static', 'docs') {
  $p = Join-Path $raiz $d
  if (Test-Path $p) { Get-ChildItem $p -Recurse -File | ForEach-Object { [void]$lista.Add($_) } }
}
$raizOk = '^(server\.py|migrar_para_postgres\.py|LEIA-ME\.md|README\.md|config\.exemplo\.ini|requirements\.txt|Dockerfile|docker-compose\.yml|sgi\.service|[A-Za-z0-9._-]+\.(bat|vbs))$'
Get-ChildItem $raiz -File | Where-Object { $_.Name -match $raizOk } | ForEach-Object { [void]$lista.Add($_) }

$excluir = '\\(__pycache__|\.git|node_modules)\\'
$arq = [IO.Compression.ZipFile]::Open($zip, 'Create')
$n = 0
try {
  foreach ($f in $lista) {
    if ($f.FullName -match $excluir -or $f.Extension -eq '.pyc' -or $f.Name -eq 'config.ini' -or $f.Name -eq 'config.ini.bak') { continue }
    $nome = $f.FullName.Substring($raiz.Length).TrimStart('\', '/') -replace '\\', '/'
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($arq, $f.FullName, $nome, 'Optimal')
    $n++
  }
} finally { $arq.Dispose() }

$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host ''
Write-Host ('Pronto: versão ' + $ver + ', ' + $n + ' ficheiros, ' + $mb + ' MB.') -ForegroundColor Green
Write-Host ('Ficheiro: ' + $zip)
Write-Host 'Envie-o em Configurações > Manutenção > Atualização, no servidor.'
if ($mb -gt 100) { Write-Host 'ATENÇÃO: passa dos 100 MB, o limite da atualização guiada. Veja se entrou alguma pasta a mais.' -ForegroundColor Yellow }
elseif ($mb -gt 20) { Write-Host 'Aviso: maior do que o normal (o programa costuma ter poucos MB). Confira se entrou alguma pasta a mais.' -ForegroundColor Yellow }
Start-Process explorer.exe -ArgumentList ('/select,"' + $zip + '"')
