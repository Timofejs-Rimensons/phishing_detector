<#
.SYNOPSIS
    Deploys a versioned phishing API image to Docker Desktop Kubernetes, waits for the rollout,
    rolls back automatically if it fails and checks /version. Used by CI and by hand.

.EXAMPLE
    .\scripts\deploy_k8s.ps1 -Image ghcr.io/timofejs-rimensons/phishing-api:1.0.0-m1 -ExpectedModelVersion 1
#>
param(
    [Parameter(Mandatory = $true)] [string] $Image,
    [string] $ExpectedModelVersion = "",
    [string] $Url = "http://localhost:8080",
    [int] $TimeoutSeconds = 180
)

$ErrorActionPreference = "Stop"
$k8s = Join-Path (Split-Path -Parent $PSScriptRoot) "k8s"

function Invoke-Kubectl {
    & kubectl @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl $($args -join ' ') failed with exit code $LASTEXITCODE" }
}

Invoke-Kubectl config use-context docker-desktop
Invoke-Kubectl apply -f (Join-Path $k8s "namespace.yaml")
Invoke-Kubectl apply -f (Join-Path $k8s "configmap.yaml") -f (Join-Path $k8s "service.yaml") -f (Join-Path $k8s "hpa.yaml")

Write-Host "== Deploying $Image"
$manifest = (Get-Content (Join-Path $k8s "deployment.yaml") -Raw) -replace "PHISHING_API_IMAGE", $Image
$manifest | kubectl apply -f -
if ($LASTEXITCODE -ne 0) { throw "kubectl apply of the deployment failed" }
Invoke-Kubectl annotate deployment/phishing-api --namespace phishing "kubernetes.io/change-cause=deploy $Image" --overwrite

& kubectl rollout status deployment/phishing-api --namespace phishing --timeout="${TimeoutSeconds}s"
if ($LASTEXITCODE -ne 0) {
    Write-Warning "$Image did not become ready within $TimeoutSeconds seconds, rolling back"
    & kubectl rollout undo deployment/phishing-api --namespace phishing
    & kubectl rollout status deployment/phishing-api --namespace phishing --timeout="${TimeoutSeconds}s"
    throw "Deployment of $Image failed and was rolled back to the previous revision"
}

Write-Host "== Checking $Url/version"
$version = $null
for ($attempt = 1; $attempt -le 30 -and -not $version; $attempt++) {
    try { $version = Invoke-RestMethod -Uri "$Url/version" -TimeoutSec 5 }
    catch { Start-Sleep -Seconds 2 }
}
if (-not $version) { throw "No answer from $Url/version" }
Write-Host "Serving: $($version | ConvertTo-Json -Compress)"

if ($ExpectedModelVersion -and "$($version.model_version)" -ne $ExpectedModelVersion) {
    throw "Expected model version $ExpectedModelVersion but the cluster serves $($version.model_version)"
}

Invoke-Kubectl get pods,svc,hpa --namespace phishing
