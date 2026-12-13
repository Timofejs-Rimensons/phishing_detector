<#
.SYNOPSIS
    Creates or reuses the Azure ML workspace, compute and environments for the phishing project.

.EXAMPLE
    .\scripts\setup_azure.ps1 -ResourceGroup rg-mlops -Workspace mlops-timofejs
    .\scripts\setup_azure.ps1 -ResourceGroup rg-mlops -Workspace mlops-timofejs -Compute cluster
#>
param(
    [Parameter(Mandatory = $true)] [string] $ResourceGroup,
    [Parameter(Mandatory = $true)] [string] $Workspace,
    [string] $Location = "westeurope",
    [ValidateSet("instance", "cluster")] [string] $Compute = "instance"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Invoke-Az {
    & az @args
    if ($LASTEXITCODE -ne 0) { throw "az $($args -join ' ') failed with exit code $LASTEXITCODE" }
}

function Test-Az {
    $ErrorActionPreference = "Continue"
    & az @args *> $null
    return $LASTEXITCODE -eq 0
}

function Get-YamlValue {
    param([string] $File, [string] $Key)
    $match = Select-String -Path $File -Pattern "^${Key}:\s*(\S+)" | Select-Object -First 1
    if (-not $match) { throw "No '$Key' found in $File" }
    return $match.Matches[0].Groups[1].Value
}

Write-Host "== Azure ML extension"
Invoke-Az extension add --name ml --upgrade --yes

Write-Host "== Resource group $ResourceGroup"
if (-not (Test-Az group show --name $ResourceGroup)) {
    Invoke-Az group create --name $ResourceGroup --location $Location
}

Write-Host "== Workspace $Workspace"
if (-not (Test-Az ml workspace show --name $Workspace --resource-group $ResourceGroup)) {
    Invoke-Az ml workspace create --name $Workspace --resource-group $ResourceGroup --location $Location
}
Invoke-Az configure --defaults group=$ResourceGroup workspace=$Workspace

$computeFile = if ($Compute -eq "instance") { "computes/compute.yaml" } else { "computes/cluster.yaml" }
$computeName = Get-YamlValue -File (Join-Path $root $computeFile) -Key "name"
Write-Host "== Compute $computeName ($computeFile)"
if (-not (Test-Az ml compute show --name $computeName)) {
    Invoke-Az ml compute create --file (Join-Path $root $computeFile)
}

foreach ($envFile in @("environments/preprocessing.yaml", "environments/training.yaml")) {
    $path = Join-Path $root $envFile
    $envName = Get-YamlValue -File $path -Key "name"
    $envVersion = Get-YamlValue -File $path -Key "version"
    Write-Host "== Environment ${envName}:${envVersion}"
    if (-not (Test-Az ml environment show --name $envName --version $envVersion)) {
        Invoke-Az ml environment create --file $path
    }
}

Write-Host ""
Write-Host "Azure ML is ready. Use these values for the GitHub repository variables:"
Write-Host "  AML_RESOURCE_GROUP = $ResourceGroup"
Write-Host "  AML_WORKSPACE      = $Workspace"
Write-Host "  AML_COMPUTE        = $computeName"
