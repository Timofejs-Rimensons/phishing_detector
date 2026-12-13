# Phishing Email Detector: MLOps project

Classifies email text as **phishing** or **safe**. The model is trained in **Azure Machine Learning**, served by a
**FastAPI** API in **Docker**, runs on **Kubernetes** (Docker Desktop), and **GitHub Actions** retrains and redeploys
it automatically.

```
Kaggle CSV ──► Azure ML data asset (versioned)
                 │
   ai-pipeline.yaml: dataprep ─► data_split ─► training ─► evaluation (quality gate) ─► register
                 │                                                              │
                 └── transformed data asset                       model registry (tagged)
                                                                                │
GitHub Actions: test ─► train ─► build image (model baked in) ─► smoke test ─► push GHCR ─► deploy to K8s
```

## Repository layout

| Path | What |
|---|---|
| `ai-pipeline.yaml` | Azure ML pipeline job (same structure as the course labs) |
| `components/<step>/` | one Azure ML component per step: `<step>.yaml`, `conda.yaml`, `code/` |
| `environments/`, `computes/` | Azure ML environments and compute (instance, or cluster as an alternative) |
| `api/` | FastAPI app, `Dockerfile`, `VERSION` (semver of the API) |
| `k8s/` | namespace, ConfigMap, Deployment, Service, HorizontalPodAutoscaler |
| `scripts/` | setup, data, deploy and CI helper scripts |
| `tests/` | unit tests (run by CI on every push) |
| `.github/workflows/mlops.yml` | the CI/CD workflow |
| `report/` | the hand-in report |
| `openspec/` | the plan (proposal, specs, design, tasks) and the git rules |

## 0. Prerequisites (Windows 11)

- Python 3.11, Azure CLI (`az`) with the `ml` extension, Docker Desktop, GitHub CLI (`gh`), Git for Windows.
- An Azure subscription (Azure for Students works) and a Kaggle account.
- Allow local PowerShell scripts once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 1. Local tests

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
```

## 2. Azure ML workspace, compute and environments

```powershell
az login
.\scripts\setup_azure.ps1 -ResourceGroup <resource-group> -Workspace <workspace>
# alternative compute: add -Compute cluster (min 0 nodes) if jobs from CI are refused on the compute instance
```

The script creates (or reuses) the resource group, workspace, compute and both environments, and sets them as the
`az` defaults. It prints the values you need for GitHub in step 7.

## 3. Data

1. Download *Phishing Email Detection* from Kaggle (`Phishing_Email.csv`, columns `Email Text`, `Email Type`) into `data/`.
   `data/` is git-ignored: data lives in Azure, not in git.
2. Check the header: `Get-Content data\Phishing_Email.csv -TotalCount 1`. If the columns are named differently, change
   the defaults in `components/dataprep/dataprep.yaml`.
3. Make the two batches and register version 1:

```powershell
python scripts\make_batches.py --input data\Phishing_Email.csv
.\scripts\register_raw_data.ps1 -File data\batch1.csv -Version 1
```

## 4. First pipeline run (by hand)

```powershell
az ml compute start --name phishing-compute-timofejs   # only if the instance is stopped
az ml job create --file ai-pipeline.yaml --name phishing-manual-1 --stream
```

The run registers `phishing-email-clf` version 1 through the `register` step. Then register the transformed data and
tag the model, as CI does after every run:

```powershell
az ml data create --name phishing-emails-clean --version 1 --type uri_folder --path azureml://jobs/phishing-manual-1/outputs/clean_data
az ml job download --name phishing-manual-1 --output-name evaluation --download-path eval_out
az ml model update --name phishing-email-clf --version 1 --set tags.data_version=1 tags.f1=<test_f1 from eval_out> tags.job_name=phishing-manual-1
```

## 5. API locally and in Docker

```powershell
az ml model download --name phishing-email-clf --version 1 --download-path model_download
New-Item -ItemType Directory -Force api\model
Get-ChildItem model_download -Recurse -Include model.joblib,metadata.json | Copy-Item -Destination api\model

# run with uvicorn
$env:PYTHONPATH = "components/dataprep/code"; $env:MODEL_DIR = "api/model"; $env:MODEL_VERSION = "1"
uvicorn app.main:app --app-dir api --port 8000        # open http://localhost:8000/docs

# or as a container
docker build -f api/Dockerfile --build-arg MODEL_VERSION=1 --build-arg DATA_VERSION=1 -t phishing-api:1.0.0-m1 .
python scripts\smoke_test.py --image phishing-api:1.0.0-m1 --expected_model_version 1
```

## 6. Kubernetes (Docker Desktop)

1. Docker Desktop → Settings → Kubernetes → **Enable Kubernetes** (kubeadm), wait until it is green.
2. One-time setup: metrics-server, the namespace and the GHCR pull secret. Leave out `-GhcrUser` while you only use local
   images or when the GHCR package is public. The token is a GitHub token with `read:packages`.

```powershell
.\scripts\setup_k8s.ps1 -GhcrUser timofejs-rimensons
```

3. Deploy. A local image works too, because Docker Desktop Kubernetes uses the same Docker images:

```powershell
.\scripts\deploy_k8s.ps1 -Image phishing-api:1.0.0-m1 -ExpectedModelVersion 1
Invoke-RestMethod http://localhost:8080/version
```

Kubernetes demos for the report:

```powershell
kubectl get all -n phishing
# ConfigMap: change the threshold without a new image
kubectl patch configmap phishing-api-config -n phishing --type merge -p '{\"data\":{\"THRESHOLD\":\"0.9\"}}'
kubectl rollout restart deployment/phishing-api -n phishing
# rolling update history and rollback
kubectl rollout history deployment/phishing-api -n phishing
.\scripts\deploy_k8s.ps1 -Image phishing-api:does-not-exist     # fails, then rolls back automatically
# autoscaling under load (second terminal: kubectl get hpa -n phishing -w)
1..3000 | ForEach-Object { Invoke-RestMethod -Method Post http://localhost:8080/predict -ContentType application/json -Body '{"email_text":"verify your password now"}' } | Out-Null
```

## 7. CI/CD with GitHub Actions

The workflow (`.github/workflows/mlops.yml`) is already active, but its cloud and deploy jobs stay **skipped** until you
set them up. Until then, every push only runs the tests.

1. **Repository settings**: Settings → Actions → General → *Fork pull request workflows*: "Require approval for all
   outside collaborators". The repo is public and a runner sits on your PC. The workflow has no `pull_request` trigger anyway.
2. **Secrets and variables**:

```powershell
.\scripts\setup_github.ps1 -ResourceGroup <resource-group> -Workspace <workspace>
# if your tenant blocks service principals:
.\scripts\setup_github.ps1 -ResourceGroup <resource-group> -Workspace <workspace> -SelfHostedAzure
```

3. **Self-hosted runner** (deploys to your local cluster): Settings → Actions → Runners → *New self-hosted runner* →
   Windows x64. Follow the commands GitHub shows, then start it with `.\run.cmd` **in your own user session** (not as a
   service), so it uses your Docker Desktop, `kubectl` context and `az login`. Deploy jobs wait in the queue while the PC is off.
4. **Enable deploys**: `gh variable set DEPLOY_ENABLED --body true`
5. **First full run**: `gh workflow run mlops --ref dev -f force_train=true`

| Variable / secret | Meaning |
|---|---|
| `MLOPS_ENABLED` | `true` turns on the new-data check, training and the image build |
| `DEPLOY_ENABLED` | `true` turns on the deploy to the local cluster (needs the self-hosted runner) |
| `AZURE_RUNNER` | `github-hosted` (service principal) or `self-hosted` (your `az login` on the runner) |
| `AML_RESOURCE_GROUP`, `AML_WORKSPACE`, `AML_COMPUTE` | where the pipeline runs |
| secret `AZURE_CREDENTIALS` | service principal JSON (not needed with `AZURE_RUNNER=self-hosted`) |

What runs when:

| Event | Stages |
|---|---|
| push to `feat-*` | tests only |
| push to `dev` | tests; train if `ai-pipeline.yaml`, `components/`, `environments/` or `computes/` changed; build and deploy after a new model or API/K8s changes |
| manual run | tests; train if `force_train`; build (or reuse the image) and deploy the current model |
| weekly (Monday 06:00 UTC) | tests; train only if a newer `phishing-emails-raw` version exists than the production model's `data_version` |

Images are tagged `ghcr.io/timofejs-rimensons/phishing-api:<api/VERSION>-m<model version>` and never overwritten. If
you change API code, bump `api/VERSION`, or the build fails on purpose.

## 8. Updating with newer data (v1 → v2)

```powershell
git worktree add -b feat-data_update .worktrees/feat-data_update dev
.\scripts\register_raw_data.ps1 -File data\v2_full.csv -Version 2
# in .worktrees/feat-data_update: change azureml:phishing-emails-raw:1 to :2 in ai-pipeline.yaml
git commit -m "feat: train on raw data version 2"
# then merge into dev (see the merge sequence in openspec/config.yaml) and push
```

The push to `dev` retrains on version 2. The gate compares the new model with production, a new model version is
registered, the image `<api>-m<new>` is built and rolled out, and `http://localhost:8080/version` shows `data_version` 2.

Gate failure demo: `gh workflow run mlops --ref dev -f force_train=true -f min_f1=0.999`.

## 9. Hand-in

```powershell
git archive --format=zip -o phishing_detector.zip dev
```

The archive holds only tracked files, so no data, models or secrets. Export `report/report.md` to PDF and add it to the hand-in.

## Git workflow

`dev` is the default and integration branch. Work happens on `feat-<task_group>` branches in `.worktrees/`, merged
into `dev` per task group. Commits are single-line `<verb>: <message>` with the verbs `feat`, `fix`, `refactor`, `move`,
`clean`, `revert`, `merge`, `build` and `test`. See `openspec/config.yaml` for the full rules.
