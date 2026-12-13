<#
.SYNOPSIS
    Connects the GitHub repository to Azure ML: creates a service principal into the
    AZURE_CREDENTIALS secret and sets the repository variables the mlops workflow reads.

.EXAMPLE
    .\scripts\setup_github.ps1 -ResourceGroup rg-mlops -Workspace mlops-timofejs
    .\scripts\setup_github.ps1 -ResourceGroup rg-mlops -Workspace mlops-timofejs -SelfHostedAzure
    .\scripts\setup_github.ps1 -ResourceGroup rg-mlops -Workspace mlops-timofejs -EnableDeploy

.NOTES
    -SelfHostedAzure: use when your tenant blocks service principals. The Azure jobs then run on
    your self-hosted runner, which uses your own `az login`.
    -EnableDeploy: only after the self-hosted runner is installed and Kubernetes is set up.
#>
param(
    [Parameter(Mandatory = $true)] [string] $ResourceGroup,
    [Parameter(Mandatory = $true)] [string] $Workspace,
    [string] $Compute = "phishing-compute-timofejs",
    [string] $Repo = "Timofejs-Rimensons/phishing_detector",
    [switch] $SelfHostedAzure,
    [switch] $EnableDeploy
)

$ErrorActionPreference = "Stop"

function Invoke-Gh {
    & gh @args
    if ($LASTEXITCODE -ne 0) { throw "gh $($args -join ' ') failed with exit code $LASTEXITCODE" }
}

Invoke-Gh auth status

if ($SelfHostedAzure) {
    Write-Host "== Azure jobs will run on the self-hosted runner (no service principal)"
    Invoke-Gh variable set AZURE_RUNNER --repo $Repo --body "self-hosted"
}
else {
    Write-Host "== Service principal with Contributor on resource group $ResourceGroup"
    $subscription = az account show --query id -o tsv
    if ($LASTEXITCODE -ne 0) { throw "Run az login first" }
    $scope = "/subscriptions/$subscription/resourceGroups/$ResourceGroup"
    $credentials = az ad sp create-for-rbac --name "phishing-detector-github" --role contributor --scopes $scope --json-auth
    if ($LASTEXITCODE -ne 0) { throw "Creating the service principal failed; your tenant may block it. Rerun with -SelfHostedAzure." }
    ($credentials -join "`n") | gh secret set AZURE_CREDENTIALS --repo $Repo
    if ($LASTEXITCODE -ne 0) { throw "Setting the AZURE_CREDENTIALS secret failed" }
    Invoke-Gh variable set AZURE_RUNNER --repo $Repo --body "github-hosted"
}

Write-Host "== Repository variables"
Invoke-Gh variable set AML_RESOURCE_GROUP --repo $Repo --body $ResourceGroup
Invoke-Gh variable set AML_WORKSPACE --repo $Repo --body $Workspace
Invoke-Gh variable set AML_COMPUTE --repo $Repo --body $Compute
Invoke-Gh variable set MLOPS_ENABLED --repo $Repo --body "true"
if ($EnableDeploy) {
    Invoke-Gh variable set DEPLOY_ENABLED --repo $Repo --body "true"
}

Invoke-Gh variable list --repo $Repo
Write-Host ""
Write-Host "Done. Start a run with: gh workflow run mlops --repo $Repo --ref dev -f force_train=true"
