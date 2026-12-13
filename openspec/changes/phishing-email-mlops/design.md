# Design

## Context

See proposal.md (Why) for the motivation and the rubric targets. Fixed constraints:

- **Cloud**: Azure Machine Learning CLI v2 (`az ml`) on an *Azure for Students* subscription with limited credits. The school tenant may block service principal creation.
- **Local machine**: Windows 11 with Docker Desktop. Kubernetes is Docker Desktop's built-in single-node cluster (context `docker-desktop`).
- **Repository**: `https://github.com/Timofejs-Rimensons/phishing_detector` (public). `dev` is the default and integration branch. The git rules are in `openspec/config.yaml`.
- **CI/CD**: GitHub Actions. The deploy target is a cluster on the student's PC, so deployment runs on a **self-hosted runner** on that PC.
- **Dataset**: the Kaggle *Phishing Email Detection* CSV, about 18.6k rows. The expected columns are `Email Text` and `Email Type`, with labels `Safe Email` and `Phishing Email`. These are parameters of the dataprep component, so they can be changed if the real file differs.
- **House style**: lab12 (`../lab12`) and the user's `azure-ml-yaml` / `aml-component-yaml` skills set the Azure ML layout and YAML format. Decisions 3–6 follow them.

## Goals / Non-Goals

**Goals:**
- One reproducible path from a git commit plus a data version to a model version and an API image tag, traceable in both directions.
- The same Azure ML structure as lab12, so the project reads like the course labs.
- Everything can be set up from scripts and the README, and CI stages that need cloud setup stay switched off until the user enables them.

**Non-Goals:**
- State-of-the-art accuracy (no transformers or GPUs), cloud Kubernetes (AKS) or managed online endpoints.
- The optional results database, dev/staging/prod promotion, and drift monitoring beyond the weekly new-data check.

## Decisions

### 1. Model: TF-IDF + Logistic Regression in one scikit-learn Pipeline
A word TF-IDF vectoriser (1–2 grams, `sublinear_tf`, `min_df` 2, capped vocabulary) feeds `LogisticRegression(class_weight="balanced")`. Both are combined in one `Pipeline` saved as `model.joblib`.
- *Why*: a strong baseline for phishing and spam text, trains in seconds on CPU, and `predict_proba` gives the API its probability.
- *Alternatives*: Naive Bayes gives worse probabilities. DistilBERT needs a GPU and makes the image huge.

### 2. Text cleaning lives in the dataprep component and is reused by the API
`components/dataprep/code/cleaning.py` holds `clean_text()` and depends only on `re` and `html`. It does the following:
- unescape HTML;
- remove tags, keeping one `urltoken` per link inside a tag;
- replace URLs with `urltoken` and email addresses with `emailtoken`;
- lowercase the text and collapse whitespace.

The API's Docker build copies this exact file, and the tests import it from there (`pytest.ini` puts it on the path). There is one source of truth, so training and serving can't drift apart.
- *Alternative*: a separate shared package (`src/…`) was rejected, because it breaks the lab12 rule that each component's code is self-contained in `code/`.

### 3. Repository layout (lab12 structure)
```
ai-pipeline.yaml                       # pipeline job (root, like lab12)
computes/compute.yaml                  # compute instance (lab12 template)
computes/cluster.yaml                  # optional cluster alternative for CI
environments/preprocessing.yaml        # aml-phishing-preprocessing-cli -> components/dataprep/conda.yaml
environments/training.yaml             # aml-phishing-training-cli     -> components/training/conda.yaml
components/
  dataprep/    dataprep.yaml, conda.yaml, .amlignore, code/{dataprep.py, prepare.py, cleaning.py}
  data_split/  data_split.yaml, .amlignore, code/traintestsplit.py
  training/    training.yaml, conda.yaml, .amlignore, code/train.py
  evaluation/  evaluation.yaml, .amlignore, code/{evaluate.py, quality_gate.py}
api/  VERSION, requirements.txt, Dockerfile, app/{__init__,main,schemas,model_loader}.py
k8s/  namespace.yaml, configmap.yaml, deployment.yaml, service.yaml, hpa.yaml
scripts/  setup_azure.ps1, register_raw_data.ps1, make_batches.py, check_new_data.py,
          smoke_test.py, setup_k8s.ps1, deploy_k8s.ps1, setup_github.ps1
tests/  conftest.py, test_cleaning.py, test_prepare.py, test_quality_gate.py, test_check_new_data.py, test_api.py
.github/workflows/mlops.yml
report/report.md, report/screenshots/
(root, on dev) .gitignore, .dockerignore, pytest.ini, requirements-dev.txt, README.md
```
- `computes/` is plural, following the skill. lab12 used `compute/`.
- lab12's duplicate `components/pipeline.yaml` is not copied.
- Heavy imports (`mlflow`, `matplotlib`) stay in the entry scripts. Pure logic sits in small modules (`cleaning.py`, `prepare.py`, `quality_gate.py`) that the tests import without Azure packages.

### 4. Azure ML assets and naming
- **Environments**: two, as in lab12. `aml-phishing-preprocessing-cli` and `aml-phishing-training-cli`, both version `0.1.0`, on `mcr.microsoft.com/azureml/openmpi5.0-ubuntu24.04:latest`, using conda-forge and the user's pins (`numpy=2.3.3`, `scipy=1.16.2`, `scikit-learn=1.7.2`, `pip=25.2`, `pandas==2.3.3`, `mlflow==3.15.0`, `azureml-mlflow==1.62.0.post6`, plus `matplotlib==3.10.6` for training). Evaluation reuses the training environment, and data split reuses preprocessing.
- **Components**: `phishing_dataprep_cli`, `phishing_train_test_split_cli`, `phishing_training_cli` and `phishing_evaluation_cli`, all version `0.1.0`. The `phishing_` prefix avoids clashing with lab12's `training_cli` and `aml-training-cli` if the same workspace is reused. Components are referenced by path from the pipeline (as in lab12), so they don't need separate registration.
- **Data**: `phishing-emails-raw` (`uri_file`). Version 1 is batch 1 (70%, stratified, seed 42, from `scripts/make_batches.py`), and version 2 is the full file. The **pinned version lives in `ai-pipeline.yaml`** (`path: azureml:phishing-emails-raw:1`), as lab12 pinned `azureml:cats:1`. Bumping it in git is the "new data" signal.
- **Transformed data**: the pipeline output `clean_data` is registered after the job as `phishing-emails-clean`, with version = raw version, unless that version already exists. Registering after the job avoids version clashes when the same data is retrained.
- **Pipeline job** (`ai-pipeline.yaml`):
  - name `phishing-detection-cli` and experiment `phishing-detection`;
  - inputs `train_test_split_percentage: 20`, `min_f1: 0.9`, `baseline_f1: 0.0` and `tolerance: 0.01`;
  - outputs `clean_data`, `model`, `evaluation` and `registration_details`, all `mode: upload`;
  - steps `dataprep → data_split → training → evaluation → register`.
  - CI passes `--name` to `az ml job create`, because a job name has to be unique per run.

### 5. Compute
`computes/compute.yaml` is the lab12 compute instance template (`STANDARD_DS3_V2`, idle shutdown after 30 minutes, weekday 18:00 UTC stop schedule). It is the default for `settings.default_compute`. CI starts the instance if it is stopped, and idle shutdown stops it afterwards.
- `computes/cluster.yaml` (an `amlCompute` with min 0 and max 1 nodes) is provided as an alternative. A repo variable `AML_COMPUTE` chooses which one the pipeline uses (`--set settings.default_compute=azureml:$AML_COMPUTE`), because some tenants refuse jobs from a service principal on a user-assigned compute instance.

### 6. Quality gate inside the pipeline, registration with the registry component
The evaluation step does the following:
- computes the metrics and logs them with MLflow;
- writes `metrics.json`, the confusion matrix PNG and the classification report to its `evaluation_output`;
- **copies the model to its `approved_model` output only if the gate passes**: F1 ≥ `min_f1` and F1 ≥ `baseline_f1 − tolerance`;
- otherwise exits with code 1.

The `register` step (`azureml://registries/azureml/components/register_model/versions/0.0.21`, exactly as in lab12) consumes `approved_model`, so a failing gate fails the pipeline and nothing is registered. CI reads the current production model's `f1` tag and passes it as `baseline_f1`. After the job, CI adds the tags `git_sha`, `data_version`, `f1` and `job_name` with `az ml model update`, because the registry component doesn't set tags.
- *Alternative*: a gate and registration only in CI would differ from the lab12 structure and hide the gate from the Azure pipeline graph.

### 7. Model artifact format
The registered `custom_model` folder holds `model.joblib` and `metadata.json` (model name, training rows, hyperparameters, scikit-learn version). The API needs only `scikit-learn`. The model, data and git versions reach the API as image build args, so the registry stays the source of truth.
- *Trade-off*: the scikit-learn version must match (`1.7.2` in both the conda file and `api/requirements.txt`).

### 8. API: FastAPI + Pydantic v2 on uvicorn
- The model loads once in the FastAPI `lifespan` from `MODEL_DIR`. A load error is kept, and `/health` returns `503` instead of crashing.
- Pydantic enforces the input limits (non-blank text of at most 100k characters, batch of 1–100). Batch responses are wrapped as `{"predictions": [...]}`.
- `THRESHOLD` and `LOG_LEVEL` come from the environment (the ConfigMap). `/version` reads `api/VERSION` and the `MODEL_VERSION`, `DATA_VERSION` and `GIT_SHA` environment variables baked in as build args.
- One JSON log line per prediction, without the email text.

### 9. Image: model baked in, immutable semver tags in GHCR
- Build context is the repo root, so the Dockerfile can copy `components/dataprep/code/cleaning.py`. The base is `python:3.11-slim`, the process runs as non-root UID 10001, and port is 8000. `.dockerignore` is an allowlist.
- The tag is `ghcr.io/timofejs-rimensons/phishing-api:<api/VERSION>-m<model_version>`. GHCR needs a lowercase owner, so CI lowercases it.
- If the tag already exists: when API code changed, the build fails ("bump api/VERSION"); otherwise the existing image is reused and nothing is pushed.

### 10. Kubernetes on Docker Desktop
- Namespace `phishing`. Deployment `phishing-api`:
  - no fixed `replicas`, because the HPA owns the count (2–5 at 70% CPU);
  - `RollingUpdate` with `maxUnavailable: 0` and `maxSurge: 1`;
  - readiness and liveness probes on `/health`, plus requests and limits;
  - `runAsNonRoot`, the `ghcr-pull` pull secret, and env from ConfigMap `phishing-api-config`.
- Service `LoadBalancer` on 8080 → 8000. Docker Desktop publishes it on `http://localhost:8080`.
- `deployment.yaml` holds the placeholder `PHISHING_API_IMAGE`. `scripts/deploy_k8s.ps1` substitutes the real tag, applies all manifests, waits with `kubectl rollout status --timeout=180s`, runs `kubectl rollout undo` on failure, and checks `/version`. CI and manual deploys use the same script.
- `scripts/setup_k8s.ps1` installs metrics-server (patched with `--kubelet-insecure-tls`, which Docker Desktop needs) and creates the namespace and pull secret.

### 11. GitHub Actions workflow (`.github/workflows/mlops.yml`)
- **Triggers**: `push` to `dev` and `feat-*`, `schedule` (Monday 06:00 UTC) and `workflow_dispatch` (inputs `force_train`, `skip_deploy`, `min_f1`). There is no `pull_request` trigger, because the repo is public and a runner sits on the PC.
- **Jobs**:

  | Job | Runs on | What it does |
  |---|---|---|
  | `changes` | ubuntu | Decides `full` (dev, dispatch or schedule), `train` and `api` using `dorny/paths-filter` on push. Feature branch pushes get `full=false`. |
  | `test` | ubuntu | `pytest` on every push. |
  | `new_data` | ubuntu, schedule only | Compares the newest `phishing-emails-raw` version with the production model's `data_version` tag (`scripts/check_new_data.py`). Outputs `train` and `data_version`. |
  | `train` | ubuntu, or self-hosted fallback | Azure login, start the compute if needed, read the baseline F1, `az ml job create` with `--set`, stream, check the status, download the evaluation output, register `phishing-emails-clean`, tag the model. Outputs `model_version`. |
  | `build` | ubuntu, or self-hosted fallback | Resolve the model version (new or latest), check the tag, download the model, `docker build`, `scripts/smoke_test.py`, push to GHCR. Outputs `image` and `model_version`. |
  | `deploy` | `[self-hosted, windows]` | `scripts/deploy_k8s.ps1`. |

- **Setup gates**: `new_data`, `train` and `build` run only when the repo variable `MLOPS_ENABLED == 'true'`, and `deploy` only when `DEPLOY_ENABLED == 'true'`. Until the user finishes setup, pushes run the tests and nothing fails for missing secrets.
- **Azure auth**: `azure/login@v2` with the secret `AZURE_CREDENTIALS` (service principal JSON, created by `scripts/setup_github.ps1`). *Fallback* if the tenant blocks service principals: set `AZURE_RUNNER=self-hosted`. The `train` and `build` jobs then run on the self-hosted runner, where `az login` was done by hand, and the login step is skipped.
- Every job writes to `$GITHUB_STEP_SUMMARY`: stage decisions, versions, F1 and image tag.

### 12. Git and GitHub
The git strategy and rules are in `openspec/config.yaml`:
- `dev` is the root branch;
- one `feat-<task_group>` worktree per task group, merged into `dev` when that group is done;
- single-line commits with the allowed verbs only, no attribution, and the pre-push check before every push.

The repo is **public**, which is acceptable because no workflow is triggered by `pull_request`. The README also tells the user to set *Settings → Actions → Fork pull request workflows* to "require approval for all outside collaborators".

## Risks / Trade-offs

- [The student tenant blocks service principal creation] → The `AZURE_RUNNER=self-hosted` fallback (decision 11).
- [A job from a service principal is refused on a user-assigned compute instance] → `computes/cluster.yaml` plus the `AML_COMPUTE` variable (decision 5).
- [The compute instance is stopped when CI submits] → CI starts it first. The start takes a few minutes, and idle shutdown stops it after 30 minutes.
- [The PC is off when a workflow reaches deploy] → The job waits in the queue until the runner is online. This is documented in the README.
- [The registry component's output format is unknown to CI] → CI doesn't parse it. It reads the newest version with `az ml model show --label latest`.
- [Dataset columns or labels differ from what we expect] → They are component parameters. The README's first data step checks the header.
- [scikit-learn version mismatch between training and API] → The same pin in both places. The API test trains and loads a real Pipeline.
- [The HPA shows `<unknown>` CPU] → `setup_k8s.ps1` installs metrics-server.
- [Azure credit burn] → A small CPU model, training only when needed, and compute that stops when idle.
- [Code is not executed during implementation, by the user's choice] → Everything is checked by reading. The CI `test` job runs `pytest` on every push, and the setup and verification task group runs the rest.

## Migration Plan

This is a greenfield project. Order:
1. Root files and the plan on `dev`.
2. Feature groups, each merged into `dev`.
3. The user runs the setup scripts in order: Azure, data, first pipeline, Kubernetes, GitHub. Then sets `MLOPS_ENABLED` and `DEPLOY_ENABLED`.
4. The data v2 bump end to end.
5. The report and the zip.

Rollback is `kubectl rollout undo`, or `deploy_k8s.ps1` with any older `VERSION-mN` tag. Model versions and image tags are never deleted.

## Open Questions

- Report language: English by default; Dutch is allowed. The fictional company's name is picked while writing the report.
- GHCR package visibility: private with `imagePullSecret` is the default. Making it public would remove the pull secret step.
