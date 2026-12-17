$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$DataDir = Join-Path $RootDir "data"
$EnvFile = Join-Path $RootDir ".env"
$ImageName = "pm-app"
$ContainerName = "pm-app"

if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir | Out-Null
}

Write-Host "Building Docker image $ImageName..."
docker build -t $ImageName $RootDir
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$existing = docker ps -a -q -f "name=^/${ContainerName}$"
if ($existing) {
    Write-Host "Removing existing container $ContainerName..."
    docker rm -f $ContainerName | Out-Null
}

$runArgs = @(
    "run", "-d",
    "--name", $ContainerName,
    "-p", "8000:8000",
    "-v", "${DataDir}:/app/data"
)

if (Test-Path $EnvFile) {
    $runArgs += @("--env-file", $EnvFile)
}

$runArgs += $ImageName

Write-Host "Starting container $ContainerName..."
docker @runArgs | Out-Null
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:8000/api/health" -TimeoutSec 2
        if ($resp.status -eq "ok") {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}

if (-not $ready) {
    Write-Error "Container started but /api/health did not become ready in time."
    docker logs $ContainerName
    exit 1
}

Write-Host "Server is running at http://localhost:8000"
