# PowerShell 7+ nativo. Não executar sem autorização expressa do Tech Lead.
[CmdletBinding()]
param(
    [switch]$ExecuteApproved,
    [Alias('Profile')][ValidateSet('backend-control','integrated')][string]$BenchmarkProfile,
    [string]$Out,
    [string]$Python = 'python'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $ExecuteApproved) { throw 'Carga não autorizada; aguarde Tech Lead.' }
if (-not $BenchmarkProfile -or -not $Out) { throw 'Informe -Profile e -Out (novo diretório).' }
if (-not $IsWindows) { throw 'Utilize este runner no Windows; no Linux utilize run_pair.sh.' }

function Assert-Native([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step falhou (exit $LASTEXITCODE)." }
}
function Save-Lines([string]$Path, $Lines) {
    # UTF-8 sem BOM, com fim de linha nativo; a comparação normaliza CRLF/LF.
    Set-Content -LiteralPath $Path -Value @($Lines) -Encoding utf8NoBOM
}
function Assert-EqualText([string]$First,[string]$Second) {
    $a = (Get-Content -LiteralPath $First -Raw -Encoding UTF8).Replace("`r`n","`n").TrimEnd("`n")
    $b = (Get-Content -LiteralPath $Second -Raw -Encoding UTF8).Replace("`r`n","`n").TrimEnd("`n")
    if ($a -cne $b) { throw "Integridade divergente: $First / $Second" }
}
function Inventory([string]$Database,[string]$Destination) {
    $sql = Get-Content 'docs/benchmark/to-be/database/integridade.sql' -Raw -Encoding UTF8
    $lines = $sql | docker exec -i pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U $env:PGR_DB_USER -d $Database
    Assert-Native "inventário $Database"
    Save-Lines "$Destination-integrity.txt" $lines
    $lines = docker exec -i pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U $env:PGR_DB_USER -d $Database -c "select indexname,indexdef from pg_indexes where schemaname='public' order by indexname"
    Assert-Native "índices $Database"
    Save-Lines "$Destination-indexes.txt" $lines
}

function Run-One([string]$Version,[int]$Round,[int]$Concurrency) {
    $dll = if ($Version -eq 'as-is') { $script:legacyDll } else { $script:tobeDll }
    $env:PGR_DB_NAME = if ($Version -eq 'as-is') { $script:oldDb } else { $script:newDb }
    $dir = Join-Path $script:output "round-$Round-c$Concurrency-$Version"
    # Não interrompe processos de terceiros.
    if (Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 3300) { throw 'Porta 3300 ocupada; interrompa somente seus próprios serviços antes de medir.' }
    $process = Start-Process -FilePath $script:dotnetExe -ArgumentList ('"{0}"' -f $dll) -PassThru -NoNewWindow `
        -RedirectStandardOutput "$dir-api.log" -RedirectStandardError "$dir-api-stderr.log"
    try {
        $ready = $false
        for ($i=0; $i -lt 30; $i++) {
            $process.Refresh()
            if ($process.HasExited) { throw "API encerrou antes da prontidão: $Version" }
            try {
                $health = Invoke-RestMethod -Uri 'http://127.0.0.1:3300/health' -TimeoutSec 3 -NoProxy
                if ($health.status -eq 'ok' -and $health.banco -eq 'postgres' -and $health.servico -eq 'cr-digital-legado') {
                    $health | ConvertTo-Json -Depth 8 | Set-Content "$dir-health.json" -Encoding utf8NoBOM
                    $ready = $true
                    break
                }
            } catch { Write-Verbose "Aguardando prontidão de $Version" }
            Start-Sleep -Seconds 1
        }
        if (-not $ready) { throw "API não ficou pronta: $Version" }
        & $Python (Join-Path $PSScriptRoot 'collect.py') --execute-approved --pid $process.Id --out $dir `
            --version $Version --profile $BenchmarkProfile --round $Round --concurrency $Concurrency --warmup 12 --repeat 200 2>&1 |
            Tee-Object -FilePath "$dir.log"
        Assert-Native "coleta $Version"
    } finally {
        $process.Refresh()
        if (-not $process.HasExited) {
            Stop-Process -InputObject $process
            $process.WaitForExit()
        }
        $process.Dispose()
    }
}

$script:output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
if (Test-Path -LiteralPath $output) { throw 'Diretório de saída já existe.' }
foreach ($name in 'LEGACY_DLL','TOBE_DLL','LEGACY_COMMIT','TOBE_COMMIT') {
    if (-not [Environment]::GetEnvironmentVariable($name,'Process')) { throw "Informe $name." }
}
$script:legacyDll = (Resolve-Path -LiteralPath $env:LEGACY_DLL).Path
$script:tobeDll = (Resolve-Path -LiteralPath $env:TOBE_DLL).Path
$script:oldDb = if ($env:CR_BENCH_ORIGINAL_DB) { $env:CR_BENCH_ORIGINAL_DB } else { 'pgr_teste' }
$script:newDb = if ($BenchmarkProfile -eq 'integrated') {
    if ($env:CR_BENCH_OPTIMIZED_DB) { $env:CR_BENCH_OPTIMIZED_DB } else { 'pgr_docker_integration' }
} else { $oldDb }
if ($oldDb -notmatch '^[a-zA-Z0-9_]+$' -or $newDb -notmatch '^[a-zA-Z0-9_]+$') { throw 'Nome de banco inválido.' }
if ($BenchmarkProfile -eq 'integrated' -and $oldDb -eq $newDb) { throw 'Perfil integrado requer clone distinto.' }
$root = git -C $PSScriptRoot rev-parse --show-toplevel
Assert-Native 'Localização Git'
$script:dotnetExe = (Get-Command dotnet -CommandType Application | Select-Object -First 1).Source
$originalEnv = @{}
foreach ($name in 'PGR_DB_HOST','PGR_DB_PORT','PGR_DB_NAME','PGR_DB_USER','PGR_DB_PASSWORD','ASPNETCORE_URLS','PORT','PYTHONDONTWRITEBYTECODE') {
    $originalEnv[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
}
Push-Location $root
$previousEncoding = [Console]::OutputEncoding
try {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    [Console]::OutputEncoding = $OutputEncoding
    $env:PGR_DB_HOST='127.0.0.1'; $env:PGR_DB_PORT='55432'
    if (-not $env:PGR_DB_USER) { $env:PGR_DB_USER='pgr_dev' }
    if (-not $env:PGR_DB_PASSWORD) { $env:PGR_DB_PASSWORD='pgr_dev_password' }
    $env:ASPNETCORE_URLS='http://127.0.0.1:3300'; $env:PORT='3300'; $env:PYTHONDONTWRITEBYTECODE='1'
    # Confirma dependências Windows e named pipe sem enviar carga HTTP à API.
    & $Python -c "import sys; sys.path.insert(0, sys.argv[1]); import psutil,docker,win32pipe; from resources import docker_named_pipe; docker_named_pipe()" $PSScriptRoot
    Assert-Native 'Dependências e contexto Docker'
    New-Item -ItemType Directory -Path $output | Out-Null
    $metadata=@()
    $metadata += (Get-Date).ToUniversalTime().ToString('o')
    $metadata += git rev-parse HEAD; Assert-Native 'Git HEAD'
    $metadata += (Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture,TotalVisibleMemorySize,FreePhysicalMemory | Format-List | Out-String)
    $metadata += (Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | Format-List | Out-String)
    $metadata += "logical_cpu_count=$([Environment]::ProcessorCount)"
    $metadata += & $Python --version; Assert-Native 'Python'
    $metadata += & $dotnetExe --list-sdks; Assert-Native 'SDKs'
    $metadata += & $dotnetExe --list-runtimes; Assert-Native 'Runtimes'
    $metadata += docker version --format '{{.Server.Version}}'; Assert-Native 'Docker version'
    $metadata += docker info --format 'os={{.OSType}} cpus={{.NCPU}} memory={{.MemTotal}}'; Assert-Native 'Docker VM'
    $metadata += docker inspect pgr-postgres --format 'image={{.Image}} memory={{.HostConfig.Memory}} nano_cpus={{.HostConfig.NanoCpus}}'; Assert-Native 'DB image'
    $metadata += "legacy_commit=$env:LEGACY_COMMIT","tobe_commit=$env:TOBE_COMMIT","profile=$BenchmarkProfile","platform=windows"
    $metadata += (Get-FileHash -Algorithm SHA256 -LiteralPath $legacyDll,$tobeDll | Format-List | Out-String)
    Save-Lines (Join-Path $output 'environment.txt') $metadata

    $hashLog = foreach ($line in Get-Content 'docs/benchmark/as-is/backend/dataset-sha256.txt') {
        if ($line -notmatch '^([0-9a-fA-F]{64})\s+(.+)$') { throw 'Manifesto de hash inválido.' }
        $expected=$Matches[1]; $file=$Matches[2]
        # Git no Windows pode converter os CSVs para CRLF; validar bytes originais (veja README).
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ine $expected) { throw "SHA-256 divergente: $file" }
        "$file : OK"
    }
    Save-Lines (Join-Path $output 'csv-check.log') $hashLog
    Inventory $oldDb (Join-Path $output 'asis-before')
    Inventory $newDb (Join-Path $output 'tobe-before')
    Assert-EqualText "$output/asis-before-integrity.txt" "$output/tobe-before-integrity.txt"
    Assert-EqualText 'docs/integracao/docker/backend/integrity-pgr_teste.txt' "$output/asis-before-integrity.txt"
    Assert-EqualText 'docs/integracao/docker/backend/original-indexes-before.txt' "$output/asis-before-indexes.txt"
    if ($BenchmarkProfile -eq 'integrated') {
        Assert-EqualText 'docs/integracao/docker/backend/optimized-indexes.txt' "$output/tobe-before-indexes.txt"
    } else { Assert-EqualText "$output/asis-before-indexes.txt" "$output/tobe-before-indexes.txt" }
    $settings = docker exec -i pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U $env:PGR_DB_USER -d $oldDb -c 'select version(); show shared_buffers; show max_connections; show work_mem;'
    Assert-Native 'DB settings'; Save-Lines "$output/db-settings.txt" $settings

    foreach ($c in 1,4) {
        foreach ($round in 1,2,3) {
            $versions = if ($round % 2) { 'as-is','to-be' } else { 'to-be','as-is' }
            foreach ($version in $versions) { Run-One $version $round $c }
        }
    }
    Inventory $oldDb (Join-Path $output 'asis-after')
    Inventory $newDb (Join-Path $output 'tobe-after')
    foreach ($label in 'asis','tobe') {
        Assert-EqualText "$output/$label-before-integrity.txt" "$output/$label-after-integrity.txt"
        Assert-EqualText "$output/$label-before-indexes.txt" "$output/$label-after-indexes.txt"
    }
    New-Item -ItemType File -Path "$output/complete" | Out-Null
    & $Python (Join-Path $PSScriptRoot 'compare.py') $output
    Assert-Native 'Comparação'
} finally {
    [Console]::OutputEncoding = $previousEncoding
    Pop-Location
    foreach ($name in $originalEnv.Keys) {
        [Environment]::SetEnvironmentVariable($name,$originalEnv[$name],'Process')
    }
}
