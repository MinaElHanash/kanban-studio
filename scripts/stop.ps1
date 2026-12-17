$ErrorActionPreference = "Stop"

$ContainerName = "pm-app"
$existing = docker ps -a -q -f "name=^/${ContainerName}$"

if ($existing) {
    Write-Host "Stopping container $ContainerName..."
    docker rm -f $ContainerName | Out-Null
    Write-Host "Container $ContainerName stopped."
} else {
    Write-Host "Container $ContainerName is not running."
}
