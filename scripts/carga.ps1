$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw 'Node não encontrado' }
node (Join-Path $Root 'scripts/inicializar-postgres.js')
if ($LASTEXITCODE -ne 0) { throw "Inicialização interrompida (código $LASTEXITCODE)" }
