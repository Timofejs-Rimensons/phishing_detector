<#
.SYNOPSIS
    Uploads a CSV to the workspace storage and registers it as a version of the raw data asset.
    Uses the workspace defaults set by setup_azure.ps1 (az configure --defaults).

.EXAMPLE
    .\scripts\register_raw_data.ps1 -File data\batch1.csv -Version 1
    .\scripts\register_raw_data.ps1 -File data\v2_full.csv -Version 2
#>
param(
    [Parameter(Mandatory = $true)] [string] $File,
    [Parameter(Mandatory = $true)] [int] $Version,
    [string] $Name = "phishing-emails-raw",
    [string] $Description = "Kaggle Phishing Email Detection CSV (Email Text, Email Type)"
)

$ErrorActionPreference = "Stop"

function Test-Az {
    $ErrorActionPreference = "Continue"
    & az @args *> $null
    return $LASTEXITCODE -eq 0
}

if (-not (Test-Path $File)) { throw "File not found: $File" }

if (Test-Az ml data show --name $Name --version $Version) {
    throw "${Name}:${Version} already exists. Data versions are immutable, use the next version number."
}

az ml data create --name $Name --version $Version --type uri_file --path $File --description $Description
if ($LASTEXITCODE -ne 0) { throw "az ml data create failed" }

Write-Host "Registered ${Name}:${Version}. Pin it in ai-pipeline.yaml as azureml:${Name}:${Version}"
