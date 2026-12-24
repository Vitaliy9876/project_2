param(
    [switch]$Docker,
    [switch]$Postgres,
    [switch]$NoBrowser,
    [switch]$NoWait
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if ($Docker -and $Postgres) {
    Write-Host 'Флаги -Docker и -Postgres нельзя использовать одновременно.'
    exit 1
}

function Invoke-DockerQuietly {
    param(
        [string]$Docker,
        [string[]]$Arguments
    )
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Docker @Arguments *> $null
        return $LASTEXITCODE
    } catch {
        return 1
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Require-Docker {
    $dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
    if (-not $dockerCommand) {
        throw 'Docker не найден. Установите и запустите Docker Desktop (или запускайте без флага -Postgres / -Docker — тогда используется SQLite).'
    }
    $dockerPath = $dockerCommand.Source
    if ((Invoke-DockerQuietly -Docker $dockerPath -Arguments @('info')) -ne 0) {
        throw 'Docker не запущен. Запустите Docker Desktop и повторите попытку.'
    }
    if ((Invoke-DockerQuietly -Docker $dockerPath -Arguments @('compose', 'version')) -ne 0) {
        throw 'Плагин Docker Compose не найден. Обновите Docker Desktop.'
    }
    return $dockerPath
}

function Get-DotEnvValue {
    param(
        [string]$Name,
        [string]$Default
    )
    $envFile = Join-Path $root '.env'
    if (-not (Test-Path $envFile)) {
        return $Default
    }
    foreach ($line in Get-Content -Path $envFile -Encoding UTF8) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith('#')) {
            continue
        }
        $parts = $trimmed -split '=', 2
        if ($parts.Count -eq 2 -and $parts[0].Trim() -eq $Name) {
            $value = $parts[1].Trim()
            if (
                $value.Length -ge 2 -and
                (
                    ($value.StartsWith('"') -and $value.EndsWith('"')) -or
                    ($value.StartsWith("'") -and $value.EndsWith("'"))
                )
            ) {
                $value = $value.Substring(1, $value.Length - 2)
            }
            if ($value) {
                return $value
            }
        }
    }
    return $Default
}

if ($Docker) {
    try {
        $dockerPath = Require-Docker
    } catch {
        Write-Host $_.Exception.Message
        exit 1
    }
    Write-Host 'Запуск через Docker Compose (PostgreSQL + backend + frontend): http://localhost:3000'
    & $dockerPath compose up --build
    exit $LASTEXITCODE
}

$nodeVersion = 'v22.24.0'
$minNodeVersion = [version]'22.22.0'

function Invoke-Download {
    param(
        [string]$Url,
        [string]$OutFile,
        [int]$Attempts = 3
    )
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch {
        # В новых версиях .NET актуальный TLS выбирается автоматически.
    }
    $previousProgress = $ProgressPreference
    $ProgressPreference = 'SilentlyContinue'
    try {
        for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
            try {
                Remove-Item -Force -ErrorAction SilentlyContinue $OutFile
                Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing -TimeoutSec 600
                if ((Test-Path $OutFile) -and ((Get-Item $OutFile).Length -gt 0)) {
                    return
                }
            } catch {
                if ($attempt -eq $Attempts) {
                    throw
                }
                Start-Sleep -Seconds 2
            }
        }
        throw "Не удалось скачать $Url"
    } finally {
        $ProgressPreference = $previousProgress
    }
}

function Get-WindowsArchSuffix {
    if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
        return 'aarch64'
    }
    return 'x86_64'
}

function Install-Uv {
    $toolsDir = Join-Path $root '.tools'
    $uvDir = Join-Path $toolsDir 'uv'
    New-Item -ItemType Directory -Force -Path $uvDir | Out-Null
    $uvExe = Join-Path $uvDir 'uv.exe'
    $zipPath = Join-Path $toolsDir 'uv.zip'
    $arch = Get-WindowsArchSuffix
    $downloadUrl = "https://github.com/astral-sh/uv/releases/latest/download/uv-$arch-pc-windows-msvc.zip"
    Write-Host "      Скачиваем uv: $downloadUrl"
    Invoke-Download -Url $downloadUrl -OutFile $zipPath
    try {
        Expand-Archive -Path $zipPath -DestinationPath $uvDir -Force
    } finally {
        Remove-Item -Force -ErrorAction SilentlyContinue $zipPath
    }
    if (-not (Test-Path $uvExe)) {
        throw 'Не удалось распаковать uv.exe'
    }
    return $uvExe
}

function Find-Uv {
    $uvCommand = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCommand -and $uvCommand.Source) {
        return $uvCommand.Source
    }
    $candidates = @()
    if ($env:VK20_UV) {
        $candidates += $env:VK20_UV
    }
    $candidates += (Join-Path $root '.tools\uv\uv.exe')
    if ($env:USERPROFILE) {
        $candidates += (Join-Path $env:USERPROFILE '.local\bin\uv.exe')
        $candidates += (Join-Path $env:USERPROFILE '.cargo\bin\uv.exe')
    }
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path $candidate)) {
            return $candidate
        }
    }
    return $null
}

$uv = Find-Uv
if (-not $uv) {
    Write-Host 'uv не найден — скачиваем локальную копию в .tools\uv...'
    try {
        $uv = Install-Uv
    } catch {
        Write-Host "Не удалось скачать uv: $($_.Exception.Message)"
        Write-Host 'Проверьте подключение к интернету или установите uv вручную: https://docs.astral.sh/uv/'
        exit 1
    }
}

function Get-NodeVersion {
    param([string]$Dir)
    if (-not $Dir) {
        return $null
    }
    $nodeExe = Join-Path $Dir 'node.exe'
    if (-not (Test-Path $nodeExe)) {
        return $null
    }
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $raw = & $nodeExe --version 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw -match '^v?(\d+\.\d+\.\d+)') {
            return [version]$Matches[1]
        }
    } catch {
        # Неподходящий или повреждённый node.exe — считаем, что Node.js нет.
    } finally {
        $ErrorActionPreference = $previous
    }
    return $null
}

function Test-NodeDir {
    param([string]$Dir)
    if (-not $Dir) {
        return $false
    }
    if (-not (Test-Path (Join-Path $Dir 'node.exe'))) {
        return $false
    }
    if (-not (Test-Path (Join-Path $Dir 'npm.cmd'))) {
        return $false
    }
    $version = Get-NodeVersion -Dir $Dir
    return ($version -and $version -ge $minNodeVersion)
}

function Find-NodeDir {
    $candidates = @()
    if ($env:VK20_NODE_DIR) {
        $candidates += $env:VK20_NODE_DIR
    }
    $candidates += (Join-Path $root ".tools\node-$nodeVersion-win-x64")

    $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npmCommand) {
        $npmCommand = Get-Command npm -ErrorAction SilentlyContinue
    }
    if ($npmCommand -and $npmCommand.Source) {
        $candidates += (Split-Path -Parent $npmCommand.Source)
    }

    if ($env:ProgramFiles) {
        $candidates += (Join-Path $env:ProgramFiles 'nodejs')
    }
    if (${env:ProgramFiles(x86)}) {
        $candidates += (Join-Path ${env:ProgramFiles(x86)} 'nodejs')
    }
    if ($env:LOCALAPPDATA) {
        $candidates += (Join-Path $env:LOCALAPPDATA 'Programs\nodejs')
    }
    $candidates += (Join-Path $root '.tools\node')

    foreach ($candidate in $candidates) {
        if (Test-NodeDir -Dir $candidate) {
            return $candidate
        }
    }
    return $null
}

$nodeDir = Find-NodeDir
if (-not $nodeDir) {
    Write-Host "Подходящий Node.js (>= $minNodeVersion) не найден, скачиваем $nodeVersion..."
    $toolsDir = Join-Path $root '.tools'
    New-Item -ItemType Directory -Force -Path $toolsDir | Out-Null
    $zipPath = Join-Path $toolsDir "node-$nodeVersion-win-x64.zip"
    $downloadUrl = "https://nodejs.org/dist/$nodeVersion/node-$nodeVersion-win-x64.zip"
    try {
        Invoke-Download -Url $downloadUrl -OutFile $zipPath
        Expand-Archive -Path $zipPath -DestinationPath $toolsDir -Force
    } catch {
        Write-Host "Не удалось скачать Node.js: $($_.Exception.Message)"
        Write-Host 'Проверьте подключение к интернету или установите Node.js 22.22+ вручную: https://nodejs.org/'
        exit 1
    } finally {
        Remove-Item -Force -ErrorAction SilentlyContinue $zipPath
    }
    $nodeDir = Join-Path $toolsDir "node-$nodeVersion-win-x64"
    if (-not (Test-NodeDir -Dir $nodeDir)) {
        Write-Host 'Не удалось установить Node.js. Установите Node.js 22.22+ вручную: https://nodejs.org/'
        exit 1
    }
}

$env:Path = "$nodeDir;$env:Path"
$npm = Join-Path $nodeDir 'npm.cmd'

$runDir = Join-Path $root '.run'
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

$backendOut = Join-Path $runDir 'backend.log'
$backendErr = Join-Path $runDir 'backend.err.log'
$frontendOut = Join-Path $runDir 'frontend.log'
$frontendErr = Join-Path $runDir 'frontend.err.log'
foreach ($logFile in @($backendOut, $backendErr, $frontendOut, $frontendErr)) {
    Remove-Item -Force -ErrorAction SilentlyContinue $logFile
}

function Show-Log {
    param([string]$Path)
    if (Test-Path $Path) {
        Write-Host "--- $Path ---"
        Get-Content -Path $Path -Tail 30 -ErrorAction SilentlyContinue
    }
}

function Wait-ForUrl {
    param(
        [string]$Url,
        [int]$TimeoutSeconds,
        [System.Diagnostics.Process]$Process,
        [string]$LogPath
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if ($Process -and $Process.HasExited) {
            throw "Процесс завершился раньше времени. См. лог: $LogPath"
        }
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return
            }
        } catch {
            # Сервис ещё не поднялся — пробуем снова.
        }
        Start-Sleep -Milliseconds 500
    }
    throw "Не дождались запуска $Url"
}

function Wait-ForPostgres {
    param([int]$TimeoutSeconds)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        $exitCode = Invoke-DockerQuietly -Docker $docker -Arguments @(
            'compose', 'exec', '-T', 'postgres', 'sh', '-c',
            'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
        )
        if ($exitCode -eq 0) {
            return
        }
        Start-Sleep -Milliseconds 700
    }
    throw 'PostgreSQL в Docker не успел стать готовым. Проверьте: docker compose logs postgres'
}

function Get-ListeningPid {
    param([int]$Port)
    $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($connection) {
        return $connection.OwningProcess
    }
    return $null
}

function Stop-ProcessById {
    param([int]$ProcessId)
    if (-not $ProcessId) {
        return
    }
    if (-not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
        return
    }
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & taskkill /PID $ProcessId /T /F *> $null
    } catch {
        # Процесс мог завершиться между проверкой и вызовом taskkill.
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Stop-ProcessTree {
    param([System.Diagnostics.Process]$Process)
    if ($Process) {
        Stop-ProcessById -ProcessId $Process.Id
    }
}

function Get-ProcessInfo {
    param([int]$ProcessId)
    if (-not $ProcessId) {
        return $null
    }
    return Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
}

function Test-ProjectServerCommand {
    param([string]$Kind, [string]$CommandLine)
    if (-not $CommandLine) {
        return $false
    }
    if ($Kind -eq 'backend') {
        return $CommandLine -match 'uvicorn\s+main:app'
    }
    return $CommandLine -match 'nuxi(\.mjs)?|nuxt(\.mjs)?|npm-cli\.js.*run\s+dev|npm(\.cmd)?"?\s+run\s+dev'
}

function Stop-StaleProjectServer {
    param([int]$Port, [string]$Kind)
    $ownerPid = Get-ListeningPid -Port $Port
    if (-not $ownerPid) {
        return
    }
    $owner = Get-ProcessInfo -ProcessId $ownerPid
    $ownerCommand = if ($owner) { [string]$owner.CommandLine } else { '' }
    if (-not (Test-ProjectServerCommand -Kind $Kind -CommandLine $ownerCommand)) {
        throw "Порт $Port уже занят другой программой (PID $ownerPid). Закройте её и повторите запуск."
    }
    # Поднимаемся к родительским обёрткам (uv / npm / cmd), чтобы погасить всё дерево прошлого запуска.
    $targetPid = [int]$ownerPid
    $current = $owner
    for ($depth = 0; $depth -lt 6; $depth++) {
        if (-not $current) {
            break
        }
        $parent = Get-ProcessInfo -ProcessId $current.ParentProcessId
        if (-not $parent) {
            break
        }
        $parentCommand = [string]$parent.CommandLine
        if (Test-ProjectServerCommand -Kind $Kind -CommandLine $parentCommand) {
            $targetPid = [int]$parent.ProcessId
            $current = $parent
        } else {
            break
        }
    }
    Write-Host "      На порту $Port остался прошлый запуск VK 2.0 (PID $ownerPid) — останавливаем его..."
    Stop-ProcessById -ProcessId $targetPid
    Start-Sleep -Milliseconds 700
    $remainingPid = Get-ListeningPid -Port $Port
    if ($remainingPid) {
        Stop-ProcessById -ProcessId $remainingPid
        Start-Sleep -Milliseconds 500
    }
    if (Get-ListeningPid -Port $Port) {
        throw "Не удалось освободить порт $Port. Закройте процесс вручную и повторите запуск."
    }
}

$backendProcess = $null
$frontendProcess = $null
$backendListenerPid = $null
$frontendListenerPid = $null
$postgresStartedByScript = $false
$docker = $null

function Stop-AppProcesses {
    if ($frontendProcess) {
        Stop-ProcessTree $frontendProcess
    }
    if ($frontendListenerPid) {
        Stop-ProcessById $frontendListenerPid
    }
    if ($backendProcess) {
        Stop-ProcessTree $backendProcess
    }
    if ($backendListenerPid) {
        Stop-ProcessById $backendListenerPid
    }
}

function Stop-Postgres {
    if ($postgresStartedByScript -and $docker) {
        Invoke-DockerQuietly -Docker $docker -Arguments @('compose', 'stop', 'postgres') | Out-Null
    }
}

function Test-BackendVenvBroken {
    $venvDir = Join-Path $root '.venv'
    if (-not (Test-Path $venvDir)) {
        return $false
    }
    $pythonExe = Join-Path $venvDir 'Scripts\python.exe'
    if (-not (Test-Path $pythonExe)) {
        return $true
    }
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $pythonExe -c 'import sys' *> $null
        return ($LASTEXITCODE -ne 0)
    } catch {
        return $true
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Test-FrontendDepsReady {
    param(
        [string]$FrontendDir,
        [string]$MarkerFile,
        [string]$Marker
    )
    $nodeModules = Join-Path $FrontendDir 'node_modules'
    foreach ($item in @(
        'nuxt\package.json',
        'vue\package.json',
        '.bin\nuxt.cmd',
        '.package-lock.json'
    )) {
        if (-not (Test-Path (Join-Path $nodeModules $item))) {
            return $false
        }
    }
    if (-not (Test-Path $MarkerFile)) {
        return $false
    }
    $saved = Get-Content -Path $MarkerFile -Raw -ErrorAction SilentlyContinue
    return ($saved -and $saved.Trim() -eq $Marker)
}

try {
    Write-Host '[1/4] Готовим зависимости backend (uv sync)...'
    if (Test-BackendVenvBroken) {
        Write-Host '      .venv от другого компьютера или повреждено — пересоздаём окружение...'
        $venvDir = Join-Path $root '.venv'
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $venvDir
        if (Test-Path $venvDir) {
            throw 'Не удалось удалить старую папку .venv. Удалите её вручную и повторите запуск.'
        }
    }
    $env:UV_PYTHON_DOWNLOADS = 'automatic'
    & $uv sync --frozen
    if ($LASTEXITCODE -ne 0) {
        throw 'Не удалось установить зависимости backend (uv должен скачать Python 3.13 и пакеты — проверьте подключение к интернету)'
    }

    if ($Postgres) {
        Write-Host '[2/4] Поднимаем PostgreSQL в Docker и применяем миграции Alembic...'
        $docker = Require-Docker

        $previousErrorAction = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $runningServices = & $docker compose ps --status running --services 2>$null
        } finally {
            $ErrorActionPreference = $previousErrorAction
        }
        $postgresWasRunning = $false
        foreach ($service in @($runningServices)) {
            if ($service -and $service.Trim() -eq 'postgres') {
                $postgresWasRunning = $true
            }
        }

        & $docker compose up -d postgres
        if ($LASTEXITCODE -ne 0) {
            throw 'Не удалось запустить PostgreSQL через docker compose'
        }
        $postgresStartedByScript = -not $postgresWasRunning
        Wait-ForPostgres -TimeoutSeconds 60
        Write-Host '      PostgreSQL готов'

        $pgDb = Get-DotEnvValue -Name 'POSTGRES_DB' -Default 'vk20'
        $pgUser = Get-DotEnvValue -Name 'POSTGRES_USER' -Default 'vk20'
        $pgPassword = Get-DotEnvValue -Name 'POSTGRES_PASSWORD' -Default 'vk20'
        $pgPort = Get-DotEnvValue -Name 'POSTGRES_PORT' -Default '5432'
        $env:VK20_DATABASE_URL = "postgresql+psycopg://${pgUser}:${pgPassword}@localhost:${pgPort}/${pgDb}"

        & $uv run --frozen python -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            throw 'Не удалось применить миграции Alembic'
        }
        $dbInfo = "PostgreSQL в Docker (localhost:$pgPort/$pgDb), миграции Alembic применены"
    } else {
        Write-Host '[2/4] Готовим локальную SQLite-базу (демо-режим, без Docker)...'
        $dataDir = Join-Path $root '.data'
        New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
        $dbPath = Join-Path $dataDir 'vk20.db'
        $dbUrlPath = $dbPath -replace '\\', '/'
        $env:VK20_DATABASE_URL = "sqlite+aiosqlite:///$dbUrlPath"
        $dbInfo = "SQLite (демо-режим, без Docker): $dbPath"
    }

    Write-Host '[3/4] Запускаем backend (http://localhost:8000)...'
    $env:PYTHONUNBUFFERED = '1'
    $env:VK20_CORS_ORIGINS = '["http://localhost:3000"]'
    $env:VK20_SESSION_TTL_DAYS = '30'
    $env:VK20_SEED_DEMO = 'true'
    if (-not $env:VK20_MEDIA_DIR) {
        $env:VK20_MEDIA_DIR = Join-Path $root '.data\media'
    }

    Stop-StaleProjectServer -Port 8000 -Kind 'backend'

    $backendProcess = Start-Process -FilePath $uv `
        -ArgumentList @('run', '--frozen', 'python', '-m', 'uvicorn', 'main:app', '--app-dir', 'src', '--host', '127.0.0.1', '--port', '8000') `
        -WorkingDirectory $root `
        -RedirectStandardOutput $backendOut `
        -RedirectStandardError $backendErr `
        -WindowStyle Hidden `
        -PassThru

    try {
        Wait-ForUrl -Url 'http://127.0.0.1:8000/health' -TimeoutSeconds 45 -Process $backendProcess -LogPath $backendErr
    } catch {
        Show-Log $backendOut
        Show-Log $backendErr
        throw
    }
    $backendListenerPid = Get-ListeningPid -Port 8000
    Write-Host '      backend готов'

    Write-Host '[4/4] Готовим и запускаем frontend (http://localhost:3000)...'
    $frontendDir = Join-Path $root 'frontend'
    $depsMarkerFile = Join-Path $runDir 'frontend-deps.txt'
    $actualNodeVersion = (& (Join-Path $nodeDir 'node.exe') --version).Trim()
    $depsMarker = @(
        $env:COMPUTERNAME,
        $env:PROCESSOR_ARCHITECTURE,
        $actualNodeVersion,
        (Get-FileHash -Path (Join-Path $frontendDir 'package-lock.json') -Algorithm SHA256).Hash,
        (Get-FileHash -Path (Join-Path $frontendDir 'package.json') -Algorithm SHA256).Hash
    ) -join '|'
    if (-not (Test-FrontendDepsReady -FrontendDir $frontendDir -MarkerFile $depsMarkerFile -Marker $depsMarker)) {
        Write-Host '      Устанавливаем зависимости frontend (npm install)...'
        Push-Location $frontendDir
        try {
            & $npm install --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) {
                throw 'Не удалось установить зависимости frontend (проверьте подключение к интернету)'
            }
        } finally {
            Pop-Location
        }
        Set-Content -Path $depsMarkerFile -Value $depsMarker -Encoding ASCII
    }

    $env:NUXT_PUBLIC_API_BASE = 'http://localhost:8000/api/v1'
    $env:NUXT_TELEMETRY_DISABLED = '1'

    Stop-StaleProjectServer -Port 3000 -Kind 'frontend'

    $frontendProcess = Start-Process -FilePath $env:ComSpec `
        -ArgumentList @('/d', '/c', "`"$npm`" run dev") `
        -WorkingDirectory $frontendDir `
        -RedirectStandardOutput $frontendOut `
        -RedirectStandardError $frontendErr `
        -WindowStyle Hidden `
        -PassThru

    try {
        Wait-ForUrl -Url 'http://localhost:3000' -TimeoutSeconds 90 -Process $frontendProcess -LogPath $frontendErr
    } catch {
        Show-Log $frontendOut
        Show-Log $frontendErr
        throw
    }
    $frontendListenerPid = Get-ListeningPid -Port 3000
    Write-Host '      frontend готов'

    Write-Host ''
    Write-Host 'Проект запущен:'
    Write-Host '  Приложение: http://localhost:3000'
    Write-Host '  API:        http://localhost:8000/api/v1'
    Write-Host '  Swagger:    http://localhost:8000/docs'
    Write-Host "  Логи:       $runDir"
    Write-Host "  База:       $dbInfo"
    Write-Host ''

    if ($NoWait) {
        Write-Host "PID backend=$($backendProcess.Id), frontend=$($frontendProcess.Id)"
        return
    }

    if (-not $NoBrowser) {
        Start-Process 'http://localhost:3000'
    }

    Write-Host 'Нажмите Enter, чтобы остановить запущенные серверы...'
    try {
        [void](Read-Host)
    } finally {
        Stop-AppProcesses
        Stop-Postgres
    }
} catch {
    Stop-AppProcesses
    Stop-Postgres
    Write-Host ''
    Write-Host "Ошибка запуска: $($_.Exception.Message)"
    exit 1
}
