<#
.SYNOPSIS
    One-time setup of Docker Desktop Kubernetes for the phishing API:
    metrics-server (for the HPA), the namespace and the GHCR image pull secret.

.EXAMPLE
    .\scripts\setup_k8s.ps1 -GhcrUser timofejs-rimensons
    (asks for a GitHub token with read:packages; leave -GhcrUser out if the GHCR package is public)
#>
param(
    [string] $GhcrUser = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Invoke-Kubectl {
    & kubectl @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl $($args -join ' ') failed with exit code $LASTEXITCODE" }
}

function Test-Kubectl {
    $ErrorActionPreference = "Continue"
    & kubectl @args *> $null
    return $LASTEXITCODE -eq 0
}

Write-Host "== Context docker-desktop (enable Kubernetes in Docker Desktop settings first)"
Invoke-Kubectl config use-context docker-desktop
Invoke-Kubectl get nodes

Write-Host "== metrics-server"
if (-not (Test-Kubectl get deployment metrics-server -n kube-system)) {
    Invoke-Kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
    $patchFile = Join-Path $env:TEMP "metrics-server-patch.json"
    '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' | Set-Content -Path $patchFile -Encoding ascii
    Invoke-Kubectl patch deployment metrics-server -n kube-system --type=json --patch-file $patchFile
    Remove-Item $patchFile
}

Write-Host "== Namespace"
Invoke-Kubectl apply -f (Join-Path $root "k8s/namespace.yaml")

if ($GhcrUser) {
    Write-Host "== GHCR pull secret ghcr-pull"
    $secureToken = Read-Host -Prompt "GitHub token with read:packages for $GhcrUser" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
    try {
        $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
        kubectl create secret docker-registry ghcr-pull --namespace phishing --docker-server=ghcr.io --docker-username=$GhcrUser --docker-password=$token --dry-run=client -o yaml | kubectl apply -f -
        if ($LASTEXITCODE -ne 0) { throw "Creating the ghcr-pull secret failed" }
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}
else {
    Write-Host "== No -GhcrUser given: skipping the pull secret (fine when the GHCR package is public)"
}

Write-Host ""
Write-Host "Kubernetes is ready. Deploy with:"
Write-Host "  .\scripts\deploy_k8s.ps1 -Image ghcr.io/timofejs-rimensons/phishing-api:<api_version>-m<model_version>"
